"""Reproject one selected target after each user event, without I/O or model calls."""

from contracts.items import Focus, Item, ItemPlan, Material
from contracts.orchestration import (
    AnswerQuestion,
    Decision,
    Guidance,
    Question,
    Rejected,
)

from .guidance import POLICY, QUESTIONS, TOOLS, Inventory


def begin(d: Decision, items: list[Item]):
    d.agent.itemPlan = ItemPlan(
        inventoryStatus="choose" if items else "uncollected", sourceInputRev=d.inputRev
    )


def remember(d: Decision, command: AnswerQuestion):
    plan = d.agent.itemPlan
    if plan and plan.focus and command.questionId in ("invoice", "breakdown", "photo", "checklist"):
        key = plan.focus.claimId or plan.focus.itemId
        plan.answers.setdefault(key, {})[command.questionId] = command.answer


def progress(required, archived, checked):
    """The same rule for fixtures and server-validated archive references."""
    missing = [k for k in required if k not in archived]
    pending = [k for k in required if k in archived and k not in checked]
    return ("missing" if missing else "pending" if pending else "checked"), missing, pending


def replan(d: Decision, items: list[Item] | None, focus: Focus | None):
    """One bounded local lookup per accepted event. Do not restart the intake planner."""
    a = d.agent
    plan = a.itemPlan
    if not plan or not items or a.status in ("failed", "reconciling"):
        raise Rejected("invalid_focus")
    if focus is None:
        a.guidance = None
        plan.focus = None
        plan.inventoryStatus = "paused"
        plan.refs = []
        plan.sourceInputRev = d.inputRev
        return
    targets = [i for i in items if i.focus == focus]
    if len(targets) != 1:
        raise Rejected("invalid_focus")
    target = targets[0]
    plan.focus = focus
    plan.refs = [r.ref for r in target.records]
    plan.sourceInputRev = d.inputRev
    a.guidance = None
    plan.inventoryStatus, remaining, _ = progress(
        target.required, {r.kind for r in target.records}, {r.kind for r in target.records if r.checked}
    )
    if not remaining:
        return
    topic = "deduction" if focus.claimId else "condition"
    tool, first, second = POLICY[topic]
    # A user can explicitly switch to another subject. Never carry a negative
    # statement about one object into the question tree for another object.
    key = focus.claimId or focus.itemId
    if plan.orderFor is None:
        plan.orderFor = key
    personalized = plan.topic == topic and plan.orderFor == key
    preferred = plan.order if personalized else [first, second]
    keys: list[Material] = [k for k in dict.fromkeys(preferred) if k in remaining]
    if not keys:
        return
    label = target.label
    stock = (
        Inventory(unsupported=(label,)) if focus.claimId else Inventory(gaps=(label + "入住对照",))
    )
    finding = TOOLS[tool](d, stock)
    if not finding:
        return
    previous = plan.answers.get(key, {})
    questions = [Question(id=k, text=QUESTIONS[k], answer=previous.get(k)) for k in keys]
    guide = Guidance(
        source=plan.source if personalized else "rules",
        sourceInputRev=d.inputRev,
        gap=topic,
        tool=tool,
        finding=finding,
        questions=questions,
    )
    if any(q.answer == "available" for q in questions):
        guide.status = "available"
        guide.nextTip = "已记录能提供的材料。请在当前物件下归档，回答不会改变核算。"
    elif all(q.answer == "missing" for q in questions):
        guide.status = "unresolved"
        guide.nextTip = "暂未找到对应材料，可稍后归档或申请人工复核。"
    a.guidance = guide
