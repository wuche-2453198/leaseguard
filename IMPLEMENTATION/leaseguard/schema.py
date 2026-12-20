"""Public contracts. Use integer fen, not floats. Publish changes via scripts/contracts.py."""

from typing import Annotated, Literal

from pydantic import Field, PositiveInt

from contracts.items import Item, Key, Support
from contracts.orchestration import AgentState, Facts, Handoff
from contracts.review import Fen, Model
from contracts.review import Review as Review

Mode = Literal["a", "b", "c", "all"]
Action = Literal["recalculate", "confirm", "assemble"]
Operation = Literal["assemble", "export", "download"]


class Claim(Model):
    name: str
    amountFen: Fen
    support: Support
    itemId: Key | None = None
    claimId: Key | None = None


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
    inventory: list[Item] | None = None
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


class InventoryExample(Model):
    text: str
    label: str
    goal: str


class Info(Model):
    inventories: dict[str, InventoryExample] = Field(default_factory=dict)
    mode: Mode
    examples: dict[str, str]
    seeds: list[str]
