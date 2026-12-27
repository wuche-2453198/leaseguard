"""One disclosure and explicit consent for one version of a review."""

from typing import Literal

from pydantic import Field, StrictBool, field_validator

from .orchestration import ActionBase
from .review import Model

POLICY = "risk-redaction-v1"


class ReviewRisks(ActionBase):
    action: Literal["review_risks"]
    modelConsent: StrictBool
    previewDigest: str = Field(pattern=r"^[a-f0-9]{64}$")
    passageIds: list[int] = Field(min_length=1, max_length=180)

    @field_validator("modelConsent")
    @classmethod
    def require_consent(cls, value):
        if not value:
            raise ValueError("请核对脱敏预览并授权本次模型审查。")
        return value


class Passage(Model):
    id: int
    page: int
    text: str


class Hint(Model):
    id: int
    ref: int
    title: str


class DisputedRule(Model):
    ruleId: str
    title: str
    quote: str
    page: int
    reason: str


class RiskScan(Model):
    status: Literal["ready", "blocked", "running", "done", "fallback"]
    reason: str = ""
    retry: bool = False
    provider: Literal["none", "tongji", "deepseek"] = "none"
    baseUrl: str = ""
    model: str = ""
    previewDigest: str = ""
    passages: list[Passage] = Field(default_factory=list)
    hints: list[Hint] = Field(default_factory=list)
    disputes: list[DisputedRule] = Field(default_factory=list)
    auxiliary: list[dict] = Field(default_factory=list)
    excludedSentences: int = 0
    skipped: int = 0
    reviewed: int = 0
    accepted: int = 0
    rejected: int = 0
