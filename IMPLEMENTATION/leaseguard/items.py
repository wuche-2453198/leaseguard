"""Trusted case inventory and synthetic evidence. No model or HTTP calls here."""

import json
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import select

from contracts.items import MATERIAL_NAMES, Evidence, Focus, InventoryName, Item, Material

from .errors import DomainError
from .samples import fixture
from .schema import Case, Claim
from .store import item_evidence


def configure(case: Case, inventory: InventoryName | None, text: str):
    if inventory is None:
        known = {v["text"] for v in fixture("review.json").values()}
        known.add(fixture("agent-fixture.json")["text"])
        inventory = "demo" if text in known else "empty"
    if inventory == "demo":
        return
    case.claims = []
    case.inventory = []
    ids = {}
    rows = [] if inventory == "empty" else fixture("item-samples.json")[inventory]["items"]
    for row in rows:
        item_id = ids.setdefault(row["object"], uuid4().hex)
        focus = Focus(itemId=item_id)
        required = ["photo", "checklist"]
        if row["claim"]:
            amount, support = row["claim"]
            focus.claimId = uuid4().hex
            case.claims.append(
                Claim(
                    itemId=item_id,
                    claimId=focus.claimId,
                    name=row["name"],
                    amountFen=amount,
                    support=support,
                )
            )
            required = [] if support == "full" else ["invoice", "breakdown"]
        case.inventory.append(
            Item(
                focus=focus,
                name=row["name"],
                location=row["location"],
                required=required,
                samples=row["samples"],
                checkedSupport=row.get("checkedSupport"),
            )
        )
    sync(case)


def sync(case: Case):
    case.snapshot.gaps = [
        f"{item.location} · {item.name}（{'、'.join(MATERIAL_NAMES[k] for k in item.outstanding())}）"
        for item in case.inventory
        if item.outstanding()
    ]
    case.snapshot.evidenceRefs = [r.ref for item in case.inventory for r in item.records]


def target(case: Case, focus: Focus) -> Item:
    items = [i for i in case.inventory or [] if i.focus == focus]
    if len(items) != 1:
        raise DomainError("invalid_focus", "该物件或扣款不属于当前案件。")
    return items[0]


def body(case_id: str, item: Item, record: Evidence) -> bytes:
    immutable = dict(
        caseId=case_id, focus=item.focus.model_dump(), **record.model_dump(exclude={"checked"})
    )
    return json.dumps(immutable, ensure_ascii=False, sort_keys=True).encode()


def intact(conn, case: Case):
    rows = conn.execute(select(item_evidence).where(item_evidence.c.case_id == case.review.caseId))
    saved = {r.ref: r for r in rows}
    refs = []
    for item in case.inventory:
        for record in item.records:
            row = saved.get(record.ref)
            refs.append(record.ref)
            if (
                not row
                or row.body != body(case.review.caseId, item, record)
                or sha256(row.body).hexdigest() != row.digest
            ):
                return False
    return refs == case.snapshot.evidenceRefs and len(set(refs)) == len(refs) == len(saved)


def archive(conn, case: Case, item: Item, kind: Material):
    if kind not in item.required or any(r.kind == kind for r in item.records):
        raise DomainError("duplicate", "该项无需补录或已经归档。")
    record = Evidence(
        ref=uuid4().hex,
        kind=kind,
        summary=f"{item.location} · {item.name} · {MATERIAL_NAMES[kind]}（合成记录）· {item.samples[kind]}",
    )
    raw = body(case.review.caseId, item, record)
    conn.execute(
        item_evidence.insert().values(
            case_id=case.review.caseId,
            ref=record.ref,
            body=raw,
            digest=sha256(raw).hexdigest(),
        )
    )
    item.records.append(record)


def check(item: Item, ref: str, case: Case):
    record = next((r for r in item.records if r.ref == ref), None)
    if not record or record.checked:
        raise DomainError("invalid_record", "仅能核对所选项目下尚未核对的存证。")
    record.checked = True
    # This explicit simulation applies a pre-authored reviewer judgment, never a
    # client- or model-provided support value. Archiving alone cannot change money.
    if item.focus.claimId and not item.outstanding() and item.checkedSupport:
        claim = next(
            c
            for c in case.claims
            if c.claimId == item.focus.claimId and c.itemId == item.focus.itemId
        )
        claim.support = item.checkedSupport
