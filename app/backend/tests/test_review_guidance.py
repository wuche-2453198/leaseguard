"""Next-step guidance: the legacy assist()/AnswerQuestion flow behind the review API."""

import copy
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from agent import provider
from agent.guidance import QUESTIONS
from backend.db import SessionLocal
from backend.main import app
from backend.models import AuditEvent, ContractReview, Reconciliation
from backend.tests.test_mvp_domain import _create_case, _drain_jobs, _register
from backend.tests.test_review_agent import DEMO, submit

CONFLICT = "第一条 押金为6200元。\n第二条 补充协议约定押金6500元。乙方无需赔偿自然损耗。"
DEMO_TEXT = (DEMO / "演示上传文件/01_合同审查/主流程合同-3500元.txt").read_text(encoding="utf-8")
PAYMENT_FINDING = "原文有 2 个不同押金金额，共 2 处引用，尚未选定。"
PAYMENT_AFTER_PICK = "合同中已定位押金约定，实际付款仍需对照凭证。"
PAYMENT_PLAN = {"gap": "payment", "tool": "deposit_refs", "ask": "receipt", "ifMissing": "transfer"}
VERSION_PLAN = {"gap": "version", "tool": "deposit_refs", "ask": "signed", "ifMissing": "rider"}


def _reply(content, prompt_tokens=120, completion_tokens=30):
    return json.dumps(
        {
            "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
        }
    ).encode()


def _raise(error):
    def complete(*args, **kwargs):
        raise error

    return complete


def _review(client, text=CONFLICT, phone="13800138000"):
    headers = _register(client, phone)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, text)
    return headers, case, path, review


def _guidance(plan, name="g-1", *, goal="先核对押金收据", consent=False, **overrides):
    return {
        "action": "request_guidance",
        "requestId": name,
        "runId": plan["runId"],
        "inputRev": plan["inputRev"],
        "expectedProgressRev": plan["progressRev"],
        "goal": goal,
        "syntheticConsent": consent,
        **overrides,
    }


def _answer(plan, name, question, answer, **overrides):
    return {
        "action": "answer_question",
        "requestId": name,
        "runId": plan["runId"],
        "inputRev": plan["inputRev"],
        "expectedProgressRev": plan["progressRev"],
        "focus": None,
        "questionId": question,
        "answer": answer,
        **overrides,
    }


def _stored(path):
    review_id = uuid.UUID(path.rsplit("/", 1)[-1])
    with SessionLocal() as db:
        row = db.get(ContractReview, review_id)
        assert row is not None
        return copy.deepcopy(row.agent_state or {})


def _audits(action):
    with SessionLocal() as db:
        rows = db.scalars(
            select(AuditEvent).where(AuditEvent.action == action).order_by(AuditEvent.created_at)
        ).all()
        return [dict(row.detail or {}) for row in rows]


def _post(client, path, headers, payload):
    return client.post(path + "/agent/guidance", headers=headers, json=payload)


def _plan(client, path):
    return client.get(path).raise_for_status().json()["agent"]


def test_rules_guidance_success(client):
    headers, case, path, review = _review(client)
    plan = review["agent"]
    assert plan["guidance"] is None and "guidance" in plan
    assert plan["progressRev"] == 1 and plan["inputRev"] == 1
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 6
    with SessionLocal() as db:
        reconciliation = Reconciliation(
            case_id=uuid.UUID(case), revision=1, deposit_amount=6200, input_hash="draft"
        )
        db.add(reconciliation)
        db.commit()
        reconciliation_id = reconciliation.id

    command = _guidance(plan, "g-1", goal="先核对押金收据")
    response = _post(client, path, headers, command)
    assert response.status_code == 200, response.text
    body = response.json()
    agent = body["agent"]
    guide = agent["guidance"]
    assert guide == {
        "source": "rules",
        "sourceInputRev": 1,
        "gap": "payment",
        "tool": "deposit_refs",
        "finding": PAYMENT_FINDING,
        "questions": [
            {"id": "receipt", "text": QUESTIONS["receipt"], "answer": None},
            {"id": "transfer", "text": QUESTIONS["transfer"], "answer": None},
        ],
        "status": "asking",
        "nextTip": "",
    }
    assert agent["progressRev"] == 2 and agent["inputRev"] == 1
    assert agent["runId"] == plan["runId"]
    assert agent["todos"] == plan["todos"] and agent["depositFen"] is None
    assert agent["steps"] == ["extract", "classify", "ask_deposit", "deposit_refs", "ask_receipt"]
    # Guidance never edits review fields, findings, confirmation or reconciliation drafts.
    for key in ("fields", "findings", "missing_terms", "pages", "revision", "confirmed_at", "status"):
        assert body[key] == review[key]
    assert client.get(path).json() == body

    state = _stored(path)
    decision = state["decision"]
    assert decision["agent"]["remainingSteps"] == 5
    assert state["guidanceReceipts"] == {"g-1": command}
    assert "guidanceLease" not in state
    audits = _audits("生成下一步建议")
    assert audits == [
        {"source": "rules", "provider_outcome": "skipped", "gap": "payment", "tool": "deposit_refs"}
    ]
    assert "先核对押金收据" not in json.dumps(audits, ensure_ascii=False)
    with SessionLocal() as db:
        assert db.get(Reconciliation, reconciliation_id).status == "draft"


@pytest.mark.parametrize(
    ("text", "goal", "gap", "tool", "questions", "finding"),
    [
        (
            CONFLICT,
            "先看签字合同版本",
            "version",
            "deposit_refs",
            ["signed", "rider"],
            PAYMENT_FINDING,
        ),
        (
            DEMO_TEXT,
            "自然损耗由谁承担责任",
            "wear",
            "clause_refs",
            ["wear_text", "wear_addendum"],
            "已定位自然损耗条款，但责任表述不明确。",
        ),
        (
            DEMO_TEXT,
            "先核对押金收据",
            "payment",
            "deposit_refs",
            ["receipt", "transfer"],
            PAYMENT_AFTER_PICK,
        ),
    ],
)
def test_rules_guidance_supported_gaps(client, text, goal, gap, tool, questions, finding):
    headers, _, path, review = _review(client, text)
    response = _post(client, path, headers, _guidance(review["agent"], "g-1", goal=goal))
    assert response.status_code == 200, response.text
    agent = response.json()["agent"]
    guide = agent["guidance"]
    assert guide["source"] == "rules"
    assert (guide["gap"], guide["tool"], guide["finding"]) == (gap, tool, finding)
    assert [question["id"] for question in guide["questions"]] == questions
    assert guide["status"] == "asking" and guide["sourceInputRev"] == 1
    assert agent["progressRev"] == 2
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 5


def test_answer_missing_twice_reaches_unresolved(client):
    headers, _, path, review = _review(client)
    first = _post(client, path, headers, _guidance(review["agent"], "g-1"))
    assert first.status_code == 200
    asking = first.json()["agent"]
    assert asking["guidance"]["status"] == "asking"

    replied = _post(client, path, headers, _answer(asking, "a-1", "receipt", "missing"))
    assert replied.status_code == 200, replied.text
    body = replied.json()
    agent = body["agent"]
    guide = agent["guidance"]
    assert agent["progressRev"] == 3 and agent["inputRev"] == 1
    assert guide["status"] == "asking" and guide["nextTip"] == ""
    assert [q["answer"] for q in guide["questions"]] == ["missing", None]
    assert agent["steps"][-2:] == ["answered_receipt", "ask_transfer"]
    for key in ("fields", "findings", "confirmed_at", "revision"):
        assert body[key] == review[key]

    # A second different requestId cannot answer the already-answered question again.
    assert (
        _post(client, path, headers, _answer(agent, "a-bad", "receipt", "missing")).status_code
        == 409
    )
    assert _plan(client, path) == agent

    last = _post(client, path, headers, _answer(agent, "a-2", "transfer", "missing"))
    assert last.status_code == 200, last.text
    final = last.json()["agent"]
    guide = final["guidance"]
    assert final["progressRev"] == 4 and final["inputRev"] == 1
    assert guide["status"] == "unresolved"
    assert [q["answer"] for q in guide["questions"]] == ["missing", "missing"]
    assert guide["nextTip"] == "暂未找到相关材料。可稍后补充，或主动申请人工复核。"
    assert final["steps"][-1] == "answered_transfer"
    assert client.get(path).json()["agent"] == final
    # Both questions are finished: further answers with new requestIds are stale.
    assert (
        _post(client, path, headers, _answer(final, "a-3", "transfer", "available")).status_code
        == 409
    )
    assert len(_audits("回答下一步建议追问")) == 2


def test_answer_available_stops_follow_up(client):
    headers, _, path, review = _review(client)
    asking = _post(client, path, headers, _guidance(review["agent"], "g-1")).json()["agent"]
    replied = _post(client, path, headers, _answer(asking, "a-1", "receipt", "available"))
    assert replied.status_code == 200, replied.text
    agent = replied.json()["agent"]
    guide = agent["guidance"]
    assert agent["progressRev"] == 3
    assert guide["status"] == "available"
    assert [q["answer"] for q in guide["questions"]] == ["available", None]
    assert guide["nextTip"] == "请对照实际付款记录核实金额，核对前请勿确认候选。回答仅作记录，尚未提交证明。"
    assert agent["steps"][-1] == "answered_receipt"
    # The unanswered second question is closed once the first answer is "available".
    assert (
        _post(client, path, headers, _answer(agent, "a-2", "transfer", "missing")).status_code
        == 409
    )
    assert (
        _post(client, path, headers, _answer(agent, "a-3", "receipt", "missing")).status_code
        == 409
    )
    current = client.get(path).json()["agent"]
    assert current == agent
    replay = _post(client, path, headers, _answer(asking, "a-1", "receipt", "available"))
    assert replay.status_code == 200 and replay.json()["agent"] == current
    assert len(_audits("回答下一步建议追问")) == 1


def test_answer_focus_must_be_none(client):
    headers, _, path, review = _review(client)
    asking = _post(client, path, headers, _guidance(review["agent"], "g-1")).json()["agent"]
    before = _stored(path)
    bad = _answer(asking, "a-bad", "receipt", "missing", focus={"itemId": "floor"})
    assert _post(client, path, headers, bad).status_code == 409
    assert _stored(path) == before
    assert _plan(client, path) == asking
    # Omitting focus is equivalent to null for a contract review without an item plan.
    no_focus = _answer(asking, "a-1", "receipt", "missing")
    no_focus.pop("focus")
    ok = _post(client, path, headers, no_focus)
    assert ok.status_code == 200 and ok.json()["agent"]["progressRev"] == 3


def test_replay_and_request_conflict(client):
    headers, _, path, review = _review(client)
    command = _guidance(review["agent"], "g-1")
    first = _post(client, path, headers, command)
    assert first.status_code == 200
    current = first.json()
    # Same requestId + same payload, even with the old progressRev, returns the current record.
    replay = _post(client, path, headers, command)
    assert replay.status_code == 200 and replay.json() == current
    assert len(_audits("生成下一步建议")) == 1
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 5

    for changed in (
        {"goal": "先看签字合同版本"},
        {"syntheticConsent": True},
        {"expectedProgressRev": 2},
        {"runId": "other-run"},
    ):
        conflict = _post(client, path, headers, {**command, **changed})
        assert conflict.status_code == 409, changed
        assert "请求号" in conflict.json()["detail"]
    assert _plan(client, path) == current["agent"]
    assert len(_audits("生成下一步建议")) == 1

    asking = current["agent"]
    answer = _answer(asking, "a-1", "receipt", "missing")
    answered = _post(client, path, headers, answer)
    assert answered.status_code == 200
    after = answered.json()["agent"]
    # Replay of the old guidance request now returns the answered state, not the old snapshot.
    replay = _post(client, path, headers, command)
    assert replay.status_code == 200 and replay.json()["agent"] == after
    assert _post(client, path, headers, {**command, "action": "answer_question"}).status_code == 422

    # Answer replay with its old progressRev returns the current record; changed payload conflicts.
    assert _post(client, path, headers, answer).json()["agent"] == after
    conflict = _post(client, path, headers, {**answer, "answer": "available"})
    assert conflict.status_code == 409 and "请求号" in conflict.json()["detail"]
    reuse = _post(client, path, headers, _answer(asking, "g-1", "receipt", "missing"))
    assert reuse.status_code == 409
    assert len(_audits("回答下一步建议追问")) == 1
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 5


def test_stale_versions_are_rejected(client):
    headers, _, path, review = _review(client)
    plan = review["agent"]
    before = _stored(path)
    for changed in (
        {"expectedProgressRev": 9},
        {"inputRev": 9},
        {"runId": "old-run"},
    ):
        assert _post(client, path, headers, _guidance(plan, "g-bad", **changed)).status_code == 409
    assert _stored(path) == before
    assert _plan(client, path) == plan

    asking = _post(client, path, headers, _guidance(plan, "g-1")).json()["agent"]
    assert asking["progressRev"] == 2
    for changed in (
        {"expectedProgressRev": 1},
        {"inputRev": 2},
        {"runId": "old-run"},
    ):
        assert (
            _post(
                client, path, headers, {**_answer(asking, "a-bad", "receipt", "missing"), **changed}
            )
            .status_code
            == 409
        )
    # Jumping ahead, unknown keys and extra tool-like fields never advance the checkpoint.
    for changed in ({"questionId": "transfer"}, {"questionId": "unknown"}, {"answer": "yes"}):
        assert (
            _post(
                client, path, headers, {**_answer(asking, "a-bad", "receipt", "missing"), **changed}
            )
            .status_code
            in (409, 422)
        )
    assert _post(client, path, headers, {**_answer(asking, "a-bad", "receipt", "missing"), "tool": "export"}).status_code == 422
    assert _stored(path)["decision"]["progressRev"] == 2
    assert _plan(client, path) == asking

    answered = _post(client, path, headers, _answer(asking, "a-1", "receipt", "missing"))
    assert answered.status_code == 200
    after = answered.json()["agent"]
    assert after["progressRev"] == 3
    # A new guidance request against the old progressRev is stale; current progressRev asks first.
    assert _post(client, path, headers, _guidance(asking, "g-2")).status_code == 409
    assert _post(client, path, headers, _guidance(after, "g-2")).status_code == 409
    assert _plan(client, path) == after


def test_unsupported_targets_are_422_without_side_effects(client):
    headers, _, path, review = _review(client)
    before = _stored(path)
    initial = client.get(path).json()
    goals = [
        ("g-photo", "先看看入住时的照片"),
        ("g-deduct", "帮我核对维修发票和扣款清单"),
        ("g-poem", "随便写一首诗"),
        ("g-wear", "自然损耗由谁承担责任"),
    ]
    for request_id, goal in goals:
        response = _post(client, path, headers, _guidance(review["agent"], request_id, goal=goal))
        assert response.status_code == 422, (goal, response.text)
        detail = response.json()["detail"]
        assert "入住存证页" in detail and "押金" in detail and "自然损耗" in detail
        assert _stored(path) == before
        assert client.get(path).json() == initial
    assert _audits("生成下一步建议") == []
    # A blank goal is rejected as a malformed request before the planner runs.
    blank = _post(client, path, headers, _guidance(review["agent"], "g-blank", goal="   "))
    assert blank.status_code == 422 and "诉求" in blank.json()["detail"]
    assert _stored(path) == before
    # A failed request was not receipted: the same requestId can be used for a supported goal.
    retry = _post(client, path, headers, _guidance(review["agent"], "g-photo", goal="押金收据"))
    assert retry.status_code == 200
    assert retry.json()["agent"]["guidance"]["gap"] == "payment"
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 5

    # Version questions are not offered once the deposit amount is already unambiguous.
    demo_headers, _, demo_path, demo = _review(client, DEMO_TEXT, phone="13800138002")
    demo_before = _stored(demo_path)
    rejected = _post(
        client, demo_path, demo_headers, _guidance(demo["agent"], "g-version", goal="签字合同版本")
    )
    assert rejected.status_code == 422 and "入住存证页" in rejected.json()["detail"]
    assert _stored(demo_path) == demo_before

    # Wear questions are not offered when the clause risk is already clear either.
    clear_text = "第一条 押金为3500元。\n第二条 乙方无需赔偿自然损耗。"
    clear_headers, _, clear_path, clear = _review(client, clear_text, phone="13800138003")
    clear_before = _stored(clear_path)
    rejected = _post(
        client, clear_path, clear_headers, _guidance(clear["agent"], "g-wear", goal="自然损耗责任")
    )
    assert rejected.status_code == 422 and "入住存证页" in rejected.json()["detail"]
    assert _stored(clear_path) == clear_before


def test_asking_blocks_regeneration_and_history_is_kept(client):
    headers, _, path, review = _review(client)
    first = _post(client, path, headers, _guidance(review["agent"], "g-1"))
    asking = first.json()["agent"]
    assert asking["guidance"]["status"] == "asking"
    blocked_state = _stored(path)
    blocked = _post(client, path, headers, _guidance(asking, "g-2"))
    assert blocked.status_code == 409 and "先回答" in blocked.json()["detail"]
    assert _stored(path) == blocked_state
    assert _plan(client, path) == asking
    assert len(_audits("生成下一步建议")) == 1

    answered = _post(client, path, headers, _answer(asking, "a-1", "receipt", "missing")).json()[
        "agent"
    ]
    blocked_state = _stored(path)
    blocked = _post(client, path, headers, _guidance(answered, "g-2"))
    assert blocked.status_code == 409 and "先回答" in blocked.json()["detail"]
    assert _stored(path) == blocked_state
    finished = _post(client, path, headers, _answer(answered, "a-2", "transfer", "missing")).json()[
        "agent"
    ]
    assert finished["guidance"]["status"] == "unresolved" and finished["progressRev"] == 4

    regenerated = _post(client, path, headers, _guidance(finished, "g-2"))
    assert regenerated.status_code == 200, regenerated.text
    second = regenerated.json()["agent"]
    guide = second["guidance"]
    assert second["progressRev"] == 5
    assert guide["status"] == "asking" and guide["gap"] == "payment"
    assert [q["answer"] for q in guide["questions"]] == [None, None]
    # Guard markers are gone; ask/answered/tool history from the finished tree is preserved.
    assert second["steps"] == [
        "extract",
        "classify",
        "ask_deposit",
        "deposit_refs",
        "ask_receipt",
        "answered_receipt",
        "ask_transfer",
        "answered_transfer",
        "deposit_refs",
        "ask_receipt",
    ]
    state = _stored(path)
    assert state["decision"]["agent"]["remainingSteps"] == 4
    assert state["guidanceReceipts"]["g-1"] and state["guidanceReceipts"]["g-2"]
    assert "guidanceLease" not in state

    # The regenerated tree accepts answers normally and can be regenerated once more.
    third = _post(client, path, headers, _answer(second, "a-3", "receipt", "missing")).json()[
        "agent"
    ]
    assert third["guidance"]["status"] == "asking" and third["progressRev"] == 6
    fourth = _post(client, path, headers, _answer(third, "a-4", "transfer", "available")).json()[
        "agent"
    ]
    assert fourth["guidance"]["status"] == "available" and fourth["progressRev"] == 7
    again = _post(client, path, headers, _guidance(fourth, "g-3"))
    assert again.status_code == 200
    fifth = again.json()["agent"]
    assert fifth["progressRev"] == 8 and fifth["guidance"]["status"] == "asking"
    assert fifth["steps"].count("ask_receipt") == 3
    assert fifth["steps"].count("answered_receipt") == 2
    assert fifth["steps"].count("answered_transfer") == 2
    # The legacy assist budget keeps decreasing naturally (6 -> 5 -> 4 -> 3), never reset.
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 3
    # The fresh questions are answerable; the old "available" tree did not wedge the flow.
    sixth = _post(client, path, headers, _answer(fifth, "a-5", "receipt", "missing"))
    assert sixth.status_code == 200 and sixth.json()["agent"]["guidance"]["status"] == "asking"
    seventh = _post(
        client, path, headers, _answer(sixth.json()["agent"], "a-6", "transfer", "available")
    )
    assert seventh.status_code == 200
    assert seventh.json()["agent"]["guidance"]["status"] == "available"


def test_resolve_deposit_marks_outdated_and_regenerates(client):
    headers, _, path, review = _review(client)
    first = _post(client, path, headers, _guidance(review["agent"], "g-1"))
    asking = first.json()["agent"]
    available = _post(client, path, headers, _answer(asking, "a-1", "receipt", "available")).json()[
        "agent"
    ]
    assert available["guidance"]["status"] == "available"
    # Regenerate before resolving, to prove a regenerated tree still leaves enough budget.
    regenerated = _post(client, path, headers, _guidance(available, "g-2"))
    assert regenerated.status_code == 200
    second = regenerated.json()["agent"]
    assert second["progressRev"] == 4
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 4
    # Answer one question of the regenerated tree; resolve_deposit must mark it outdated.
    half = _post(client, path, headers, _answer(second, "a-2", "receipt", "missing")).json()[
        "agent"
    ]
    assert half["progressRev"] == 5 and half["guidance"]["status"] == "asking"

    selection = {
        "action": "resolve_deposit",
        "requestId": "pick-1",
        "runId": half["runId"],
        "expectedProgressRev": half["progressRev"],
        "inputRev": half["inputRev"],
        "todoId": "deposit-1",
        "optionId": "opt-2",
    }
    picked = client.post(path + "/agent/actions", headers=headers, json=selection)
    assert picked.status_code == 200, picked.text
    resolved = picked.json()["agent"]
    assert resolved["depositFen"] == 650000 and resolved["inputRev"] == 2
    assert resolved["progressRev"] == 6
    assert resolved["guidance"]["status"] == "outdated"
    assert [q["answer"] for q in resolved["guidance"]["questions"]] == ["missing", None]
    assert "deposit_resolved" in resolved["steps"]
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 3
    assert picked.json()["fields"]["deposit"]["value"] == 6500
    assert picked.json()["confirmed_at"] is None

    # Replaying the first answer still returns the current (outdated) record.
    replay = _post(client, path, headers, _answer(asking, "a-1", "receipt", "available"))
    assert replay.status_code == 200 and replay.json()["agent"] == resolved
    # Old questions cannot be answered after the deposit changed the input revision.
    stale = _post(client, path, headers, _answer(resolved, "a-old", "transfer", "missing"))
    assert stale.status_code == 409

    renewed = _post(client, path, headers, _guidance(resolved, "g-3"))
    assert renewed.status_code == 200, renewed.text
    fresh = renewed.json()["agent"]
    guide = fresh["guidance"]
    assert fresh["progressRev"] == 7 and fresh["inputRev"] == 2
    assert guide["status"] == "asking" and guide["sourceInputRev"] == 2
    assert guide["finding"] == PAYMENT_AFTER_PICK
    assert [q["answer"] for q in guide["questions"]] == [None, None]
    assert fresh["steps"].count("answered_receipt") == 2
    assert fresh["steps"].count("deposit_resolved") == 1
    assert fresh["steps"].count("ask_receipt") == 3
    state = _stored(path)
    # 6 -> 5 (g-1) -> 4 (g-2) -> 3 (resolve) -> 2 (g-3): natural decrement, no reset.
    assert state["decision"]["agent"]["remainingSteps"] == 2
    assert "guidanceLease" not in state

    replied = _post(client, path, headers, _answer(fresh, "a-3", "receipt", "missing"))
    assert replied.status_code == 200
    ended = _post(
        client, path, headers, _answer(replied.json()["agent"], "a-4", "transfer", "available")
    )
    assert ended.status_code == 200
    assert ended.json()["agent"]["guidance"]["status"] == "available"


def test_provider_unconfigured_falls_back_to_rules(client, monkeypatch):
    monkeypatch.setattr(
        provider, "complete", _raise(provider.MissingConfiguration("缺少服务配置"))
    )
    headers, _, path, review = _review(client)
    response = _post(
        client, path, headers, _guidance(review["agent"], "g-1", goal="先核对押金收据", consent=True)
    )
    assert response.status_code == 200, response.text
    agent = response.json()["agent"]
    guide = agent["guidance"]
    assert guide["source"] == "fallback"
    assert (guide["gap"], guide["tool"]) == ("payment", "deposit_refs")
    assert [q["id"] for q in guide["questions"]] == ["receipt", "transfer"]
    assert agent["progressRev"] == 2
    assert agent["steps"] == [
        "extract",
        "classify",
        "ask_deposit",
        "plan_guidance",
        "guidance_fallback",
        "deposit_refs",
        "ask_receipt",
    ]
    state = _stored(path)
    assert state["decision"]["agent"]["remainingSteps"] == 4
    assert state["guidanceReceipts"]["g-1"]["syntheticConsent"] is True
    assert "guidanceLease" not in state
    audits = _audits("生成下一步建议")
    assert audits == [
        {"source": "fallback", "provider_outcome": "unconfigured", "gap": "payment", "tool": "deposit_refs"}
    ]
    assert "先核对押金收据" not in json.dumps(audits, ensure_ascii=False)
    assert "缺少服务配置" not in response.text and "unconfigured" not in response.text


def test_rules_mode_never_calls_provider(client, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("rules mode must not call the provider")

    monkeypatch.setattr(provider, "complete", unexpected)
    headers, _, path, review = _review(client)
    response = _post(client, path, headers, _guidance(review["agent"], "g-1", consent=False))
    assert response.status_code == 200
    guide = response.json()["agent"]["guidance"]
    assert guide["source"] == "rules"
    assert _audits("生成下一步建议") == [
        {"source": "rules", "provider_outcome": "skipped", "gap": "payment", "tool": "deposit_refs"}
    ]


def test_provider_accepted_is_audited_without_leaking(client, monkeypatch):
    calls = []

    def complete(prompt, goal, *, max_tokens):
        calls.append((prompt, goal, max_tokens))
        return _reply(json.dumps(VERSION_PLAN, ensure_ascii=False))

    monkeypatch.setattr(provider, "complete", complete)
    monkeypatch.setenv("LG_API_KEY", "secret-key-marker")
    headers, _, path, review = _review(client)
    command = _guidance(review["agent"], "g-1", goal="先核对押金收据", consent=True)
    response = _post(client, path, headers, command)
    assert response.status_code == 200, response.text
    agent = response.json()["agent"]
    guide = agent["guidance"]
    assert guide["source"] == "provider"
    assert (guide["gap"], guide["tool"]) == ("version", "deposit_refs")
    assert [q["id"] for q in guide["questions"]] == ["signed", "rider"]
    assert agent["steps"] == [
        "extract",
        "classify",
        "ask_deposit",
        "plan_guidance",
        "deposit_refs",
        "ask_signed",
    ]
    assert agent["progressRev"] == 2
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 4
    assert len(calls) == 1 and calls[0][1] == "先核对押金收据" and calls[0][2] == 128
    audits = _audits("生成下一步建议")
    assert audits == [
        {"source": "provider", "provider_outcome": "accepted", "gap": "version", "tool": "deposit_refs"}
    ]
    serialized = json.dumps(audits, ensure_ascii=False)
    assert "先核对押金收据" not in serialized
    for secret in ("secret-key-marker", "prompt_tokens", "choices", "finish_reason", "agi.tongji"):
        assert secret not in serialized and secret not in response.text
    # Replaying the accepted request neither calls the provider again nor audits again.
    replay = _post(client, path, headers, command)
    assert replay.status_code == 200 and replay.json()["agent"] == agent
    assert len(calls) == 1 and len(_audits("生成下一步建议")) == 1


@pytest.mark.parametrize(
    ("outcome", "complete"),
    [
        (
            "invalid",
            lambda: (lambda *a, **k: _reply(json.dumps({**PAYMENT_PLAN, "tool": "clause_refs"}))),
        ),
        ("timeout", lambda: _raise(TimeoutError())),
        ("unavailable", lambda: _raise(provider.RequestFailed(503))),
        ("unconfigured", lambda: _raise(provider.MissingConfiguration("缺少服务配置"))),
    ],
)
def test_provider_failures_fall_back_to_rules(client, monkeypatch, outcome, complete):
    monkeypatch.setattr(provider, "complete", complete())
    headers, _, path, review = _review(client)
    response = _post(
        client, path, headers, _guidance(review["agent"], "g-1", goal="押金收据", consent=True)
    )
    assert response.status_code == 200, response.text
    agent = response.json()["agent"]
    guide = agent["guidance"]
    assert guide["source"] == "fallback"
    assert (guide["gap"], guide["tool"]) == ("payment", "deposit_refs")
    assert [q["id"] for q in guide["questions"]] == ["receipt", "transfer"]
    assert "plan_guidance" in agent["steps"] and "guidance_fallback" in agent["steps"]
    assert agent["progressRev"] == 2
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 4
    audits = _audits("生成下一步建议")
    assert audits == [
        {"source": "fallback", "provider_outcome": outcome, "gap": "payment", "tool": "deposit_refs"}
    ]
    assert "押金收据" not in json.dumps(audits, ensure_ascii=False)
    assert "clause_refs" not in response.text


def test_provider_gap_none_is_receipted_for_idempotent_replay(client, monkeypatch):
    calls = []

    def none(*args, **kwargs):
        calls.append("none")
        return _reply(json.dumps({"gap": "none"}))

    monkeypatch.setattr(provider, "complete", none)
    headers, _, path, review = _review(client)
    command = _guidance(review["agent"], "g-1", goal="先核对押金收据", consent=True)
    response = _post(client, path, headers, command)
    assert response.status_code == 200, response.text
    agent = response.json()["agent"]
    assert agent["guidance"] is None
    assert agent["progressRev"] == 2 and agent["inputRev"] == 1
    assert agent["steps"] == ["extract", "classify", "ask_deposit", "plan_guidance", "no_guidance"]
    state = _stored(path)
    assert state["decision"]["agent"]["remainingSteps"] == 5
    assert state["guidanceReceipts"] == {"g-1": command}
    assert "guidanceLease" not in state
    assert _audits("生成下一步建议") == [
        {"source": "provider", "provider_outcome": "accepted", "gap": None, "tool": None}
    ]

    # The provider was already consulted for g-1: replay is served from the receipt.
    replay = _post(client, path, headers, command)
    assert replay.status_code == 200 and replay.json()["agent"] == agent
    assert len(calls) == 1 and len(_audits("生成下一步建议")) == 1

    # A new request clears the guard markers and can ask the provider again.
    def accepted(*args, **kwargs):
        calls.append("accepted")
        return _reply(json.dumps(PAYMENT_PLAN, ensure_ascii=False))

    monkeypatch.setattr(provider, "complete", accepted)
    renewed = _post(client, path, headers, _guidance(agent, "g-2", consent=True))
    assert renewed.status_code == 200, renewed.text
    fresh = renewed.json()["agent"]
    assert fresh["progressRev"] == 3
    assert fresh["guidance"]["status"] == "asking"
    assert "no_guidance" not in fresh["steps"]
    assert fresh["steps"] == [
        "extract",
        "classify",
        "ask_deposit",
        "plan_guidance",
        "deposit_refs",
        "ask_receipt",
    ]
    assert len(calls) == 2
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 3
    assert len(_audits("生成下一步建议")) == 2


def test_provider_call_does_not_lock_resolve_and_stale_result_is_discarded(client, monkeypatch):
    entered, release = Event(), Event()

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return _reply(json.dumps(PAYMENT_PLAN, ensure_ascii=False))

    monkeypatch.setattr(provider, "complete", slow)
    headers, _, path, review = _review(client)
    plan = review["agent"]
    command = _guidance(plan, "g-1", goal="先核对押金收据", consent=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, path + "/agent/guidance", headers=headers, json=command)
        try:
            assert entered.wait(5)
            # While inference is blocked: no row lock, but the lease stops duplicate work.
            assert _post(client, path, headers, command).status_code == 409
            assert _post(client, path, headers, _guidance(plan, "g-other", consent=True)).status_code == 409
            assert _plan(client, path)["progressRev"] == 1
            selection = {
                "action": "resolve_deposit",
                "requestId": "pick-1",
                "runId": plan["runId"],
                "expectedProgressRev": plan["progressRev"],
                "inputRev": plan["inputRev"],
                "todoId": "deposit-1",
                "optionId": "opt-2",
            }
            picked = client.post(path + "/agent/actions", headers=headers, json=selection)
            assert picked.status_code == 200, picked.text
        finally:
            release.set()
        assert pending.result().status_code == 409

    resolved = picked.json()["agent"]
    assert resolved["depositFen"] == 650000 and resolved["guidance"] is None
    assert resolved["progressRev"] == 2 and resolved["inputRev"] == 2
    assert client.get(path).json()["agent"] == resolved
    state = _stored(path)
    assert "guidanceLease" not in state
    assert "g-1" not in state.get("guidanceReceipts", {})
    assert state["decision"]["agent"]["steps"] == [
        "extract",
        "classify",
        "ask_deposit",
        "deposit_resolved",
    ]
    assert state["decision"]["agent"]["remainingSteps"] == 5
    assert _audits("生成下一步建议") == []

    # The stale result released its lease; a new request on the resolved state works.
    renewed = _post(client, path, headers, _guidance(resolved, "g-2", goal="押金收据"))
    assert renewed.status_code == 200, renewed.text
    guide = renewed.json()["agent"]["guidance"]
    assert guide["status"] == "asking" and guide["sourceInputRev"] == 2
    assert guide["finding"] == PAYMENT_AFTER_PICK


def test_confirm_is_not_blocked_during_provider_call(client, monkeypatch):
    entered, release = Event(), Event()

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return _reply(json.dumps({"gap": "wear", "tool": "clause_refs", "ask": "wear_text", "ifMissing": "wear_addendum"}, ensure_ascii=False))

    monkeypatch.setattr(provider, "complete", slow)
    headers, _, path, review = _review(client, DEMO_TEXT)
    plan = review["agent"]
    command = _guidance(plan, "g-1", goal="自然损耗责任", consent=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, path + "/agent/guidance", headers=headers, json=command)
        try:
            assert entered.wait(5)
            confirmed = client.post(
                path + "/confirm", headers={**headers, "X-Review-Version": "1.1"}
            )
            assert confirmed.status_code == 200, confirmed.text
            assert confirmed.json()["confirmed_at"] is not None
        finally:
            release.set()
        assert pending.result().status_code == 409

    current = client.get(path).json()
    assert current["confirmed_at"] is not None
    assert current["agent"]["guidance"] is None
    assert current["agent"]["progressRev"] == 1
    state = _stored(path)
    assert "guidanceLease" not in state and "guidanceReceipts" not in state
    assert state["decision"]["agent"]["steps"] == ["extract", "classify", "explain_clause"]
    assert state["decision"]["agent"]["remainingSteps"] == 6
    assert _post(client, path, headers, _guidance(plan, "g-2", goal="自然损耗责任")).status_code == 409


def test_page_correction_is_not_blocked_during_provider_call(client, monkeypatch):
    entered, release = Event(), Event()

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return _reply(json.dumps(PAYMENT_PLAN, ensure_ascii=False))

    monkeypatch.setattr(provider, "complete", slow)
    headers, _, path, review = _review(client)
    plan = review["agent"]
    command = _guidance(plan, "g-1", goal="押金收据", consent=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, path + "/agent/guidance", headers=headers, json=command)
        try:
            assert entered.wait(5)
            corrected = client.post(
                path + "/pages/1/correct",
                headers={**headers, "X-Review-Version": "1.1"},
                json={"text": CONFLICT.replace("6500", "6800")},
            )
            assert corrected.status_code == 200, corrected.text
        finally:
            release.set()
        assert pending.result().status_code == 409

    current = client.get(path).json()
    assert current["revision"] == 2
    assert current["agent"]["runId"] != plan["runId"]
    assert current["agent"]["guidance"] is None and current["agent"]["progressRev"] == 1
    assert current == corrected.json()
    state = _stored(path)
    assert "guidanceLease" not in state and "guidanceReceipts" not in state
    assert state["decision"]["agent"]["steps"] == ["extract", "classify", "ask_deposit"]
    assert state["decision"]["agent"]["remainingSteps"] == 6
    assert _post(client, path, headers, command).status_code == 409

    renewed = _post(
        client, path, headers, _guidance(current["agent"], "g-2", goal="押金收据")
    )
    assert renewed.status_code == 200, renewed.text
    assert renewed.json()["agent"]["guidance"]["gap"] == "payment"


def test_confirmed_review_rejects_new_requests_but_replays(client):
    headers, _, path, review = _review(client, DEMO_TEXT)
    first = _post(
        client, path, headers, _guidance(review["agent"], "g-1", goal="自然损耗责任")
    )
    assert first.status_code == 200
    asking = first.json()["agent"]
    confirmed = client.post(path + "/confirm", headers={**headers, "X-Review-Version": "1.2"})
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["confirmed_at"] is not None
    assert confirmed.json()["agent"] == asking

    assert _post(client, path, headers, _guidance(asking, "g-2", goal="自然损耗责任")).status_code == 409
    assert (
        _post(client, path, headers, _answer(asking, "a-1", "wear_text", "missing")).status_code
        == 409
    )
    replay = _post(client, path, headers, _guidance(review["agent"], "g-1", goal="自然损耗责任"))
    assert replay.status_code == 200 and replay.json()["agent"] == asking
    assert client.get(path).json()["confirmed_at"] is not None


def test_needs_review_page_blocks_guidance(client, monkeypatch):
    pages = [
        {"page": 1, "text": "第一条 押金为6200元。", "confidence": 1.0, "needs_review": False},
        {"page": 2, "text": "第二条 补充协议约定押金6500元。", "confidence": 0.55, "needs_review": True},
    ]
    monkeypatch.setattr("backend.mvp_service.extract_pages", lambda *_: pages)
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, "模拟分页输入")
    assert review["agent"]["guidance"] is None
    before = _stored(path)
    command = _guidance(review["agent"], "g-1")
    response = _post(client, path, headers, command)
    assert response.status_code == 409
    assert _stored(path) == before
    assert _audits("生成下一步建议") == []
    answer = _answer(review["agent"], "a-1", "receipt", "missing")
    assert _post(client, path, headers, answer).status_code == 409


def test_uncompleted_review_is_rejected(client):
    headers = _register(client)
    case = _create_case(client, headers)
    path, review = submit(client, headers, case, CONFLICT, complete=False)
    assert review["agent"] is None
    command = _guidance(
        {"runId": "not-ready", "inputRev": 1, "progressRev": 1}, "g-1"
    )
    assert _post(client, path, headers, command).status_code == 409
    _drain_jobs()
    ready = client.get(path).raise_for_status().json()["agent"]
    assert ready["guidance"] is None
    assert _post(client, path, headers, _guidance(ready, "g-1")).status_code == 200


def test_request_shape_validation_and_access(client):
    headers, _, path, review = _review(client)
    plan = review["agent"]
    command = _guidance(plan, "g-1")
    invalid = [
        {},
        {key: value for key, value in command.items() if key != "goal"},
        {key: value for key, value in command.items() if key != "syntheticConsent"},
        {**command, "goal": ""},
        {**command, "goal": "甲" * 121},
        {**command, "syntheticConsent": 1},
        {**command, "syntheticConsent": "false"},
        {**command, "tool": "export"},
        {**command, "action": "check_item"},
        {**command, "requestId": "bad id"},
        {**command, "inputRev": 0},
        {**command, "expectedProgressRev": 0},
        {
            "action": "answer_question",
            "requestId": "a-1",
            "runId": plan["runId"],
            "inputRev": 1,
            "expectedProgressRev": 1,
            "questionId": "unknown",
            "answer": "available",
        },
        {
            "action": "answer_question",
            "requestId": "a-1",
            "runId": plan["runId"],
            "inputRev": 1,
            "expectedProgressRev": 1,
            "questionId": "receipt",
            "answer": "yes",
        },
        {
            "action": "answer_question",
            "requestId": "a-1",
            "runId": plan["runId"],
            "inputRev": 1,
            "expectedProgressRev": 1,
            "questionId": "receipt",
            "answer": "available",
            "goal": "extra",
        },
    ]
    for payload in invalid:
        response = client.post(path + "/agent/guidance", headers=headers, json=payload)
        assert response.status_code == 422, payload
    assert _plan(client, path) == plan

    # Missing CSRF token and a different tenant cannot touch another case's guidance.
    assert client.post(path + "/agent/guidance", json=command).status_code == 403
    with TestClient(app) as other:
        other_headers = _register(other, "13800138002")
        assert other.post(path + "/agent/guidance", headers=other_headers, json=command).status_code == 403
    assert _plan(client, path) == plan

    # 1..120 characters is accepted; exactly 120 characters still matches the rules.
    boundary = _guidance(plan, "g-120", goal="押金" + "啊" * 118)
    accepted = _post(client, path, headers, boundary)
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["agent"]["guidance"]["gap"] == "payment"


def test_insufficient_budget_returns_readable_422_without_500(client):
    headers, _, path, review = _review(client)
    review_id = uuid.UUID(path.rsplit("/", 1)[-1])
    with SessionLocal() as db:
        row = db.get(ContractReview, review_id)
        state = copy.deepcopy(row.agent_state)
        state["decision"]["agent"]["remainingSteps"] = 2
        row.agent_state = state
        db.commit()
    before = _stored(path)
    for request_id, consent in (("g-rules", False), ("g-provider", True)):
        response = _post(
            client, path, headers, _guidance(review["agent"], request_id, consent=consent)
        )
        assert response.status_code == 422, response.text
        assert "预算" in response.json()["detail"]
        assert _stored(path) == before
        assert _plan(client, path) == review["agent"]
    assert _audits("生成下一步建议") == []

    # Restoring the budget lets the same review generate guidance again.
    with SessionLocal() as db:
        row = db.get(ContractReview, review_id)
        state = copy.deepcopy(row.agent_state)
        state["decision"]["agent"]["remainingSteps"] = 6
        row.agent_state = state
        db.commit()
    response = _post(client, path, headers, _guidance(review["agent"], "g-rules"))
    assert response.status_code == 200, response.text
    assert response.json()["agent"]["guidance"]["gap"] == "payment"


def test_repeated_regeneration_exhausts_budget_gracefully_then_resolve(client):
    headers, _, path, review = _review(client)
    agent = _post(client, path, headers, _guidance(review["agent"], "g-1")).json()["agent"]
    remaining = [5]
    for index in range(2, 5):
        answered = _post(client, path, headers, _answer(agent, f"a-{index}", "receipt", "available"))
        assert answered.status_code == 200
        agent = answered.json()["agent"]
        assert agent["guidance"]["status"] == "available"
        regenerated = _post(client, path, headers, _guidance(agent, f"g-{index}"))
        assert regenerated.status_code == 200, regenerated.text
        agent = regenerated.json()["agent"]
        assert agent["guidance"]["status"] == "asking"
        remaining.append(remaining[-1] - 1)
        # No reset to 4 or 8: every regeneration spends one real step.
        assert _stored(path)["decision"]["agent"]["remainingSteps"] == remaining[-1]
    assert remaining == [5, 4, 3, 2]
    assert agent["progressRev"] == 8

    answered = _post(client, path, headers, _answer(agent, "a-5", "receipt", "available"))
    assert answered.status_code == 200
    agent = answered.json()["agent"]
    assert agent["guidance"]["status"] == "available" and agent["progressRev"] == 9
    before = _stored(path)
    # remainingSteps == 2 is below the legacy rules threshold of 3: the guard stops cleanly.
    exhausted = _post(client, path, headers, _guidance(agent, "g-5"))
    assert exhausted.status_code == 422
    assert "预算" in exhausted.json()["detail"]
    assert _stored(path) == before
    assert _plan(client, path) == agent
    assert len(_audits("生成下一步建议")) == 4

    # The natural decrement still leaves enough budget for the user's deposit choice.
    selection = {
        "action": "resolve_deposit",
        "requestId": "pick-1",
        "runId": agent["runId"],
        "expectedProgressRev": agent["progressRev"],
        "inputRev": agent["inputRev"],
        "todoId": "deposit-1",
        "optionId": "opt-2",
    }
    picked = client.post(path + "/agent/actions", headers=headers, json=selection)
    assert picked.status_code == 200, picked.text
    resolved = picked.json()["agent"]
    assert resolved["depositFen"] == 650000 and resolved["progressRev"] == 10
    assert resolved["guidance"]["status"] == "outdated"
    assert _stored(path)["decision"]["agent"]["remainingSteps"] == 1


def test_unexpected_provider_error_releases_lease(client, monkeypatch):
    headers, _, path, review = _review(client)
    plan = review["agent"]
    monkeypatch.setattr(provider, "complete", _raise(RuntimeError("boom")))
    with TestClient(app, raise_server_exceptions=False) as raw:
        raw.cookies.update(client.cookies)
        failed = raw.post(
            path + "/agent/guidance",
            headers=headers,
            json=_guidance(plan, "g-1", consent=True),
        )
        assert failed.status_code == 500
    state = _stored(path)
    assert "guidanceLease" not in state and "guidanceReceipts" not in state
    assert state["decision"]["agent"]["remainingSteps"] == 6
    assert _plan(client, path) == plan
    # The lease was released, so a retry with a working provider succeeds immediately.
    monkeypatch.setattr(
        provider, "complete", lambda *a, **k: _reply(json.dumps(PAYMENT_PLAN, ensure_ascii=False))
    )
    retry = _post(client, path, headers, _guidance(plan, "g-2", consent=True))
    assert retry.status_code == 200, retry.text
    assert retry.json()["agent"]["guidance"]["source"] == "provider"


def test_concurrent_answers_commit_once(client):
    headers, _, path, review = _review(client)
    asking = _post(client, path, headers, _guidance(review["agent"], "g-1")).json()["agent"]
    barrier = Barrier(2)

    def reply(number):
        with TestClient(app) as tab:
            tab.cookies.update(client.cookies)
            barrier.wait(timeout=10)
            payload = _answer(
                asking, f"a-{number}", "receipt", "available" if number == 1 else "missing"
            )
            return tab.post(path + "/agent/guidance", headers=headers, json=payload).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(reply, [1, 2])) == [200, 409]
    current = _plan(client, path)
    assert current["progressRev"] == 3
    assert current["guidance"]["status"] in ("asking", "available")
    assert current["guidance"]["questions"][0]["answer"] in ("available", "missing")
    assert len(_audits("回答下一步建议追问")) == 1
    # The winning answer can still be replayed with its own requestId.
    winner = "a-1" if current["guidance"]["questions"][0]["answer"] == "available" else "a-2"
    replay = _post(
        client,
        path,
        headers,
        _answer(asking, winner, "receipt", current["guidance"]["questions"][0]["answer"]),
    )
    assert replay.status_code == 200 and replay.json()["agent"] == current


def test_openapi_exposes_guidance_without_touching_actions():
    schema = app.openapi()
    endpoint = schema["paths"]["/api/v1/contract-reviews/{review_id}/agent/guidance"]["post"]
    body = endpoint["requestBody"]["content"]["application/json"]["schema"]
    refs = {item["$ref"] for item in body["oneOf"]}
    assert refs == {
        "#/components/schemas/RequestGuidance",
        "#/components/schemas/AnswerQuestion",
    }
    assert body["discriminator"]["propertyName"] == "action"
    components = schema["components"]["schemas"]
    assert set(components["RequestGuidance"]["properties"]) == {
        "requestId",
        "runId",
        "inputRev",
        "expectedProgressRev",
        "action",
        "goal",
        "syntheticConsent",
    }
    assert components["RequestGuidance"]["properties"]["goal"]["maxLength"] == 120
    assert "guidance" in components["ReviewPlan"]["properties"]
    assert "TenantAction" not in components
    action = schema["paths"]["/api/v1/contract-reviews/{review_id}/agent/actions"]["post"]
    assert (
        action["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        == "#/components/schemas/ResolveDeposit"
    )
