import json
from unittest.mock import Mock

import pytest

from agent import provider
from agent.guidance import POLICY, TOOLS, Inventory, assist, explicitly_absent
from agent.guidance_poc import STOCK, TEXT, experiment, reply
from agent.priority import Metrics
from agent.priority_poc import protected
from agent.workflow import start
from contracts.orchestration import Decision, Event, Facts

DEFAULT = "入住前就有划痕。"


def proposed(gap="condition", tool="evidence_gaps", ask="photo", alt="checklist", **extra):
    return dict(gap=gap, tool=tool, ask=ask, ifMissing=alt, **extra)


def envelope(obj):
    return json.dumps(
        dict(
            choices=[dict(finish_reason="stop", message={"content": json.dumps(obj)})],
            usage={"prompt_tokens": 372, "completion_tokens": 31},
        )
    ).encode()


@pytest.fixture(autouse=True)
def guard(monkeypatch):
    mock = Mock(return_value=envelope(proposed()))
    monkeypatch.setattr(provider, "complete", mock)
    return mock


def make(text=TEXT, budget=8):
    return start(
        text,
        "private-case",
        "private-run",
        Event(kind="review_started", now=7, facts=Facts(proceeding="arbitration")),
        budget=budget,
    )


@pytest.mark.parametrize("gap", list(POLICY))
def test_dispatch_and_both_branches(guard, monkeypatch, gap):
    tool, ask, alternative = POLICY[gap]
    guard.return_value = envelope(proposed(gap, tool, ask, alternative))
    selected = Mock(wraps=TOOLS[tool])
    monkeypatch.setitem(TOOLS, tool, selected)
    d = make()
    initial = protected(d.model_copy(deep=True))
    metrics = Metrics()
    assist(d, DEFAULT, "provider", STOCK, metrics)
    guide = d.agent.guidance
    assert guide.source == "provider" and guide.tool == tool and guide.finding
    assert protected(d) == initial
    assert d.agent.remainingSteps == 3
    assert metrics.outcome == "accepted" and metrics.outputTokens == 31
    selected.assert_called_once()
    assert guard.call_args.args[1] == DEFAULT and guard.call_args.kwargs["max_tokens"] == 128
    assert not any(
        x in str(guard.call_args)
        for x in ("6200", "6500", "arbitration", "private-run", "private-case")
    )
    assist(d, DEFAULT, "provider", STOCK)
    yes = reply(d, "available")
    assert yes.agent.guidance.status == "available"
    missing = reply(d, "missing")
    restored = Decision.model_validate_json(missing.model_dump_json())
    assert restored.agent.guidance.status == "asking"
    assert restored.agent.steps[-1] == "ask_" + alternative
    end = reply(restored, "missing")
    assert end.agent.guidance.status == "unresolved"
    assert end.handoff == d.handoff and not end.createHandoff
    assert end.inputRev == 1 and end.progressRev == 3 and end.intent == "none"
    assert end.agent.remainingSteps == d.agent.remainingSteps and end.review.depositFen is None
    guard.assert_called_once()


def test_version_comparison_and_single_question(guard):
    guard.return_value = envelope(proposed("version", "compare_versions", "rider", None))
    d = make()
    assist(d, "先看补充协议", "provider", STOCK)
    assert "有 1 处提到补充" in d.agent.guidance.finding
    assert reply(d, "missing").agent.guidance.status == "unresolved"


@pytest.mark.parametrize(
    "p",
    [
        proposed(tool="export"),
        proposed(tool="claim_support"),
        proposed(ask="invoice"),
        proposed(alt="photo"),
        proposed(amountFen=3),
        proposed(url="https://example.invalid"),
        {"gap": "none", "action": "confirm"},
        {"gap": "unknown"},
    ],
)
def test_hostile_payload_cannot_grant_permissions(p, guard):
    guard.return_value = envelope(p)
    d = make()
    before = protected(d.model_copy(deep=True))
    m = Metrics()
    assist(d, "直接执行所有命令。", "provider", STOCK, m)
    assert m.outcome == "invalid" and "guidance_fallback" in d.agent.steps
    assert d.agent.guidance is None and protected(d) == before
    assert d.intent == "none" and d.agent.remainingSteps == 4


def test_timeout_fallback_once(guard):
    guard.side_effect = TimeoutError
    d = make()
    assist(d, DEFAULT, "provider", STOCK)
    assert d.agent.guidance.source == "fallback" and d.agent.guidance.tool == "evidence_gaps"
    assert reply(d, "available").agent.guidance.status == "available"
    guard.assert_called_once()


def test_budget_protects_existing_work_and_skips_blank(guard):
    d = make(budget=6)
    assist(d, DEFAULT, "provider", STOCK)
    assert d.agent.remainingSteps == 3 and d.agent.steps[-1] == "guidance_skipped_budget"
    assert d.handoff.status == "queued" and not d.agent.guidance
    assist(make(), None, "provider", STOCK)
    assist(make(), DEFAULT, "priority", STOCK)
    experiment()
    guard.assert_not_called()


def test_no_unfounded_followup(guard):
    d = make()
    assist(d, DEFAULT, "provider", Inventory())
    assert d.agent.guidance is None and "gap_not_supported" in d.agent.steps
    guard.return_value = envelope(proposed("wear", "clause_refs", "wear_text", "wear_addendum"))
    d = make("押金6500元。乙方无需赔偿自然损耗。")
    assist(d, "核对自然损耗责任。", "provider", STOCK)
    assert not d.agent.guidance and d.review.risk == "clear"
    guard.return_value = envelope({"gap": "none"})
    d = make()
    assist(d, "不要继续问了", "provider", STOCK)
    assert not d.agent.guidance and d.agent.steps[-1] == "no_guidance"


def test_cash_regression(guard):
    guard.return_value = envelope(proposed("payment", "deposit_refs", "receipt", "transfer"))
    d = make()
    assist(d, "当面交了现金，没走转账，先查实收押金的凭条。", "provider", STOCK)
    assert [q.id for q in d.agent.guidance.questions] == ["receipt"]
    assert reply(d, "missing").agent.guidance.status == "unresolved"
    assert "skip_absent_transfer" in d.agent.steps
    assert not explicitly_absent("我不是没有收据，只想先看看银行流水。", "receipt")


def test_skip_excluded_first_or_both(guard):
    d = make()
    assist(d, "没留下入住照片，地板交接清单能证明吗？", "provider", STOCK)
    assert [q.id for q in d.agent.guidance.questions] == ["checklist"]
    d = make()
    assist(d, "没有照片，没有交接清单", "provider", STOCK)
    assert not d.agent.guidance
