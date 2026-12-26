"""Synthetic end-to-end checks against a disposable PostgreSQL test database."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.db import SessionLocal
from backend.main import app
from backend.models import AuditEvent
from backend.tests.test_mvp_domain import _create_case, _drain_jobs, _register

DEMO = Path(__file__).resolve().parents[2] / "demo"
CONFLICT = "第一条 押金为6200元。\n第二条 补充协议约定押金6500元。乙方无需赔偿自然损耗。"


def submit(client, headers, case, text, *, complete=True):
    uploaded = (
        client.post(
            f"/api/v1/cases/{case}/files",
            headers=headers,
            data={"kind": "contract"},
            files={"file": ("demo.txt", text.encode(), "text/plain")},
        )
        .raise_for_status()
        .json()
    )
    result = (
        client.post(
            f"/api/v1/cases/{case}/contract-reviews",
            headers=headers,
            json={"file_id": uploaded["id"]},
        )
        .raise_for_status()
        .json()
    )
    path = "/api/v1/contract-reviews/" + result["review"]["id"]
    if complete:
        _drain_jobs()
    return path, client.get(path).raise_for_status().json()


@pytest.fixture
def conflict(client):
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, CONFLICT)
    plan = review["agent"]
    cmd = {
        "action": "resolve_deposit",
        "requestId": "selection",
        "runId": plan["runId"],
        "expectedProgressRev": plan["progressRev"],
        "inputRev": plan["inputRev"],
        "todoId": "deposit-1",
        "optionId": "opt-2",
    }
    return headers, case, path, cmd


def test_choice_confirm_reconcile_correct(client, conflict):
    headers, case, path, cmd = conflict
    calc = f"/api/v1/cases/{case}/reconciliations"
    review = client.get(path).json()
    options = review["agent"]["todos"][0]["options"]
    assert [o["amountFen"] for o in options] == [620000, 650000]
    assert options[1]["refs"] == [{"page": 1, "text": "第二条 补充协议约定押金6500元。"}]
    assert "deposit" not in review["fields"]
    assert client.post(path + "/confirm", headers=headers).status_code == 409
    assert client.post(calc, headers=headers, json={"deposit_amount": 6200}).status_code == 409

    action = path + "/agent/actions"
    selected = client.post(action, headers=headers, json=cmd).raise_for_status().json()
    assert selected["confirmed_at"] is None
    assert selected["fields"]["deposit"]["value"] == 6500
    assert selected["agent"]["depositFen"] == 650000
    assert client.get(path).json() == selected
    assert client.post(action, headers=headers, json=cmd).json() == selected
    assert client.post(action, headers=headers, json=dict(cmd, optionId="opt-1")).status_code == 409
    with SessionLocal() as db:
        rows = db.scalars(select(AuditEvent).where(AuditEvent.action == "核对合同押金候选")).all()
        assert len(rows) == 1
    assert client.post(calc, headers=headers, json={"deposit_amount": 6500}).status_code == 409
    stale = {**headers, "X-Review-Version": "1.1"}
    assert client.post(path + "/confirm", headers=stale).status_code == 409
    version = {**headers, "X-Review-Version": "1.2"}
    client.post(path + "/confirm", headers=version).raise_for_status()
    assert client.post(calc, headers=headers, json={"deposit_amount": 6200}).status_code == 409
    result = (
        client.post(calc, headers=headers, json={"deposit_amount": 6500}).raise_for_status().json()
    )
    assert result["result"]["refund_low"] == 6500
    assert result["result"]["review_id"] == review["id"]
    confirm = "/api/v1/reconciliations/" + result["id"] + "/confirm"
    client.post(confirm, headers=headers).raise_for_status()
    corrected = (
        client.post(
            path + "/pages/1/correct",
            headers=version,
            json={"text": CONFLICT.replace("6500", "6800")},
        )
        .raise_for_status()
        .json()
    )
    assert corrected["revision"] == 2 and corrected["confirmed_at"] is None
    assert corrected["agent"]["runId"] != cmd["runId"]
    assert corrected["agent"]["depositFen"] is None
    assert client.post(action, headers=headers, json=cmd).status_code == 409
    assert (
        client.post(path + "/pages/1/correct", headers=version, json={"text": CONFLICT}).status_code
        == 409
    )
    assert client.get(calc).json()[0]["status"] == "superseded"
    assert client.post(confirm, headers=headers).status_code == 409


def test_ownership_request_shape_and_newer_upload(client, conflict):
    headers, case, path, cmd = conflict
    action = path + "/agent/actions"
    with TestClient(app) as other:
        other_headers = _register(other, "13800138002")
        assert other.get(path).status_code == 403
        assert other.post(action, headers=other_headers, json=cmd).status_code == 403
    assert client.post(action, json=cmd).status_code == 403
    for fields in ({"amountFen": 1}, {"action": "request_handoff"}, {"action": "check_item"}):
        assert client.post(action, headers=headers, json={**cmd, **fields}).status_code == 422
    for fields in (
        {"optionId": "fake"},
        {"runId": "old"},
        {"inputRev": 9},
        {"expectedProgressRev": 9},
    ):
        assert client.post(action, headers=headers, json={**cmd, **fields}).status_code == 409
    _, queued = submit(client, headers, case, "押金为2500元。", complete=False)
    assert queued["agent"] is None
    assert client.post(action, headers=headers, json=cmd).status_code == 409


def test_concurrent_choices_commit_once(client, conflict):
    headers, _, path, cmd = conflict
    barrier = Barrier(2)

    def choose(n):
        with TestClient(app) as tab:
            tab.cookies.update(client.cookies)
            barrier.wait(timeout=10)
            return tab.post(
                path + "/agent/actions",
                headers=headers,
                json=dict(cmd, requestId=f"tab-{n}", optionId=f"opt-{n}"),
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(choose, [1, 2])) == [200, 409]
    assert client.get(path).json()["agent"]["progressRev"] == 2


@pytest.mark.parametrize(
    ("text", "fen", "reason"),
    [
        ("月租5000元，未载明押金。", None, "missing_deposit"),
        ("合同保证金为2,500.50元。押金为2500.50元。", 250050, "unclear_clause"),
        ("甲" * 12001 + "押金为3500元。", None, "too_long"),
    ],
    ids=("missing_deposit", "unclear_clause", "too_long"),
)
def test_missing_duplicate_and_oversized(client, text, fen, reason):
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, text)
    assert review["agent"]["reason"] == reason
    assert review["agent"].get("depositFen") == fen
    if fen is None:
        assert "deposit" not in review["fields"]
        expected = 409 if reason == "too_long" else 200
        assert client.post(path + "/confirm", headers=headers).status_code == expected
        assert (
            client.post(
                f"/api/v1/cases/{case}/reconciliations",
                headers=headers,
                json={"deposit_amount": 3500},
            ).status_code
            == 409
        )


def test_rules_and_agent_are_distinct(client):
    headers = _register(client)
    case = _create_case(client, headers)
    text = (DEMO / "演示上传文件/01_合同审查/主流程合同-3500元.txt").read_text(encoding="utf-8")
    for sample in (text, text.replace("自然损耗可从", "自然损耗不得从")):
        _, review = submit(client, headers, case, sample)
        assert review["agent"]["depositFen"] == 350000
        assert review["agent"]["clauseRisk"] == "review"
        assert any(t["kind"] == "check_clause" for t in review["agent"]["todos"])
    _, positive = submit(client, headers, case, text)
    assert "R-LEASE-02" in {item["rule_id"] for item in positive["findings"]}
    _, negated = submit(client, headers, case, text.replace("自然损耗可从", "自然损耗不得从"))
    assert "R-LEASE-02" not in {item["rule_id"] for item in negated["findings"]}


def test_page_reference_and_low_confidence_block(client, monkeypatch):
    headers = _register(client)
    case = _create_case(client, headers)
    pages = [
        {"page": 1, "text": "合同押金为3300元。", "confidence": 1.0, "needs_review": False},
        {"page": 2, "text": "补充条款押金为3600元。", "confidence": 0.55, "needs_review": True},
    ]
    monkeypatch.setattr("backend.mvp_service.extract_pages", lambda *_: pages)
    path, review = submit(client, headers, case, "模拟分页输入")
    plan = review["agent"]
    assert plan["todos"][0]["options"][1]["refs"][0]["page"] == 2
    cmd = {
        "action": "resolve_deposit",
        "requestId": "tab",
        "runId": plan["runId"],
        "expectedProgressRev": 1,
        "inputRev": 1,
        "todoId": "deposit-1",
        "optionId": "opt-2",
    }
    action = path + "/agent/actions"
    assert client.post(action, headers=headers, json=cmd).status_code == 409
    saved = (
        client.post(path + "/pages/2/correct", headers=headers, json={"text": pages[1]["text"]})
        .raise_for_status()
        .json()
    )
    cmd["runId"] = saved["agent"]["runId"]
    selected = client.post(action, headers=headers, json=cmd).raise_for_status().json()
    assert selected["agent"]["selectedRefs"] == [{"page": 2, "text": pages[1]["text"]}]


def test_replay_snapshot():
    import json

    from scripts.agent_poc import run

    reference = DEMO.parent / "evidence" / "agent" / "round6.json"
    assert run() == json.loads(reference.read_text(encoding="utf-8"))


def test_openapi_exposes_review_plan_and_restricted_action():
    schema = app.openapi()
    endpoint = schema["paths"]["/api/v1/contract-reviews/{review_id}/agent/actions"]["post"]
    action = endpoint["requestBody"]["content"]["application/json"]["schema"]
    assert action["$ref"].endswith("/ResolveDeposit")
    assert "agent" in schema["components"]["schemas"]["ReviewResponse"]["properties"]
    assert "agent_state" not in schema["components"]["schemas"]["ReviewResponse"]["properties"]
