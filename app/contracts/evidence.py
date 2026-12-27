"""Public actions, stored checkpoint and read projection. IDs are JSON strings."""

from typing import Annotated, Literal
from pydantic import Field, StringConstraints

from .items import Focus, Key
from .review import Model

Topic = Literal[
    "condition", "deduction", "payment", "authority", "access", "relocation"
]
Kind = Literal[
    "photo",
    "checklist",
    "invoice",
    "breakdown",
    "transfer",
    "signed",
    "upstream",
    "authorization",
    "ownership",
    "notice",
    "messages",
    "rider",
    "handover",
]
Answer = Literal["available", "missing"]
Id = Annotated[str, Field(pattern=r"^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$")]


class Write(Model):
    expectedRev: int = Field(ge=0)
    requestId: Key


class Create(Write):
    action: Literal["add"]
    label: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]
    topic: Topic
    claimId: Id | None = None


class Statement(Write):
    action: Literal["statement"]
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=800)
    ]


class Select(Write):
    action: Literal["focus"]
    itemId: Id | None


class Reply(Write):
    action: Literal["answer"]
    itemId: Id
    kind: Kind
    answer: Answer


class Bind(Write):
    action: Literal["bind"]
    itemId: Id
    kind: Kind
    evidenceId: Id


class Mark(Write):
    action: Literal["check", "detach"]
    itemId: Id
    evidenceId: Id


Command = Annotated[
    Create | Statement | Select | Reply | Bind | Mark, Field(discriminator="action")
]


class Link(Model):
    kind: Kind
    sha256: str
    checked: bool = False


class Target(Model):
    focus: Focus
    label: str
    topic: Topic
    automatic: bool = False
    answers: dict[Kind, Answer] = Field(default_factory=dict)
    links: dict[Id, Link] = Field(default_factory=dict)


class Context(Model):
    revision: int = 0
    focusId: Id | None = None
    targets: list[Target] = Field(default_factory=list)
    statements: list[str] = Field(default_factory=list)
    receipt: str | None = None
    receiptId: str | None = None
    managedEvidence: list[Id] = Field(default_factory=list)
    lastEvent: str | None = None


class Reference(Model):
    evidenceId: Id
    kind: Kind
    status: Literal["staging", "pending", "checked", "invalid"]
    simulated: bool


class ItemView(Model):
    focus: Focus
    label: str
    topic: Topic
    status: Literal["missing", "pending", "checked"]
    required: list[Kind]
    missing: list[Kind]
    pending: list[Kind]
    answers: dict[Kind, Answer]
    refs: list[Reference]


class Plan(Model):
    revision: int
    focusId: Id | None
    items: list[ItemView]
    statements: list[str]
    question: str | None
    nextKind: Kind | None
    lastEvent: str | None
    names: dict[Kind, str]
    topics: dict[Topic, str]
