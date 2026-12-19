"""Public contracts. Use integer fen, not floats. Publish changes via scripts/contracts.py."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

Mode = Literal["a", "b", "c", "all"]
Risk = Literal["hit", "clear", "review"]
Action = Literal["recalculate", "confirm", "assemble"]
Operation = Literal["assemble", "export", "download"]
Fen = Annotated[int, Field(ge=0, le=999_999_999_999)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Review(Model):
    caseId: str
    contractVersion: PositiveInt
    depositFen: Fen | None
    depositRef: str | None
    clauseRef: str | None
    ruleVersion: str
    risk: Risk
    coverage: Literal["complete", "partial"]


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


class Info(Model):
    mode: Mode
    examples: dict[str, str]
    seeds: list[str]
