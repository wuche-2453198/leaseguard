"""Replay a fixed intake plan against the current API and a case-specific test fixture."""

import argparse
import json
import os
from contextlib import nullcontext
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from agent.guidance import PROMPT, decode
from agent.priority import Metrics, infer
from agent.provider import TONGJI_MODEL
from leaseguard.app import create_app
from leaseguard.samples import new_case
from leaseguard.schema import Claim

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "agent" / "disputes.json"
LABELS = ROOT / "agent" / "dispute_labels.json"
RECORD = ROOT / "evidence" / "agent" / "dispute-plans.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def capture(cases):
    """One whitelisted proposal per distinct synthetic goal. Do not save raw responses."""
    attempts = {}
    for goal in dict.fromkeys(c["goal"] for c in cases):
        if not 1 <= len(goal) <= 120:
            raise ValueError("invalid goal")
        m = Metrics()
        try:
            plan = infer(PROMPT, goal, 128, m, decode).model_dump()
        except ValueError:
            plan = None
        attempts[goal] = dict(plan=plan, **asdict(m))
        if m.outcome in ("timeout", "unconfigured", "unavailable"):
            break
    return dict(
        model=TONGJI_MODEL, promptSha256=sha256(PROMPT.encode()).hexdigest(), attempts=attempts
    )


def playback(record):
    if record["promptSha256"] != sha256(PROMPT.encode()).hexdigest():
        raise ValueError("recorded prompt differs from current prompt")

    def recorded(prompt, goal, limit, metrics, decoder):
        if prompt != PROMPT or limit != 128 or decoder is not decode:
            raise RuntimeError("unexpected inference")
        item = record["attempts"][goal]
        if item["outcome"] != "accepted":
            raise RuntimeError("replay needs a complete capture")
        try:
            return decoder(json.dumps(item["plan"]))
        except ValueError as exc:
            raise RuntimeError("invalid recorded plan") from exc

    return recorded


def with_materials(scenario):
    # Replace only the demonstration stock, before assist() and before persistence.
    def create(review):
        case = new_case(review)
        case.snapshot.gaps = list(scenario["gaps"])
        case.claims = [
            Claim(name=name, amountFen=fen, support=support)
            for name, fen, support in scenario["claims"]
        ]
        return case

    return create


def run(client, scenario, by_case):
    payload = {k: scenario[k] for k in ("text", "goal", "facts") if k in scenario}
    # Reproduce the historical baseline even though new custom reviews now start empty.
    payload["inventory"] = "demo"
    fixture = (
        patch("leaseguard.review.bridge.new_case", with_materials(scenario))
        if by_case
        else nullcontext()
    )
    with fixture:
        case = client.post("/api/v1/reviews", json=payload).raise_for_status().json()
    url = "/api/v1/cases/" + case["review"]["caseId"]
    s = case["snapshot"]
    guide = s["agent"]["guidance"]
    handoffs = []
    replies = []

    def business(c):
        snap = c["snapshot"]
        return (
            c["review"],
            c["claims"],
            *(
                snap[k]
                for k in (
                    "inputRev",
                    "evidenceVersion",
                    "evidenceRefs",
                    "gaps",
                    "confirmedVersion",
                    "reconVersion",
                    "rangeFen",
                    "facts",
                )
            ),
        )

    def note_handoff(snapshot):
        h = snapshot["handoff"]
        if h:
            if h["shared"]:
                raise RuntimeError("unexpected sharing")
            handoffs.append([h["status"], *h["reasons"]])
        else:
            handoffs.append([])

    def act(previous, action, **fields):
        snap = previous["snapshot"]
        command = dict(
            requestId=f"step-{snap['progressRev']}",
            action=action,
            runId=snap["agent"]["runId"],
            expectedProgressRev=snap["progressRev"],
            inputRev=snap["inputRev"],
            **fields,
        )
        result = client.post(url + "/agent/actions", json=command).raise_for_status().json()
        updated = result["snapshot"]
        if business(case) != business(result) or updated["progressRev"] != snap["progressRev"] + 1:
            raise RuntimeError("unexpected business change")
        if action == "answer_question" and updated["handoff"] != snap["handoff"]:
            raise RuntimeError("answer changed handoff")
        return result

    current = case
    note_handoff(s)
    route = []
    if guide:
        route = [guide["gap"], guide["tool"], *(q["id"] for q in guide["questions"])]
        for q in guide["questions"]:
            answer = "available" if q["id"] in scenario["available"] else "missing"
            current = act(current, "answer_question", questionId=q["id"], answer=answer)
            state = current["snapshot"]["agent"]["guidance"]["status"]
            replies.append([q["id"], answer, state])
            if state != "asking":
                break
        if state != ("available" if answer == "available" else "unresolved"):
            raise RuntimeError("unexpected question path")
    for action in scenario.get("actions", []):
        fields = {}
        if action == "withdraw_handoff":
            fields["handoffId"] = current["snapshot"]["handoff"]["id"]
        current = act(current, action, **fields)
        note_handoff(current["snapshot"])
    if client.get(url).raise_for_status().json() != current:
        raise RuntimeError("state did not persist")
    return dict(
        route=route,
        finding=guide["finding"] if guide else "",
        replies=replies,
        handoffs=handoffs,
        depositFen=case["review"]["depositFen"],
        risk=case["review"]["risk"],
        steps=s["agent"]["steps"],
    )


def score(rows, labels):
    totals = dict(scored=0, route=0, grounded=0, outside=0, unrelated=0)
    for key, row in rows.items():
        label = labels[key]
        if "outside" in label:
            totals["outside"] += 1
            totals["unrelated"] += bool(row["route"])
            continue
        totals["scored"] += 1
        match = row["route"] == label["route"]
        totals["route"] += match
        totals["grounded"] += match and label.get("target", "") in row["finding"]
    return totals


def experiment(record=None):
    cases = load(SUITE)
    results = {}
    with TemporaryDirectory() as tmp, TestClient(create_app(db=Path(tmp) / "sim.db")) as client:
        for mode in ["rules", "provider"] if record else ["rules"]:
            # Offline in every arm. Only capture() may contact a provider.
            with (
                patch.dict(os.environ, LG_PLANNER=mode),
                patch("agent.provider.complete", side_effect=AssertionError("unexpected network")),
                patch("agent.guidance.infer", playback(record))
                if mode == "provider"
                else nullcontext(),
            ):
                for stock in ("default", "case"):
                    results[mode + "_" + stock] = {
                        c["id"]: run(client, c, stock == "case") for c in cases
                    }
    labels = load(LABELS)
    if len(cases) != len(labels) or set(results["rules_default"]) != set(labels):
        raise ValueError("case and label IDs must correspond")
    return dict(summary={k: score(v, labels) for k, v in results.items()}, results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument(
        "--live", action="store_true", help="仅采集模型方案，每条不同的合成诉求一次"
    )
    actions.add_argument(
        "--replay", type=Path, nargs="?", const=RECORD, help="离线回放归档或指定的方案及本地规则"
    )
    args = parser.parse_args()
    if args.live:
        data = capture(load(SUITE))
    else:
        data = experiment(load(args.replay) if args.replay else None)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    if args.live and any(x["outcome"] != "accepted" for x in data["attempts"].values()):
        raise SystemExit("Incomplete capture. Inspect sanitized outcomes before replay.")
