"""Public HTTP views, intentionally separate from private orchestration checkpoints."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from .orchestration import Guidance
from .review import Fen, Risk
from .risks import RiskScan
from .semantic import SemanticView


class PageQuote(BaseModel):
    page: int
    text: str


class Option(BaseModel):
    id: str
    amountFen: Fen
    refs: list[PageQuote]


class ReviewTask(BaseModel):
    id: str
    kind: Literal["resolve_deposit", "supplement_deposit", "check_clause", "check_tool"]
    message: str
    options: list[Option]


class ReviewPlan(BaseModel):
    status: Literal["ready", "waiting_user", "failed"]
    reason: str
    runId: str
    inputRev: int
    progressRev: int
    depositFen: Fen | None
    depositRef: str | None
    selectedOptionId: str | None
    selectedRefs: list[PageQuote]
    clauseRisk: Risk
    todos: list[ReviewTask]
    steps: list[str]
    guidance: Guidance | None = None
    semantic: SemanticView
    riskScan: RiskScan


class Unavailable(BaseModel):
    status: Literal["unavailable"]
    reason: Literal["too_long", "empty", "inconsistent", "too_many_amounts"]


class ReviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    case_id: str
    file_id: str
    rule_version_id: str | None
    status: str
    revision: int
    pages: list[dict]
    fields: dict
    findings: list[dict]
    missing_terms: list[dict]
    agent: ReviewPlan | Unavailable | None
    revision_letter: str
    error: str | None = None
    confirmed_at: str | None
    created_at: str
    updated_at: str
