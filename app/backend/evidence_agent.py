"""Server-owned checkpoint. Derive coverage from the case archive on every read."""

import hashlib
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from agent.evidence_plan import REQUIRED, add, intake, project
from contracts.evidence import (
    Bind,
    Context,
    Create,
    Link,
    Mark,
    Reference,
    Reply,
    Select,
    Statement,
)

from . import storage
from .models import Case, DepositClaim, EvidenceItem, StoredFile

LEGACY_CHECKLIST = frozenset(
    {"entry", "living", "bedroom", "kitchen", "bathroom", "balcony"}
)


def lock(db, case_id):
    return db.get(Case, case_id, with_for_update=True, populate_existing=True)


def read(case):
    return Context.model_validate(case.item_context or {})


def source(db, case_id, eid):
    return db.execute(
        select(EvidenceItem, StoredFile)
        .join(StoredFile, StoredFile.id == EvidenceItem.file_id)
        .where(
            EvidenceItem.id == UUID(eid),
            EvidenceItem.case_id == case_id,
            StoredFile.case_id == case_id,
            StoredFile.kind == "evidence",
            StoredFile.status == "stored",
        )
    ).first()


def references(db, case, ctx):
    if not any(target.links for target in ctx.targets):
        return {target.focus.itemId: [] for target in ctx.targets}
    states = admissions(db, case)
    refs = {}
    for target in ctx.targets:
        records = refs[target.focus.itemId] = []
        for eid, link in target.links.items():
            state = states.get(UUID(eid))
            status = "invalid"
            simulated = bool(state and state.reason == "simulation")
            if simulated:
                status = "pending" if state.item.status == "archived" else "staging"
            elif state and state.reason in {"staging", "pending", "checked"}:
                status = state.reason
            records.append(
                Reference(
                    evidenceId=eid, kind=link.kind, status=status, simulated=simulated
                )
            )
    return refs


@dataclass(frozen=True)
class Admission:
    item: EvidenceItem
    file: StoredFile
    reason: str
    claim_id: str | None

    @property
    def eligible(self):
        return self.reason in {"legacy", "checked"}

    def allows(self, claim_id):
        return self.eligible and (
            self.claim_id is None or self.claim_id == str(claim_id)
        )

    def public(self):
        return {
            "eligible": self.eligible,
            "reason": self.reason,
            "claim_id": self.claim_id,
        }


def admissions(db, case):
    """Single case-local policy for lists, claim writes, calculations and packets."""
    ctx = read(case)
    links = {
        eid: (link, t.focus.claimId)
        for t in ctx.targets
        for eid, link in t.links.items()
    }
    rows = db.execute(
        select(EvidenceItem, StoredFile)
        .join(StoredFile, StoredFile.id == EvidenceItem.file_id)
        .where(
            EvidenceItem.case_id == case.id,
            StoredFile.case_id == case.id,
            StoredFile.kind == "evidence",
        )
        .order_by(EvidenceItem.archived_at, EvidenceItem.created_at, EvidenceItem.id)
    ).all()
    # A second row for the same file must not turn simulated or item-level data
    # into an automatically admitted checklist photo.
    simulated = {f.sha256 for e, f in rows if e.checklist_key == "simulation"}
    managed = {
        f.sha256
        for e, f in rows
        if e.checklist_key not in LEGACY_CHECKLIST
        or str(e.id) in ctx.managedEvidence
        or str(e.id) in links
    }
    states = {}
    verified = {}
    previous = "GENESIS"
    chain_ok = True
    for item, file in rows:
        eid = str(item.id)
        link, claim_id = links.get(eid, (None, None))
        if item.status == "archived":
            expected = hashlib.sha256(
                f"{previous}:{eid}:{file.sha256}".encode()
            ).hexdigest()
            chain_ok = (
                chain_ok and expected == item.chain_hash and bool(item.archived_at)
            )
            previous = expected
        if file.id not in verified:
            verified[file.id] = file.status == "stored" and storage.verify_file(
                file.storage_key, file.sha256
            )
        if (
            not verified[file.id]
            or (link and link.sha256 != file.sha256)
            or (item.status == "archived" and not chain_ok)
        ):
            reason = "invalid"
        elif file.sha256 in simulated:
            reason = "simulation"
        elif item.status != "archived":
            reason = "staging"
        elif not link and file.sha256 in managed:
            reason = "unlinked"
        elif link and not link.checked:
            reason = "pending"
        else:
            reason = "checked" if link else "legacy"
        states[item.id] = Admission(item, file, reason, claim_id)
    return states


def snapshot(states):
    return [
        {
            "id": str(a.item.id),
            "sha256": a.file.sha256,
            "name": a.file.original_name,
            "claim_id": a.claim_id,
            "reason": a.reason,
        }
        for a in states.values()
        if a.eligible
    ]


def require_allowed(states, eid, claim_id=None):
    if not eid:
        return
    decision = states.get(eid)
    if not decision or not decision.allows(claim_id):
        raise HTTPException(422, "请选用本案完整、符合准入条件且未限定给其他主张的存证")


def view(db, case):
    ctx = read(case)
    return project(ctx, references(db, case, ctx))


def touch(case, ctx, event):
    ctx.revision += 1
    ctx.lastEvent = event
    ctx.managedEvidence = sorted(
        set(ctx.managedEvidence).union(
            eid for target in ctx.targets for eid in target.links
        )
    )
    case.item_context = ctx.model_dump(mode="json")


def on_archive(case, item):
    if not case.item_context:
        return
    ctx = read(case)
    if any(str(item.id) in t.links for t in ctx.targets):
        # An asynchronous archive must not steal focus from another item.
        touch(case, ctx, "archive")


def on_delete(case, evidence_ids):
    """Remove deleted references atomically, retaining answers and the selected item."""
    if not case.item_context:
        return
    ctx = read(case)
    removed = {str(eid) for eid in evidence_ids}
    ctx.managedEvidence = [eid for eid in ctx.managedEvidence if eid not in removed]
    changed = False
    for target in ctx.targets:
        for eid in removed.intersection(target.links):
            del target.links[eid]
            changed = True
    if changed:
        touch(case, ctx, "delete_evidence")


def drop_claim(case, claim_id):
    ctx = read(case)
    for target in ctx.targets:
        if target.focus.claimId == str(claim_id):
            ctx.managedEvidence.extend(target.links)
            ctx.targets.remove(target)
            if ctx.focusId == target.focus.itemId:
                ctx.focusId = None
            touch(case, ctx, "claim_removed")
            break


def apply(db, case, cmd):
    ctx = read(case)
    digest = hashlib.sha256(cmd.model_dump_json().encode()).hexdigest()
    if ctx.receiptId is not None and cmd.requestId == ctx.receiptId:
        if digest != ctx.receipt:
            raise HTTPException(409, "此请求号已用于其他操作")
        return view(db, case), False
    if ctx.receiptId is None and digest == ctx.receipt:
        return view(db, case), False
    if cmd.expectedRev != ctx.revision:
        raise HTTPException(409, "补证计划已更新，请刷新后重试")
    if isinstance(cmd, Create):
        if cmd.claimId:
            claim = db.get(DepositClaim, UUID(cmd.claimId))
            if cmd.topic != "deduction" or not claim or claim.case_id != case.id:
                raise HTTPException(422, "只能关联本案的扣款主张")
            if any(t.focus.claimId == cmd.claimId for t in ctx.targets):
                raise HTTPException(409, "该主张已有补证计划")
        add(ctx, cmd.topic, cmd.label, cmd.claimId)
    elif isinstance(cmd, Statement):
        intake(ctx, cmd.text)
    else:
        target = next((t for t in ctx.targets if t.focus.itemId == cmd.itemId), None)
        if isinstance(cmd, Select) and cmd.itemId is None:
            ctx.focusId = None
        elif not target:
            raise HTTPException(422, "本案没有该物件")
        elif isinstance(cmd, Select):
            ctx.focusId = cmd.itemId
        elif ctx.focusId != cmd.itemId:
            raise HTTPException(409, "请先选中该物件")
        elif isinstance(cmd, Mark):
            if cmd.evidenceId not in target.links:
                raise HTTPException(422, "该物件未关联此材料")
            if cmd.action == "detach":
                ctx.managedEvidence.append(cmd.evidenceId)
                del target.links[cmd.evidenceId]
            else:
                ref = next(
                    r
                    for r in references(db, case, ctx)[cmd.itemId]
                    if r.evidenceId == cmd.evidenceId
                )
                if ref.status != "pending" or ref.simulated:
                    raise HTTPException(409, "仅可核对已归档、完整且非模拟的材料")
                target.links[cmd.evidenceId].checked = True
        elif cmd.kind not in REQUIRED[target.topic]:
            raise HTTPException(422, "材料类型与物件不匹配")
        elif isinstance(cmd, Reply):
            if cmd.kind != view(db, case).nextKind:
                raise HTTPException(409, "当前追问已变化")
            target.answers[cmd.kind] = cmd.answer
        elif isinstance(cmd, Bind):
            row = source(db, case.id, cmd.evidenceId)
            if not row:
                raise HTTPException(422, "须选择本案存证")
            file = row[1]
            if not storage.verify_file(file.storage_key, file.sha256):
                raise HTTPException(409, "文件完整性校验失败")
            if any(
                link.sha256 == file.sha256
                for target in ctx.targets
                for link in target.links.values()
            ):
                raise HTTPException(409, "此文件已关联，请先解除原关联")
            if db.scalar(
                select(DepositClaim.id).where(
                    DepositClaim.case_id == case.id,
                    DepositClaim.evidence_item_id == row[0].id,
                )
            ):
                raise HTTPException(409, "请先在核算页解除主张对该存证的引用")
            target.links[cmd.evidenceId] = Link(kind=cmd.kind, sha256=file.sha256)
    if len(ctx.targets) > 50 or len(ctx.statements) > 50:
        raise HTTPException(422, "单案最多记录 50 项物件和 50 条陈述")
    ctx.receipt = digest
    ctx.receiptId = cmd.requestId
    touch(case, ctx, cmd.action)
    return view(db, case), True
