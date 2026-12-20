import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent.planner import ModelPlanner
from agent.tools import extract_candidates
from agent.workflow import Tools, advance, start
from contracts.orchestration import (
    AdoptHandoff,
    AgentState,
    Decision,
    Event,
    Facts,
    Rejected,
    RequestHandoff,
    ResolveDeposit,
    WithdrawHandoff,
)

fixture = json.loads(
    (Path(__file__).resolve().parents[2] / "contracts/agent-fixture.json").read_text(
        encoding="utf-8"
    )
)
conflict = fixture["text"]
hit = "押金6500元。自然损耗由乙方承担赔偿责任。"
two_tasks = "押金6200元。押金6500元。自然损耗责任另议。"


def begin(text=hit, *, facts=None, quality="unknown", severity="unknown", **kw):
    return start(
        text,
        "example",
        "example",
        Event(
            kind="review_started", now=10, facts=facts, extractionQuality=quality, severity=severity
        ),
        **kw,
    )


def base(d):
    return dict(
        runId=d.agent.runId, requestId="r", inputRev=d.inputRev, expectedProgressRev=d.progressRev
    )


def resolve(d, option="opt-2"):
    return ResolveDeposit(**base(d), action="resolve_deposit", todoId="deposit-1", optionId=option)


def test_fixture_pause_and_restart():
    d = begin(conflict)
    assert d.review.model_dump() == fixture["review"]
    assert d.agent == AgentState.model_validate(fixture["agent"])
    assert d.intent == "none" and d.handoff is None
    assert d.agent.todos[0].blocks == ["calculate", "assemble", "export"]
    restored = Decision.model_validate_json(d.model_dump_json())
    with pytest.raises(Rejected, match="invalid_option"):
        advance(restored, resolve(d, "opt-0"))
    next_step = advance(restored, resolve(d))
    assert next_step.review.depositFen == 650000
    assert d.review.depositFen is None and restored == d
    assert next_step.intent == "calculate" and next_step.inputRev == 2
    assert next_step.agent.remainingSteps == 5
    with pytest.raises(Rejected, match="stale"):
        advance(next_step, resolve(d))
    with pytest.raises(Rejected, match="not_calculated"):
        advance(next_step, Event(kind="calculation_confirmed", now=15))


def test_repeat_and_unicode_offsets():
    text = "🏠 房屋。  押金为6,200.50元。\n 押金6200.5元。押金0元。"
    options = extract_candidates(text)
    assert [o.amountFen for o in options] == [620050, 0]
    assert len(options[0].refs) == 2
    for o in options:
        for ref in o.refs:
            assert text[ref.start : ref.end] == ref.text
    assert begin(text[:-5]).review.depositFen == 620050


def test_no_guess_and_no_auto_referral():
    d = begin("押金另议。自然损耗另议。")
    assert d.agent.reasonCode == "missing_deposit" and not d.handoff
    assert [t.kind for t in d.agent.todos] == ["supplement_deposit", "check_clause"]
    assert not d.agent.todos[-1].blocks
    d = begin("押金0元。自然损耗另议。")
    assert d.agent.status == "ready" and d.agent.reasonCode == "unclear_clause"


@pytest.mark.parametrize("fen,expected", [(None, False), (500000, False), (500001, True)])
def test_independent_dispute(fen, expected):
    facts = Facts(disputeAmountFen=fen, disputeRef="合成争议来源") if fen is not None else None
    d = begin(facts=facts)
    assert d.review.depositFen == 650000 and bool(d.handoff) == expected
    assert d.createHandoff == expected


@pytest.mark.parametrize(
    "data",
    [
        {"disputeAmountFen": 900000},
        {"disputeAmountFen": 500001, "disputeRef": "  "},
        {"disputeRef": "x"},
        {"disputeAmountFen": True, "disputeRef": "x"},
    ],
)
def test_invalid_facts(data):
    with pytest.raises(ValidationError):
        Facts(**data)


@pytest.mark.parametrize(
    "quality,severity,expected",
    [("low", "high", True), ("unknown", "high", False), ("low", "unknown", False)],
)
def test_combined_risk(quality, severity, expected):
    assert bool(begin(quality=quality, severity=severity).handoff) == expected
    assert not begin(conflict, quality=quality, severity=severity).handoff


@pytest.mark.parametrize("reason", ["litigation", "arbitration"])
def test_queue_lifecycle(reason):
    facts = Facts(proceeding=reason)
    d = begin(conflict, facts=facts)
    assert not d.handoff.shared and d.handoff.reasons == [reason]
    assert d.agent.status == "waiting_user"
    h = d.handoff.id
    d = advance(d, RequestHandoff(action="request_handoff", **base(d)), now=11)
    assert (
        not d.createHandoff and d.handoff.id == h and d.handoff.reasons == [reason, "user_request"]
    )
    before = advance(d, Event(kind="clock_tick", now=10 + 48 * 3600 - 1))
    assert not before.handoff.escalated
    late = advance(before, Event(kind="clock_tick", now=10 + 48 * 3600))
    assert late.handoff.escalated and late.handoff.status == "queued"
    cancel = advance(d, WithdrawHandoff(action="withdraw_handoff", handoffId=h, **base(d)))
    replay = advance(cancel, Event(kind="facts_updated", facts=facts, now=15))
    assert replay.handoff.status == "withdrawn" and not replay.createHandoff
    accepted = advance(d, Event(kind="advisor_accepted", now=12, handoffId=h))
    with pytest.raises(Rejected, match="not_withdrawable"):
        advance(accepted, WithdrawHandoff(action="withdraw_handoff", handoffId=h, **base(accepted)))
    answered = advance(
        accepted, Event(kind="advisor_answered", now=13, handoffId=h, answer="建议先核对押金原句")
    )
    assert (
        answered.handoff.status == "answered"
        and answered.handoff.answer == "建议先核对押金原句"
        and answered.handoff.answeredAt == 13
        and not answered.handoff.shared
    )
    # 租客采纳 / 不采纳（A1 逐项确认）：只能决定一次
    adopted = advance(
        answered,
        AdoptHandoff(action="adopt_handoff", handoffId=h, decision="adopted", **base(answered)),
        now=14,
    )
    assert adopted.handoff.adoption == "adopted" and adopted.handoff.adoptedAt == 14
    with pytest.raises(Rejected, match="not_adoptable"):
        advance(
            adopted,
            AdoptHandoff(action="adopt_handoff", handoffId=h, decision="declined", **base(adopted)),
            now=15,
        )
    assert advance(answered, resolve(answered)).handoff.outdated
    # 输入变化后旧意见失效：采纳与回填都不再接受
    changed_after = advance(answered, resolve(answered))
    assert changed_after.handoff.outdated and changed_after.handoff.adoption is None
    with pytest.raises(Rejected, match="not_adoptable"):
        advance(
            changed_after,
            AdoptHandoff(
                action="adopt_handoff", handoffId=h, decision="adopted", **base(changed_after)
            ),
            now=16,
        )
    for changed, target in [(advance(accepted, resolve(accepted)), h), (accepted, "unknown")]:
        with pytest.raises(Rejected, match="stale"):
            advance(changed, Event(kind="advisor_answered", now=15, handoffId=target))


def test_model_sees_only_choices():
    def choose(choices):
        assert all(set(c) == {"choiceId", "reasonCode", "refIds"} for c in choices)
        assert "6500" not in str(choices)
        return json.dumps(choices[1])

    d = begin(two_tasks, planner=ModelPlanner(choose))
    assert d.agent.todos[0].kind == "check_clause" and d.agent.status == "waiting_user"
    assert d.review.depositFen is None and not d.handoff
    assert (
        begin(conflict, planner=ModelPlanner(lambda _: pytest.fail("single choice"))).agent.status
        == "waiting_user"
    )


@pytest.mark.parametrize(
    "raw",
    [
        '{"choiceId":"export"}',
        '{"choiceId":"explain_clause","reasonCode":"unclear_clause","refIds":["fake"]}',
        "!" * 4097,
        "{}",
    ],
)
def test_restrict_planner(raw):
    d = begin(two_tasks, planner=ModelPlanner(lambda _: raw))
    assert d.agent.steps[-2:] == ["planner_fallback", "ask_deposit"]
    assert d.intent == "none" and d.agent.todos[0].kind == "resolve_deposit"


def timeout(_):
    raise TimeoutError


def test_retries_and_reserve():
    d = begin(tools=Tools(classify=timeout))
    assert d.agent.steps.count("classify") == 2 and d.agent.reasonCode == "tool_timeout"
    assert d.review.risk == "review" and d.agent.status == "failed"
    assert "planner_fallback" in begin(two_tasks, planner=ModelPlanner(timeout)).agent.steps
    for budget, state in [(0, "pending"), (1, "queued")]:
        d = begin(budget=budget, facts=Facts(proceeding="litigation"))
        assert d.agent.reasonCode == "budget_exhausted" and d.agent.remainingSteps == 0
        assert d.handoff.status == state and "extract" not in d.agent.steps


def test_verify_tool_output():
    for amount, clause in [(600000, None), (650000, "自然损耗")]:
        d = begin(tools=Tools(extract=lambda _: (amount, "押金6500元。", clause)))
        assert d.agent.reasonCode == "invalid_citation" and d.agent.status == "failed"
    assert (
        begin(tools=Tools(classify=lambda _: "unsupported")).agent.reasonCode
        == "invalid_rule_result"
    )
    assert begin("押金9999999999999999999999元。").agent.status == "failed"


def test_unknown_result_requires_reconciliation():
    d = advance(begin(conflict), Event(kind="tool_outcome_unknown", now=11))
    assert d.intent == "check_outcome"
    with pytest.raises(Rejected):
        advance(d, resolve(d))
    recovered = advance(d, Event(kind="tool_reconciled", now=12))
    assert recovered.intent == "none" and recovered.agent.status == "waiting_user"
    assert advance(recovered, resolve(recovered)).intent == "calculate"


def test_public_commands():
    from pydantic import TypeAdapter

    from contracts.orchestration import TenantAction

    commands = TypeAdapter(list[TenantAction]).validate_json(
        (Path(__file__).resolve().parents[2] / "contracts/agent-actions.json").read_bytes()
    )
    d = begin(conflict)
    for command in commands:
        d = advance(d, command, now=11)
    assert d.handoff.status == "withdrawn" and not d.handoff.shared
    assert d.review.depositFen == 650000 and d.intent == "calculate"
