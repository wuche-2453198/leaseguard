"""Closed vocabulary for remote advice and the tenant's optional two-turn dialogue."""

from typing import Literal

from pydantic import Field, StrictBool, field_validator

from .orchestration import ActionBase
from .review import Model

Topic = Literal["wear", "repair", "deposit"]
Label = Literal["deduct", "exempt", "tenant", "owner", "amount", "unclear"]
Question = Literal["version", "payment", "condition", "repair", "signed", "record", "photo", "bill"]
Answer = Literal["yes", "no", "unsure"]


class Snippet(Model):
    id: int
    page: int
    topic: Topic
    text: str


class Reading(Model):
    ref: int
    label: Label
    text: str
    ruleMismatch: str | None = None


class Conflict(Model):
    first: int
    second: int
    topic: Topic


class FollowUp(Model):
    id: Question
    text: str


class Turn(Model):
    question: FollowUp
    answer: Answer


class SemanticView(Model):
    status: Literal["ready", "blocked", "asking", "done", "fallback"]
    reason: str = ""
    snippets: list[Snippet]
    readings: list[Reading] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)
    question: FollowUp | None = None
    history: list[Turn] = Field(default_factory=list)
    source: Literal["none", "tongji", "deepseek", "local"] = "none"
    calls: int = 0


class StartSemantic(ActionBase):
    action: Literal["review_semantics"]
    syntheticConsent: StrictBool

    @field_validator("syntheticConsent")
    @classmethod
    def consent_required(cls, value):
        if not value:
            raise ValueError("请确认仅使用合成材料并同意复核。")
        return value


class AnswerSemantic(ActionBase):
    action: Literal["answer_semantic"]
    questionId: Question
    answer: Answer
