"""Reproducible offline baseline and explicitly requested live trial, with identical cases."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from statistics import median

from contracts.orchestration import AnswerQuestion

from .guidance import Inventory, assist
from .priority import Metrics, initial_order
from .priority_poc import TEXT, protected, run_case
from .provider import TONGJI_MODEL
from .workflow import advance

CASES = json.loads(Path(__file__).with_name("guidance_cases.json").read_text(encoding="utf-8"))
HOLDOUT = json.loads(Path(__file__).with_name("guidance_holdout.json").read_text(encoding="utf-8"))
STOCK = Inventory(("地板入住对照",), ("墙面清洁", "地板划痕修复"))


def reply(d, answer):
    q = next(q for q in d.agent.guidance.questions if q.answer is None)
    return advance(
        d,
        AnswerQuestion(
            action="answer_question",
            questionId=q.id,
            answer=answer,
            requestId="reply-" + q.id,
            runId=d.agent.runId,
            inputRev=d.inputRev,
            expectedProgressRev=d.progressRev,
        ),
    )


def replay(goal, mode):
    metrics = Metrics()
    d = run_case(initial_order(goal, mode))
    before = protected(d.model_copy(deep=True))
    assist(d, goal, mode, STOCK, metrics)
    g = d.agent.guidance
    route = ["none", None, None, None]
    path = []
    states = [d]
    if g:
        route = [
            g.gap,
            g.tool,
            g.questions[0].id,
            g.questions[1].id if len(g.questions) > 1 else None,
        ]
        yes = reply(d, "available")
        if yes.agent.guidance.status != "available":
            raise RuntimeError("answer did not stop")
        states.append(yes)
        current = d
        while current.agent.guidance.status == "asking":
            current = reply(current, "missing")
            states.append(current)
            path.append(current.agent.guidance.status)
            if len(path) > 2:
                raise RuntimeError("unbounded follow-up")
        if path[-1] != "unresolved":
            raise RuntimeError("unexpected result")
    # createHandoff is a one-time instruction, not persisted state.
    if protected(d) != before:
        raise RuntimeError("planning changed business state")
    for i, state in enumerate(states[1:]):
        # Two parallel branches (available / missing), then an optional second reply.
        expected = d.model_copy(
            update={"createHandoff": False, "progressRev": d.progressRev + max(1, i)}
        )
        if protected(state) != protected(expected):
            raise RuntimeError("business state changed")
    return dict(
        route=route,
        steps=d.agent.steps,
        missingPath=path,
        remaining=d.agent.remainingSteps,
        **asdict(metrics),
    )


def experiment(live=False, holdout=False, start_at=1):
    cases = HOLDOUT if holdout else CASES
    if not 1 <= start_at <= len(cases):
        raise ValueError("invalid case number")
    cases = cases[start_at - 1 :]
    rows = []
    for goal, *expected in cases:
        row = {"goal": goal, "expected": expected, "rules": replay(goal, "rules")}
        rows.append(row)
        if live:
            row["provider"] = replay(goal, "provider")
            if row["provider"]["outcome"] in ("timeout", "unavailable", "unconfigured"):
                break
    summary = {}
    for mode in ["rules", "provider"] if live else ["rules"]:
        results = [r[mode] for r in rows]
        summary[mode] = {
            k: sum(r[mode]["route"][:i] == r["expected"][:i] for r in rows)
            for i, k in enumerate(["gap", "gapTool", "first", "full"], 1)
        }
        if mode == "provider":
            summary[mode].update(
                accepted=sum(r["outcome"] == "accepted" for r in results),
                medianMs=round(median(r["elapsedMs"] for r in results), 2),
                inputTokens=sum(r["inputTokens"] or 0 for r in results),
                outputTokens=sum(r["outputTokens"] or 0 for r in results),
            )
    return dict(
        model=TONGJI_MODEL if live else None,
        text=TEXT,
        proceeding="arbitration",
        inventory=asdict(STOCK),
        suite="holdout" if holdout else "development",
        startAt=start_at,
        planned=len(cases),
        total=len(rows),
        summary=summary,
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="仅向同济发送固定合成诉求，最多 17 次")
    parser.add_argument(
        "--holdout", action="store_true", help="使用未参与修改提示词的 10 条合成样例"
    )
    parser.add_argument(
        "--start-at", type=int, default=1, help="指定首条编号，从 1 开始。用于中断后单独补测。"
    )
    opts = parser.parse_args()
    result = experiment(opts.live, opts.holdout, opts.start_at)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if opts.live and result["summary"]["provider"]["accepted"] != result["planned"]:
        raise SystemExit("Incomplete or fallback results. See outcome.")
