"""Shared wire types. No dependency on the app, agent implementation or database."""

from typing import Annotated, Literal

from pydantic import Field, PositiveInt, model_validator

from .review import Fen, Model, Review

Key = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$")]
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


class AgentState(Model):
    runId: Key
    status: Literal["ready", "waiting_user", "reconciling", "completed", "failed"]
    reasonCode: str
    todos: list[Todo]
    steps: list[str]
    remainingSteps: int = Field(ge=0, le=8)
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
    # 顾问回填意见 + 租客采纳（A1 逐项确认）。输入依据变化后旧意见与旧采纳失效。
    answer: str | None = Field(default=None, min_length=1, max_length=2000)
    answeredAt: int | None = Field(default=None, ge=0)
    adoption: Literal["adopted", "declined"] | None = None
    adoptedAt: int | None = Field(default=None, ge=0)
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


class ResolveDeposit(ActionBase):
    action: Literal["resolve_deposit"]
    todoId: Key
    optionId: Key


class RequestHandoff(ActionBase):
    action: Literal["request_handoff"]


class WithdrawHandoff(ActionBase):
    action: Literal["withdraw_handoff"]
    handoffId: Key


class AdoptHandoff(ActionBase):
    """租客采纳/不采纳顾问回填意见（A1 确认后生效，内容变更后失效）。"""

    action: Literal["adopt_handoff"]
    handoffId: Key
    decision: Literal["adopted", "declined"]


TenantAction = Annotated[
    ResolveDeposit | RequestHandoff | WithdrawHandoff | AdoptHandoff,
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
    # 仅 advisor_answered 使用；其余事件不带。
    answer: str | None = Field(default=None, min_length=1, max_length=2000)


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
    if isinstance(action, WithdrawHandoff):
        if (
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
    if isinstance(action, AdoptHandoff):
        if not ctx.handoff or action.handoffId != ctx.handoff.id:
            raise Rejected("not_adoptable")
        if (
            ctx.handoff.status != "answered"
            or ctx.handoff.outdated
            or ctx.handoff.adoption is not None
        ):
            raise Rejected("not_adoptable")
    return None
