"""Paired, same-case replays. No template patch, label lookup or live I/O by default."""

import argparse
import json
import os
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from leaseguard.app import create_app

from .dispute_poc import RECORD, load, playback


def command(case, action, **fields):
    s = case["snapshot"]
    return dict(
        requestId=uuid4().hex,
        runId=s["agent"]["runId"],
        expectedProgressRev=s["progressRev"],
        inputRev=s["inputRev"],
        action=action,
        **fields,
    )


def create(client, name):
    fixture = client.get("/api/v1/info").raise_for_status().json()["inventories"][name]
    data = dict(inventory=name, text=fixture["text"], goal=fixture["goal"])
    return client.post("/api/v1/reviews", json=data).raise_for_status().json()


def url(case):
    return "/api/v1/cases/" + case["review"]["caseId"]


def post(client, case, cmd):
    path = "/evidence" if cmd["action"] in ("archive_item", "check_item") else "/agent/actions"
    return client.post(url(case) + path, json=cmd)


def step(client, case, action, **fields):
    return post(client, case, command(case, action, **fields)).raise_for_status().json()


def trace(case):
    s = case["snapshot"]
    a = s["agent"]
    p = a["itemPlan"]
    g = a["guidance"]
    return dict(
        inputRev=s["inputRev"],
        progressRev=s["progressRev"],
        status=p["inventoryStatus"],
        refs=len(p["refs"]),
        source=g["source"] if g else None,
        tool=g["tool"] if g else None,
        finding=g["finding"] if g else "",
        questions=[q["id"] for q in g["questions"]] if g else [],
        answerState=g["status"] if g else None,
        support=[c["support"] for c in case["claims"]],
        confirmed=s["confirmedVersion"],
        rangeFen=s["rangeFen"],
    )


def trial(client, name, index):
    c = create(client, name)
    focus = c["inventory"][index]["focus"]
    log = {"intake": trace(c)}
    c = step(client, c, "select_focus", focus=focus)
    log["selected"] = trace(c)
    q1, q2 = log["selected"]["questions"]
    c = step(client, c, "answer_question", focus=focus, questionId=q1, answer="available")
    log["available"] = trace(c)
    c = client.post(url(c) + "/calculate", json={"inputRev": 1}).raise_for_status().json()
    c = (
        client.post(url(c) + "/confirm", json={"inputRev": 1, "reconVersion": 1})
        .raise_for_status()
        .json()
    )
    log["v1"] = trace(c)
    for i, kind in enumerate([q1, q2], 1):
        c = step(client, c, "archive_item", focus=focus, kind=kind, sourceChecked=True)
        log[f"archive{i}"] = trace(c)
        if i == 1:
            stale = command(c, "answer_question", focus=focus, questionId=q2, answer="missing")
        ref = c["inventory"][index]["records"][-1]["ref"]
        c = step(client, c, "check_item", focus=focus, ref=ref, sourceChecked=True)
        log[f"check{i}"] = trace(c)
    stale_code = post(client, c, stale).status_code
    assert stale_code == 409
    assert c == client.get(url(c)).raise_for_status().json()
    c = (
        client.post(url(c) + "/calculate", json={"inputRev": c["snapshot"]["inputRev"]})
        .raise_for_status()
        .json()
    )
    log["recalculated"] = trace(c)
    return dict(actions=log, staleHttpStatus=stale_code, remaining=c["snapshot"]["gaps"])


def experiment(live=False):
    output = {}
    for mode in ["live"] if live else ["rules", "replay"]:
        with (
            TemporaryDirectory() as tmp,
            patch.dict(os.environ, LG_PLANNER="rules" if mode == "rules" else "provider"),
            patch("agent.guidance.infer", playback(load(RECORD)))
            if mode == "replay"
            else nullcontext(),
            nullcontext()
            if live
            else patch("agent.provider.complete", side_effect=AssertionError("offline")),
            TestClient(create_app(db=Path(tmp) / "items.db")) as client,
        ):
            rows = output[mode] = {}
            for pair, name, index in [
                ("F1-F2", "lock", 0),
                ("A1-A2", "fees", 1),
                ("A3-A4", "tile", 0),
            ]:
                rows[pair] = trial(client, name, index)
                if live:
                    break
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="只向同济发送一次换锁案例的合成诉求")
    live = parser.parse_args().live
    output = experiment(live)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    if live and output["live"]["F1-F2"]["actions"]["selected"]["source"] != "provider":
        raise SystemExit("model not accepted")
