"""Data shared by the item planner and its service adapters. All IDs are case local."""

from typing import Annotated, Literal

from pydantic import Field

from .review import Model

Key = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$")]
Material = Literal["photo", "checklist", "invoice", "breakdown"]
InventoryName = Literal["lock", "tile", "fees", "windows", "empty", "demo"]
Support = Literal["full", "partial", "insufficient"]
MATERIAL_NAMES = {
    "photo": "入住照片",
    "checklist": "交接清单",
    "invoice": "维修凭证",
    "breakdown": "费用明细",
}


class Focus(Model):
    itemId: Key
    claimId: Key | None = None


class Evidence(Model):
    ref: Key
    kind: Material
    summary: str
    checked: bool = False


class Item(Model):
    focus: Focus
    name: str
    location: str
    samples: dict[Material, str] = Field(default_factory=dict)
    checkedSupport: Support | None = None
    required: list[Material] = Field(max_length=2)
    records: list[Evidence] = Field(default_factory=list)

    @property
    def label(self) -> str:
        return (
            self.name if self.name.startswith(self.location) else self.location + " · " + self.name
        )

    def outstanding(self):
        checked = {r.kind for r in self.records if r.checked}
        return [k for k in self.required if k not in checked]


class ItemPlan(Model):
    inventoryStatus: Literal["uncollected", "choose", "paused", "missing", "pending", "checked"]
    focus: Focus | None = None
    sourceInputRev: int
    refs: list[Key] = Field(default_factory=list)
    orderFor: Key | None = None
    order: list[Material] = Field(default_factory=list)
    source: Literal["rules", "provider", "fallback", "fixture"] = "rules"
    topic: Literal["condition", "deduction"] | None = None
    answers: dict[Key, dict[Material, Literal["available", "missing"]]] = Field(
        default_factory=dict
    )
