"""Agent boundary. Only all mode imports the real engine. Backend mode replays fixtures."""

import os
from time import time
from uuid import uuid4

from contracts.items import MATERIAL_NAMES, InventoryName, ItemPlan
from contracts.orchestration import (
    AgentState,
    AnswerQuestion,
    CaseContext,
    Decision,
    Event,
    Facts,
    Guidance,
    Handoff,
    Question,
    Rejected,
    RequestHandoff,
    ResolveDeposit,
    SelectFocus,
    Todo,
    WithdrawHandoff,
    validate_action,
)
from contracts.review import Review

from ..errors import DomainError
from ..items import configure, target
from ..samples import fixture, new_case
from ..schema import Case
from .service import fixture_review


def create(
    text: str,
    case_id: str,
    facts: Facts | None,
    stub: bool,
    *,
    goal: str | None = None,
    inventory: InventoryName | None = None,
) -> Case:
    run_id = uuid4().hex
    if stub:
        sample = fixture("agent-fixture.json")
        if text == sample["text"]:
            r = Review.model_validate({**sample["review"], "caseId": case_id})
            a = AgentState.model_validate({**sample["agent"], "runId": run_id})
        else:
            r = fixture_review(text, case_id)
            a = AgentState(
                runId=run_id,
                status="ready",
                reasonCode="fixture",
                todos=[],
                remainingSteps=6,
                steps=[],
            )
        if goal and text == sample["text"]:
            a.guidance = Guidance.model_validate(fixture("guidance.json"))
        case = new_case(r, sample=True)
        configure(case, inventory, text)
        if case.inventory is not None:
            a.guidance = None
            a.itemPlan = ItemPlan(
                inventoryStatus="choose" if case.inventory else "uncollected",
                sourceInputRev=1,
                source="fixture",
            )
        case.snapshot.agent = a
        case.snapshot.facts = facts
        return case

    from agent.guidance import Inventory, assist
    from agent.priority import initial_order
    from agent.workflow import start

    mode = os.getenv("LG_PLANNER", "rules")
    decision = start(
        text,
        case_id,
        run_id,
        Event(kind="review_started", now=int(time()), facts=facts),
        planner=initial_order(goal, mode),
    )
    case = new_case(decision.review)
    configure(case, inventory, text)
    if case.inventory is not None:
        from agent.items import begin

        begin(decision, case.inventory)
    stock = Inventory.from_claims(case.snapshot.gaps, ((c.name, c.support) for c in case.claims))
    assist(decision, goal, mode, stock)
    apply(case, decision)
    return case


def apply(case: Case, d: Decision):
    s = case.snapshot
    if d.review.caseId != s.caseId:
        raise DomainError("invalid_case", "案件号不匹配。")
    case.review = d.review
    s.inputRev = d.inputRev
    s.progressRev = d.progressRev
    s.facts = d.facts
    s.agent = d.agent
    s.handoff = d.handoff


def _stub(ctx: CaseContext, event, now: int) -> Decision:
    """A minimal local double, no real classification, policy or external tool."""
    d = Decision(**ctx.model_dump())
    d.progressRev += 1
    a = d.agent
    if isinstance(event, Event):
        if event.kind == "reconciliation_calculated":
            a.status = "waiting_user"
            a.reasonCode = "confirm_calculation"
            a.todos = [
                Todo(
                    id=f"confirm-{d.inputRev}",
                    kind="confirm_calculation",
                    message="核对模拟结果",
                    blocks=["assemble", "export"],
                    options=[],
                )
            ]
        elif event.kind == "calculation_confirmed":
            a.todos = []
            a.status = "completed"
            a.reasonCode = event.kind
        elif event.kind == "evidence_archived":
            if a.guidance:
                a.guidance.status = "outdated"
            if d.handoff:
                d.handoff.outdated = True
            a.todos = [
                Todo(
                    id=f"calc-{d.inputRev}",
                    kind="recalculate",
                    message="依据已更新，请按新存证重算。",
                    blocks=["assemble", "export"],
                    options=[],
                )
            ]
            a.status = "ready"
            a.reasonCode = "evidence_changed"
        return d
    option = validate_action(ctx, event)
    if isinstance(event, SelectFocus):
        if not a.itemPlan or a.itemPlan.inventoryStatus == "uncollected":
            raise Rejected("invalid_focus")
        a.itemPlan.focus = event.focus
        a.itemPlan.inventoryStatus = "paused" if not event.focus else "choose"
        a.itemPlan.refs = []
        a.guidance = None
    elif isinstance(event, AnswerQuestion):
        guide = a.guidance
        current = next(q for q in guide.questions if q.answer is None)
        current.answer = event.answer
        if event.answer == "available" or guide.questions[-1].answer:
            guide.status = "available" if event.answer == "available" else "unresolved"
            guide.nextTip = "模拟回答已保存，未更改核算依据。"
    elif isinstance(event, ResolveDeposit):
        if a.guidance:
            a.guidance.status = "outdated"
        d.review.depositFen, d.review.depositRef = option.amountFen, option.refs[0].text
        d.review.coverage = "complete"
        a.selectedOptionId = option.id
        a.selectedRefs = option.refs
        if d.handoff:
            d.handoff.outdated = True
        a.todos = []
        d.inputRev += 1
        d.intent = "calculate"
    elif isinstance(event, RequestHandoff) and (not d.handoff or d.handoff.status == "withdrawn"):
        d.handoff = Handoff(
            id=f"h-{d.progressRev}",
            status="queued",
            reasons=["user_request"],
            createdAt=now,
            sourceInputRev=d.inputRev,
        )
    elif isinstance(event, WithdrawHandoff):
        d.handoff.status = "withdrawn"
    return d


def transition(case: Case, event):
    s = case.snapshot
    if not s.agent:
        raise DomainError("no_agent", "请使用新建的审查案件。")
    ctx = CaseContext(
        review=case.review,
        inputRev=s.inputRev,
        progressRev=s.progressRev,
        agent=s.agent,
        facts=s.facts,
        handoff=s.handoff,
    )
    try:
        if case.source == "fixture":
            d = _stub(ctx, event, int(time()))
            plan = d.agent.itemPlan
            if (
                plan
                and plan.focus
                and (
                    isinstance(event, (SelectFocus, ResolveDeposit))
                    or isinstance(event, Event)
                    and event.kind == "evidence_archived"
                )
            ):
                item = target(case, plan.focus)
                plan.refs = [r.ref for r in item.records]
                plan.sourceInputRev = d.inputRev
                pending = [k for k in item.required if not any(r.kind == k for r in item.records)]
                plan.inventoryStatus = (
                    "missing" if pending else "pending" if item.outstanding() else "checked"
                )
                fee = bool(plan.focus.claimId)
                d.agent.guidance = (
                    Guidance(
                        source="fixture",
                        sourceInputRev=d.inputRev,
                        gap="deduction" if fee else "condition",
                        tool="claim_support" if fee else "evidence_gaps",
                        finding=f"模拟核对 {item.location} · {item.name}",
                        questions=[
                            Question(id=k, text=f"能提供{MATERIAL_NAMES[k]}吗？") for k in pending
                        ],
                    )
                    if pending
                    else None
                )
        else:
            from agent.workflow import advance

            d = advance(ctx, event, now=int(time()), inventory=case.inventory)
    except Rejected as exc:
        raise DomainError(str(exc), "操作与当前进度不符，请重新读取案件。") from exc
    apply(case, d)
    return d.intent


def observe(case: Case, kind: str):
    if case.snapshot.agent:
        transition(case, Event(kind=kind, now=int(time())))
