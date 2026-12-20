import pytest

from agent.guidance import Inventory, assist
from agent.items import begin
from agent.workflow import advance, start
from contracts.items import Evidence, Focus, Item
from contracts.orchestration import AnswerQuestion, Event, Rejected, SelectFocus


def make(goal="核对换锁费用明细，没有发票"):
    items = [
        Item(
            focus=Focus(itemId="door", claimId=str(n)),
            name=k,
            location="客厅",
            required=["invoice", "breakdown"],
        )
        for n, k in enumerate(("锁芯", "上门"))
    ]
    d = start(
        "押金为2800元。自然损耗乙方无需赔偿。", "case", "run", Event(kind="review_started", now=1)
    )
    begin(d, items)
    assist(d, goal, "rules", Inventory(("全案不相关缺口",), ("其他",)))
    assert d.agent.guidance is None
    return d, items


def base(d):
    return dict(
        runId="run", inputRev=d.inputRev, expectedProgressRev=d.progressRev, requestId="apply"
    )


def select(d, items, i):
    command = SelectFocus(
        action="select_focus", focus=items[i].focus if i is not None else None, **base(d)
    )
    return advance(d, command, inventory=items)


def test_same_item_different_claims_declines_memory_and_pause():
    d, items = make()
    c = select(d, items, 0)
    assert [q.id for q in c.agent.guidance.questions] == ["breakdown"]
    cmd = AnswerQuestion(
        action="answer_question",
        focus=items[0].focus,
        questionId="breakdown",
        answer="missing",
        **base(c),
    )
    c = advance(c, cmd, inventory=items)
    assert c.agent.guidance.status == "unresolved"
    c = select(c, items, 1)
    assert "锁芯" not in c.agent.guidance.finding
    assert [q.id for q in c.agent.guidance.questions] == ["invoice", "breakdown"]
    assert all(q.answer is None for q in c.agent.guidance.questions)
    c = select(c, items, None)
    assert c.agent.guidance is None and c.agent.itemPlan.inventoryStatus == "paused"
    c = select(c, items, 0)
    assert c.agent.guidance.status == "unresolved"
    assert (
        c.review == d.review
        and c.inputRev == 1
        and c.agent.remainingSteps == d.agent.remainingSteps
    )


def test_replan_replaces_question_and_references_are_local():
    d, items = make("先看明细和费用")
    d = select(d, items, 0)
    items[0].records.append(Evidence(ref="specific", kind="breakdown", summary="工单"))
    items[1].records.append(Evidence(ref="other", kind="invoice", summary="收据"))
    d.inputRev += 1
    d = advance(d, Event(kind="evidence_archived", now=3), inventory=items)
    assert d.agent.itemPlan.refs == ["specific"]
    assert d.agent.guidance.sourceInputRev == 2
    assert [q.id for q in d.agent.guidance.questions] == ["invoice"]
    assert d.agent.todos[0].kind == "recalculate"


def test_rejects_ambiguous_or_unknown_target():
    d, items = make()
    with pytest.raises(Rejected, match="invalid_focus"):
        select(d, items + items, 0)
    with pytest.raises(Rejected, match="invalid_focus"):
        advance(
            d,
            SelectFocus(action="select_focus", focus=Focus(itemId="door"), **base(d)),
            inventory=items,
        )
