"""Run one synthetic case through FastAPI and a temporary DB. No live calls by default."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from leaseguard.app import create_app  # noqa: E402
from leaseguard.samples import fixture  # noqa: E402


def trial(db, mode):
    log = []

    def record(action, case):
        s = case["snapshot"]
        g = s["agent"]["guidance"]
        assert g and g["source"] == mode, "No valid plan for demonstration"
        log.append(
            dict(
                action=action,
                inputRev=s["inputRev"],
                progressRev=s["progressRev"],
                status=g["status"],
                question=next((q["id"] for q in g["questions"] if q["answer"] is None), None)
                if g["status"] == "asking"
                else None,
                answers={q["id"]: q["answer"] for q in g["questions"] if q["answer"]},
                handoff=s["handoff"]["status"],
                shared=s["handoff"]["shared"],
                depositFen=case["review"]["depositFen"],
                rangeFen=s["rangeFen"],
                confirmed=s["confirmedVersion"],
            )
        )

    def command(case, request_id, **fields):
        s = case["snapshot"]
        return dict(
            requestId=request_id,
            runId=s["agent"]["runId"],
            inputRev=s["inputRev"],
            expectedProgressRev=s["progressRev"],
            **fields,
        )

    payload = dict(
        text=fixture("agent-fixture.json")["text"],
        facts={"proceeding": "arbitration"},
        goal="入住时地板已划伤，想先核对当时的照片。",
    )
    with TestClient(create_app(db=db)) as client:
        case = client.post("/api/v1/reviews", json=payload).raise_for_status().json()
        url = "/api/v1/cases/" + case["snapshot"]["caseId"]
        path = url + "/agent/actions"
        record("review_started", case)
        g = case["snapshot"]["agent"]["guidance"]
        assert g["tool"] == "evidence_gaps" and log[-1]["question"] == "photo"
        first = command(case, "one", action="answer_question", questionId="photo", answer="missing")
        second = client.post(path, json=first).raise_for_status().json()
        record("missing", second)
    with TestClient(create_app(db=db)) as client:
        restored = client.get(url).raise_for_status().json()
        assert restored == second and log[-1]["question"] == "checklist"
        stale = client.post(path, json={**first, "requestId": "late"}).status_code
        assert stale == 409
        followup = command(
            restored, "two", action="answer_question", questionId="checklist", answer="available"
        )
        third = client.post(path, json=followup).raise_for_status().json()
        record("resumed_available", third)
        assert client.post(path, json=first).json() == third
        assert all(row["depositFen"] is None and row["rangeFen"] is None for row in log)
        choice = command(
            third, "pick", action="resolve_deposit", todoId="deposit-1", optionId="opt-2"
        )
        chosen = client.post(path, json=choice).raise_for_status().json()
        record("tenant_selected_opt_2", chosen)
        assert all(not row["shared"] and row["confirmed"] is None for row in log)
        assert log[-1]["status"] == "outdated" and log[-1]["rangeFen"] == [450000, 530000]
        return dict(
            mode=mode,
            source=payload,
            gap=g["gap"],
            tool=g["tool"],
            finding=g["finding"],
            staleHttpStatus=stale,
            states=log,
            steps=chosen["snapshot"]["agent"]["steps"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="使用同济模型处理一次合成诉求")
    mode = "provider" if parser.parse_args().live else "rules"
    with TemporaryDirectory() as tmp, patch.dict(os.environ, LG_PLANNER=mode):
        print(json.dumps(trial(Path(tmp) / "flow.sqlite", mode), ensure_ascii=False, indent=2))
