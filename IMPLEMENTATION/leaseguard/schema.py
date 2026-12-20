"""Public contracts. Use integer fen, not floats. Publish changes via scripts/contracts.py."""

from typing import Annotated, Literal

from pydantic import Field, PositiveInt, field_validator

from contracts.orchestration import AgentState, Facts, Handoff, Key
from contracts.review import Fen, Model
from contracts.review import Review as Review

Mode = Literal["a", "b", "c", "all"]
Action = Literal["recalculate", "confirm", "assemble"]
Operation = Literal["assemble", "export", "download"]


class Claim(Model):
    name: str
    amountFen: Fen
    support: Literal["full", "partial", "insufficient"]


class Snapshot(Model):
    caseId: str
    contractVersion: PositiveInt
    inputRev: PositiveInt
    evidenceVersion: PositiveInt
    reconVersion: PositiveInt | None
    confirmedVersion: PositiveInt | None
    rangeFen: Annotated[list[Fen], Field(min_length=2, max_length=2)] | None
    clauseRef: str | None
    evidenceRefs: list[str]
    gaps: list[str]
    nextAction: Action
    progressRev: PositiveInt = 1
    facts: Facts | None = None
    agent: AgentState | None = None
    handoff: Handoff | None = None


class Case(Model):
    review: Review
    snapshot: Snapshot
    claims: list[Claim]
    source: Literal["text", "fixture"]


class Version(Model):
    inputRev: PositiveInt


class Reference(Version):
    reconVersion: PositiveInt


class Packet(Reference):
    packetId: str
    caseId: str
    channel: str
    body: str


class Problem(Model):
    code: str
    message: str


class AdvisorAccept(Model):
    """顾问接单命令（本机原型：没有登录与角色校验）。"""

    requestId: Key
    handoffId: Key


class AdvisorAnswer(AdvisorAccept):
    """顾问回填命令；答案会写入手头的 handoff，供租客逐项确认后采纳。"""

    answer: str = Field(min_length=1, max_length=2000)

    @field_validator("answer")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("empty answer")
        return value


class Info(Model):
    mode: Mode
    examples: dict[str, str]
    seeds: list[str]
