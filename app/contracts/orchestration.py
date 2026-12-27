"""Shared wire types. No dependency on the app, agent implementation or database."""

from typing import Annotated, Literal

from pydantic import Field, PositiveInt, StrictBool, model_validator

from .items import Focus, ItemPlan, Key
from .review import Fen, Model, Review

Reason = Literal[
    "dispute_over_limit", "litigation", "arbitration", "user_request", "low_confidence_high_risk"
]


class Citation(Model):
    start: int = Field(ge=0)
    end: PositiveInt
    text: str


class Candidate(Model):
    id: Key
    amountFen: Fen
    refs: list[Citation] = Field(min_length=1)


class Todo(Model):
    id: Key
    kind: Literal[
        "resolve_deposit",
        "supplement_deposit",
        "check_clause",
        "confirm_calculation",
        "recalculate",
        "check_tool",
    ]
    message: str
    blocks: list[Literal["calculate", "assemble", "export"]]
    options: list[Candidate]


Gap = Literal["payment", "version", "wear", "condition", "deduction"]
ReadTool = Literal[
    "compare_versions", "deposit_refs", "clause_refs", "evidence_gaps", "claim_support"
]
QuestionKey = Literal[
    "receipt",
    "transfer",
    "signed",
    "rider",
    "wear_text",
    "wear_addendum",
    "photo",
    "checklist",
    "invoice",
    "breakdown",
]
Answer = Literal["available", "missing"]


class Question(Model):
    id: QuestionKey
    text: str
    answer: Answer | None = None


class Guidance(Model):
    source: Literal["provider", "rules", "fallback", "fixture"]
    sourceInputRev: PositiveInt
    gap: Gap
    tool: ReadTool
    finding: str
    questions: list[Question] = Field(min_length=1, max_length=2)
    status: Literal["asking", "available", "unresolved", "outdated"] = "asking"
    nextTip: str = ""


class AgentState(Model):
    runId: Key
    status: Literal["ready", "waiting_user", "reconciling", "completed", "failed"]
    reasonCode: str
    todos: list[Todo]
    steps: list[str]
    remainingSteps: int = Field(ge=0, le=8)
    guidance: Guidance | None = None
    itemPlan: ItemPlan | None = None
    selectedOptionId: Key | None = None
    selectedRefs: list[Citation] | None = None


class Handoff(Model):
    id: Key
    status: Literal["pending", "queued", "accepted", "answered", "withdrawn"]
    reasons: list[Reason]
    sourceInputRev: PositiveInt
    createdAt: int = Field(ge=0)
    escalated: bool = False
    outdated: bool = False
    # This service creates only an internal request. No document access is granted.
    shared: Literal[False] = False


class Facts(Model):
    disputeAmountFen: Fen | None = None
    disputeRef: str | None = Field(default=None, min_length=1, max_length=300)
    proceeding: Literal["none", "litigation", "arbitration"] = "none"

    @model_validator(mode="after")
    def has_source(self):
        if self.disputeRef is not None and not self.disputeRef.strip():
            raise ValueError("empty dispute source")
        if (self.disputeAmountFen is None) != (self.disputeRef is None):
            raise ValueError("provide dispute amount and source together")
        return self


class ActionBase(Model):
    requestId: Key
    runId: Key
    inputRev: PositiveInt
    expectedProgressRev: PositiveInt


class RequestGuidance(ActionBase):
    """Ask for one bounded next-step proposal. Never consumed by engine.advance."""

    action: Literal["request_guidance"]
    goal: str = Field(min_length=1, max_length=120)
    syntheticConsent: StrictBool


class ResolveDeposit(ActionBase):
    action: Literal["resolve_deposit"]
    todoId: Key
    optionId: Key


class AnswerQuestion(ActionBase):
    action: Literal["answer_question"]
    focus: Focus | None = None
    questionId: QuestionKey
    answer: Answer


class SelectFocus(ActionBase):
    action: Literal["select_focus"]
    focus: Focus | None


class RequestHandoff(ActionBase):
    action: Literal["request_handoff"]


class WithdrawHandoff(ActionBase):
    action: Literal["withdraw_handoff"]
    handoffId: Key


TenantAction = Annotated[
    ResolveDeposit | RequestHandoff | WithdrawHandoff | AnswerQuestion | SelectFocus,
    Field(discriminator="action"),
]


class CaseContext(Model):
    review: Review
    inputRev: PositiveInt
    progressRev: PositiveInt
    agent: AgentState
    facts: Facts | None = None
    handoff: Handoff | None = None


class Event(Model):
    """Trusted application events, never deserialize this class from an HTTP body."""

    kind: Literal[
        "review_started",
        "facts_updated",
        "evidence_archived",
        "reconciliation_calculated",
        "calculation_confirmed",
        "tool_outcome_unknown",
        "tool_reconciled",
        "clock_tick",
        "advisor_accepted",
        "advisor_answered",
    ]
    now: int = Field(ge=0)
    handoffId: Key | None = None
    facts: Facts | None = None
    extractionQuality: Literal["low", "normal", "unknown"] = "unknown"
    severity: Literal["high", "normal", "unknown"] = "unknown"


class Decision(CaseContext):
    intent: Literal["none", "calculate", "check_outcome"] = "none"
    createHandoff: bool = False


class Rejected(ValueError):
    """Stable error code for the caller. Do not persist a rejected transition."""


def validate_action(ctx: CaseContext, action: TenantAction):
    if (action.runId, action.inputRev, action.expectedProgressRev) != (
        ctx.agent.runId,
        ctx.inputRev,
        ctx.progressRev,
    ):
        raise Rejected("stale")
    if isinstance(action, AnswerQuestion):
        plan = ctx.agent.itemPlan
        if action.focus != (plan.focus if plan else None):
            raise Rejected("invalid_focus")
        guide = ctx.agent.guidance
        if (
            not guide
            or guide.sourceInputRev != ctx.inputRev
            or guide.status != "asking"
            or ctx.agent.status in ("failed", "reconciling")
        ):
            raise Rejected("stale")
        current = next((q for q in guide.questions if q.answer is None), None)
        if current is None or current.id != action.questionId:
            raise Rejected("stale")
    if isinstance(action, WithdrawHandoff) and (
        not ctx.handoff
        or action.handoffId != ctx.handoff.id
        or ctx.handoff.status not in ("pending", "queued")
    ):
        raise Rejected("not_withdrawable")
    if isinstance(action, ResolveDeposit):
        if ctx.agent.status != "waiting_user" or ctx.review.depositFen is not None:
            raise Rejected("stale")
        for todo in ctx.agent.todos:
            if todo.id == action.todoId and todo.kind == "resolve_deposit":
                for candidate in todo.options:
                    if candidate.id == action.optionId:
                        return candidate
        raise Rejected("invalid_option")
    return None
