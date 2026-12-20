"""Pure decisions over one persisted checkpoint. I/O and transaction ownership stay outside."""

import re

from contracts.items import Item
from contracts.orchestration import (
    AgentState,
    AnswerQuestion,
    CaseContext,
    Decision,
    Event,
    Rejected,
    RequestHandoff,
    ResolveDeposit,
    SelectFocus,
    TenantAction,
    Todo,
    WithdrawHandoff,
    validate_action,
)
from contracts.review import Review

from .guidance import answer
from .items import remember, replan
from .planner import Choice, Planner, RulePlanner, select
from .policy import refer, update_handoff
from .tools import extract_candidates

BLOCKS = ["calculate", "assemble", "export"]


def stop(d: Decision, reason: str):
    a = d.agent
    a.status = "failed"
    a.reasonCode = reason
    a.steps.append(reason)
    a.todos = [
        Todo(
            id="check-tool",
            kind="check_tool",
            message="审查未完成，请核对输入或重新发起审查。",
            blocks=BLOCKS,
            options=[],
        )
    ]


def start(
    text: str,
    case_id: str,
    run_id: str,
    event: Event,
    tools,
    planner: Planner | None = None,
    budget: int = 8,
) -> Decision:
    if not text.strip() or len(text) > 12000 or event.kind != "review_started":
        raise ValueError("invalid input")
    if planner is None:
        planner = RulePlanner()
    a = AgentState(
        runId=run_id,
        status="ready",
        reasonCode="reviewed",
        steps=[],
        todos=[],
        remainingSteps=budget,
    )
    r = Review(
        caseId=case_id,
        contractVersion=1,
        depositFen=None,
        depositRef=None,
        clauseRef=None,
        risk="review",
        coverage="partial",
        ruleVersion="demo-2",
    )
    d = Decision(review=r, inputRev=1, progressRev=1, agent=a, facts=event.facts)

    def invoke(name, fn, *args):
        for attempt in range(2):
            if a.remainingSteps <= 1:
                raise Rejected("budget_exhausted")
            a.remainingSteps -= 1
            a.steps.append(name)
            try:
                return fn(*args)
            except TimeoutError:
                if attempt:
                    raise Rejected("tool_timeout") from None
                a.steps.append("retry")

    try:
        amount, source, clause = invoke("extract", tools.extract, text)
        candidates = extract_candidates(text)
        if len(candidates) == 1:
            only = candidates[0]
            if (
                type(amount) is not int
                or amount != only.amountFen
                or source not in [ref.text for ref in only.refs]
            ):
                raise Rejected("invalid_citation")
            r.depositFen, r.depositRef = amount, source
        elif amount is not None or source is not None:
            raise Rejected("invalid_citation")
        if clause is not None:
            originals = [
                s.strip() for s in re.findall(r"[^。！？\n]+[。！？]?", text) if "自然损耗" in s
            ]
            if originals != [clause]:
                raise Rejected("invalid_citation")
            risk = invoke("classify", tools.classify, clause)
            if risk not in ("review", "hit", "clear"):
                raise Rejected("invalid_rule_result")
            r.clauseRef, r.risk = clause, risk
        r.coverage = "complete" if r.depositFen is not None and clause else "partial"
    except (TypeError, ValueError, ConnectionError) as exc:
        stop(d, str(exc) if isinstance(exc, Rejected) else "invalid_tool_output")
        update_handoff(d, event)
        return d

    choices = []
    if r.depositFen is None:
        a.status = "waiting_user"
        a.reasonCode = "deposit_conflict" if candidates else "missing_deposit"
        a.todos.append(
            Todo(
                id="deposit-1",
                kind="resolve_deposit" if candidates else "supplement_deposit",
                message="发现多笔不同的押金。请根据已签署的合同和付款记录核对，暂时无法确定时可以保留待办。"
                if candidates
                else "未定位押金，请核对原文或上传完整合同。",
                blocks=BLOCKS,
                options=candidates,
            )
        )
        choices.append(
            Choice(
                choiceId="ask_deposit",
                reasonCode="blocks_calculation",
                refIds=[c.id for c in candidates],
            )
        )
    if r.risk == "review":
        if not choices:
            a.reasonCode = "unclear_clause"
        a.todos.append(
            Todo(
                id="clause-1",
                kind="check_clause",
                message="自然损耗责任无法确定，请核对原文。需要时可主动申请复核。",
                blocks=[],
                options=[],
            )
        )
        choices.append(
            Choice(choiceId="explain_clause", reasonCode="unclear_clause", refIds=["clause-1"])
        )
    update_handoff(d, event)
    if choices:
        if len(choices) > 1 and getattr(planner, "uses_model", False):
            # Preserve one step each for resuming calculation and internal referral.
            if a.remainingSteps <= 2:
                a.steps.append("planner_skipped_budget")
                planner = RulePlanner()
            else:
                a.remainingSteps -= 1
                a.steps.append("provider_model")
        elif len(choices) > 1 and getattr(planner, "goal", None):
            a.steps.append("keyword_priority")
        primary = select(tuple(choices), planner, a.steps)
        a.steps.append(primary.choiceId)
        if primary.choiceId == "explain_clause":
            a.todos.reverse()
    return d


def advance(
    context: CaseContext,
    event: Event | TenantAction,
    *,
    now: int = 0,
    inventory: list[Item] | None = None,
) -> Decision:
    """Consume one trusted event or validated user action. Caller deduplicates before applying."""
    d = Decision(**context.model_dump(include=set(CaseContext.model_fields)))
    a = d.agent
    d.progressRev += 1
    if not isinstance(event, Event):
        option = validate_action(context, event)
        if isinstance(event, SelectFocus):
            replan(d, inventory, event.focus)
        elif isinstance(event, AnswerQuestion):
            answer(d, event)
            remember(d, event)
        elif isinstance(event, RequestHandoff):
            refer(d, ["user_request"], now)
        elif isinstance(event, WithdrawHandoff):
            d.handoff.status = "withdrawn"
        elif isinstance(event, ResolveDeposit):
            if a.remainingSteps <= 1:
                raise Rejected("budget_exhausted")
            d.review.depositFen = option.amountFen
            d.review.depositRef = option.refs[0].text
            d.review.coverage = "complete" if d.review.clauseRef else "partial"
            d.inputRev += 1
            if a.guidance:
                a.guidance.status = "outdated"
            a.selectedOptionId = option.id
            a.selectedRefs = option.refs
            a.todos = [t for t in a.todos if t.id != event.todoId]
            a.status = "ready"
            a.reasonCode = "deposit_resolved"
            a.remainingSteps -= 1
            a.steps.append("deposit_resolved")
            if a.itemPlan:
                a.itemPlan.sourceInputRev = d.inputRev
            if a.itemPlan and a.itemPlan.focus:
                replan(d, inventory, a.itemPlan.focus)
            if inventory != []:
                a.steps.append("deposit_calc")
                d.intent = "calculate"
            if d.handoff:
                d.handoff.outdated = True
        return d

    kind = event.kind
    if kind == "review_started":
        raise Rejected("already_started")
    if kind == "facts_updated":
        if event.facts is None:
            raise Rejected("missing_facts")
        d.facts = event.facts
    if kind == "evidence_archived":
        if a.guidance:
            a.guidance.status = "outdated"
        if a.itemPlan and a.itemPlan.focus:
            replan(d, inventory, a.itemPlan.focus)
        # The backend has already advanced inputRev and invalidated confirmations.
        a.todos = [t for t in a.todos if t.kind not in ("confirm_calculation", "recalculate")]
        if d.review.depositFen is not None and a.status not in ("failed", "reconciling"):
            a.todos.append(
                Todo(
                    id=f"calc-{d.inputRev}",
                    kind="recalculate",
                    message="依据已更新，请按新存证重算。",
                    blocks=["assemble", "export"],
                    options=[],
                )
            )
            a.reasonCode = "evidence_changed"
            a.status = "ready"
    elif kind in ("reconciliation_calculated", "calculation_confirmed"):
        if kind == "calculation_confirmed" and not any(
            t.kind == "confirm_calculation" for t in a.todos
        ):
            raise Rejected("not_calculated")
        if d.review.depositFen is None or a.status in ("reconciling", "failed"):
            raise Rejected("blocked")
        a.todos = [t for t in a.todos if t.kind not in ("confirm_calculation", "recalculate")]
        if kind == "reconciliation_calculated":
            a.status = "waiting_user"
            a.reasonCode = "confirm_calculation"
            a.todos.append(
                Todo(
                    id=f"confirm-{d.inputRev}",
                    kind="confirm_calculation",
                    message="请核对本版扣款和参考区间。",
                    blocks=["assemble", "export"],
                    options=[],
                )
            )
        else:
            a.status = "completed"
            a.reasonCode = "calculation_confirmed"
    elif kind == "tool_outcome_unknown":
        if a.status in ("failed", "completed", "reconciling"):
            raise Rejected("blocked")
        a.status = "reconciling"
        a.reasonCode = "outcome_unknown"
        d.intent = "check_outcome"
    elif kind == "tool_reconciled":
        if a.status != "reconciling":
            raise Rejected("not_reconciling")
        a.status = "waiting_user" if any(t.blocks for t in a.todos) else "ready"
        a.reasonCode = "reconciled"
    update_handoff(d, event)
    return d
