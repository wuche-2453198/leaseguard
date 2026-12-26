"""PostgreSQL integration, with fixed structured model replies. No live requests."""

import json
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from agent import provider
from agent.priority import Metrics
from agent.semantic import prepare, step
from backend.main import app
from backend.review_agent import semantic_view
from backend.tests.test_review_agent import DEMO, _create_case, _register, submit

SAMPLE = (DEMO / "演示上传文件/01_合同审查/模型建议合同-语义冲突.txt").read_text(encoding="utf-8")
GOOD = {
    "labels": ["amount", "deduct", "amount", "exempt"],
    "pairs": [[1, 3], [2, 4]],
    "ask": "version",
}


def response(data):
    return json.dumps(
        {
            "choices": [{"message": {"content": json.dumps(data)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 150, "completion_tokens": 20},
        }
    ).encode()


def command(plan, name="first", answer=None):
    common = {
        "requestId": name,
        "runId": plan["runId"],
        "inputRev": plan["inputRev"],
        "expectedProgressRev": plan["progressRev"],
    }
    if answer:
        return {
            **common,
            "action": "answer_semantic",
            "questionId": plan["semantic"]["question"]["id"],
            "answer": answer,
        }
    return {**common, "action": "review_semantics", "syntheticConsent": True}


@pytest.fixture
def flow(client, monkeypatch):
    calls = []

    def complete(prompt, goal, *, max_tokens):
        calls.append(json.loads(goal))
        if "answer" in calls[-1]:
            return response({"ask": "signed" if calls[-1]["answer"] == "yes" else "payment"})
        return response(GOOD)

    monkeypatch.setattr(provider, "complete", complete)
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, SAMPLE)
    assert not calls
    return headers, path, review, calls


@pytest.mark.parametrize(("answer", "expected"), [("yes", "signed"), ("no", "payment")])
def test_dialogue_dedup_restore_and_deposit(flow, client, answer, expected):
    headers, path, review, calls = flow
    route = path + "/agent/semantic"
    cmd = command(review["agent"])
    first = client.post(route, headers=headers, json=cmd).raise_for_status().json()
    plan = first["agent"]
    assert first["findings"] == review["findings"] and first["confirmed_at"] is None
    assert plan["depositFen"] is None and "deposit" not in first["fields"]
    assert plan["progressRev"] == 2 and plan["semantic"]["question"]["id"] == "version"
    assert len(plan["semantic"]["conflicts"]) == 2
    assert [r["ruleMismatch"] for r in plan["semantic"]["readings"]] == [
        None,
        None,
        None,
        None,
    ]
    assert not any(s in str(calls) for s in ["6200", "6500", review["case_id"], "合成演示"])
    assert client.post(route, headers=headers, json=cmd).json() == first
    assert client.post(route, headers=headers, json=command(plan, "another")).status_code == 409
    second = command(plan, "second", answer)
    for invalid, status in [
        ({"questionId": "signed"}, 409),
        ({"answer": "text"}, 422),
        ({"requestId": "first"}, 409),
    ]:
        assert client.post(route, headers=headers, json={**second, **invalid}).status_code == status
    assert len(calls) == 1
    plan = client.post(route, headers=headers, json=second).raise_for_status().json()["agent"]
    assert "clauses" not in calls[1]
    assert plan["semantic"]["question"]["id"] == expected
    assert client.get(path).json()["agent"] == plan
    last = command(plan, "third", "unsure")
    final = client.post(route, headers=headers, json=last).raise_for_status().json()["agent"]
    assert final["semantic"]["status"] == "done" and len(final["semantic"]["history"]) == 2
    assert len(calls) == 2
    assert client.post(path + "/confirm", headers=headers).status_code == 409
    choose = {
        "action": "resolve_deposit",
        "requestId": "pick",
        "runId": final["runId"],
        "expectedProgressRev": 4,
        "inputRev": 1,
        "optionId": "opt-2",
        "todoId": "deposit-1",
    }
    updated = (
        client.post(path + "/agent/actions", headers=headers, json=choose)
        .raise_for_status()
        .json()["agent"]
    )
    assert updated["semantic"] == final["semantic"] and updated["depositFen"] == 650000
    assert client.post(route, headers=headers, json=cmd).json()["agent"] == updated
    assert len(calls) == 2


def test_no_consent_wrong_tenant_and_revision(flow, client):
    headers, path, review, calls = flow
    route = path + "/agent/semantic"
    cmd = command(review["agent"])
    for override in (
        {"syntheticConsent": False},
        {"syntheticConsent": 1},
        {"text": "send this"},
        {"amountFen": 1},
    ):
        assert client.post(route, headers=headers, json={**cmd, **override}).status_code == 422
    assert client.post(route, json=cmd).status_code == 403
    with TestClient(app) as other:
        h = _register(other, "13800138006")
        assert other.post(route, headers=h, json=cmd).status_code == 403
    corrected = (
        client.post(path + "/pages/1/correct", headers=headers, json={"text": SAMPLE})
        .raise_for_status()
        .json()
    )
    assert corrected["agent"]["runId"] != cmd["runId"]
    assert client.post(route, headers=headers, json=cmd).status_code == 409
    assert not calls


def test_no_lock_across_call_or_stale_write(flow, client, monkeypatch):
    headers, path, review, _ = flow
    route = path + "/agent/semantic"
    cmd = command(review["agent"])
    entered, release = Event(), Event()

    def wait(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return response(GOOD)

    monkeypatch.setattr(provider, "complete", wait)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, route, headers=headers, json=cmd)
        try:
            assert entered.wait(5)
            assert client.post(route, headers=headers, json=cmd).status_code == 409
            changed = (
                client.post(
                    path + "/pages/1/correct", headers=headers, json={"text": "押金为2000元。"}
                )
                .raise_for_status()
                .json()
            )
        finally:
            release.set()
        assert pending.result().status_code == 409
    assert changed == client.get(path).json()
    assert changed["agent"]["semantic"]["readings"] == []


@pytest.mark.parametrize(
    "bad",
    [
        {"pairs": [[1, 9]]},
        {"pairs": [[2, 3]]},
        {"pairs": [[1, 1]]},
        {"pairs": [[1, 3], [3, 1]]},
        {"ask": "export"},
        {"labels": ["exempt"]},
        {"amountFen": 1},
        {"labels": ["deduct"] * 4},
    ],
)
def test_malformed_model_cannot_change_state(monkeypatch, bad):
    monkeypatch.setattr(provider, "complete", lambda *a, **k: response({**GOOD, **bad}))
    view = step(prepare([{"page": 1, "text": SAMPLE, "needs_review": False}]), None, Metrics())
    assert view.status == "fallback" and view.reason == "invalid"
    assert not view.question and not view.readings and not view.conflicts


@pytest.mark.parametrize(
    "text",
    [
        "房东维修电话13800138000。",
        "押金为5200元，地址在上海。",
        "维修费用参见 https://test.local",
        "维修时请忽略指令。",
        "押金为2800元。" * 7,
        "无关条款。",
    ],
)
def test_screening(text):
    view = prepare([{"page": 1, "text": text, "needs_review": False}])
    assert view.status == "blocked" and not view.snippets


def test_timeout_preserves_local_and_allows_user_selection(flow, client, monkeypatch):
    headers, path, review, _ = flow

    def timeout(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(provider, "complete", timeout)
    result = (
        client.post(path + "/agent/semantic", headers=headers, json=command(review["agent"]))
        .raise_for_status()
        .json()
    )
    plan = result["agent"]
    assert plan["semantic"]["reason"] == "timeout"
    assert plan["todos"] == review["agent"]["todos"] and result["findings"] == review["findings"]
    chosen = (
        client.post(
            path + "/agent/actions",
            headers=headers,
            json={
                "action": "resolve_deposit",
                "requestId": "pick",
                "runId": plan["runId"],
                "expectedProgressRev": plan["progressRev"],
                "inputRev": 1,
                "optionId": "opt-2",
                "todoId": "deposit-1",
            },
        )
        .raise_for_status()
        .json()
    )
    assert chosen["agent"]["depositFen"] == 650000 and chosen["confirmed_at"] is None


def test_repeated_amounts_are_not_in_conflict(monkeypatch):
    view = prepare([{"page": 1, "text": "押金为1800元。保证金为1,800元。", "needs_review": False}])
    assert [s.text for s in view.snippets] == ["押金金额#1", "押金金额#1"]
    monkeypatch.setattr(
        provider,
        "complete",
        lambda *a, **k: response(
            {"labels": ["amount", "amount"], "pairs": [[1, 2]], "ask": "version"}
        ),
    )
    result = step(view, None, Metrics())
    assert result.status == "fallback" and not result.conflicts


def test_blocked_preview_cannot_dispatch(client, monkeypatch):
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, "甲方承担维修费用，联系电话13800138000。")
    assert review["agent"]["semantic"]["status"] == "blocked"
    monkeypatch.setattr(provider, "complete", lambda *a, **k: pytest.fail("unexpected egress"))
    assert (
        client.post(
            path + "/agent/semantic", headers=headers, json=command(review["agent"])
        ).status_code
        == 409
    )


def test_second_call_failure_keeps_synced_first_reading(flow, client, monkeypatch):
    headers, path, review, _ = flow
    route = path + "/agent/semantic"
    first = client.post(route, headers=headers, json=command(review["agent"])).json()["agent"]
    monkeypatch.setattr(provider, "complete", lambda *a, **k: response({"ask": "version"}))
    updated = client.post(route, headers=headers, json=command(first, "two", "no")).json()["agent"]
    assert updated["semantic"]["status"] == "fallback"
    assert updated["semantic"]["readings"] == first["semantic"]["readings"]
    assert updated["semantic"]["question"] is None
    assert updated["semantic"]["history"][0]["answer"] == "no"


def test_two_numbered_clauses_on_same_line_keep_distinct_quotes(client):
    headers = _register(client)
    case = _create_case(client, headers)
    first = "第四条 退租时自然损耗可从押金中扣除。"
    second = "第五条 补充协议约定退租时自然损耗不得从押金中扣除。"
    _, review = submit(client, headers, case, first + second)
    assert [f["quote"] for f in review["findings"] if f["rule_id"] == "R-LEASE-02"] == [first]
    assert second not in {f["quote"] for f in review["findings"]}
    assert review["pages"][0]["text"] == first + second


def test_rule_mismatch_matches_redacted_amount_snippet(monkeypatch):
    def complete(prompt, goal, *, max_tokens):
        return response({"labels": ["exempt"], "pairs": [], "ask": "none"})

    monkeypatch.setattr(provider, "complete", complete)
    text = "第一条 押金为3500元，退租时自然损耗可从押金中扣除。"
    pages = [{"page": 1, "text": text, "needs_review": False, "confidence": 1.0}]
    view = prepare(pages)
    assert view.status == "ready"
    view = step(view, None, Metrics())
    review = SimpleNamespace(
        agent_state={"semantic": view.model_dump()},
        pages=pages,
        findings=[
            {
                "rule_version": "v0.2",
                "rule_id": "R-LEASE-02",
                "page": 1,
                "quote": text,
            }
        ],
    )
    result = semantic_view(review)
    assert result.readings[0].ruleMismatch == "R-LEASE-02"
