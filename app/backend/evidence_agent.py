"""Server-owned checkpoint. Derive coverage from the case archive on every read."""

import hashlib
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
    refs = {}
    for target in ctx.targets:
        records = refs[target.focus.itemId] = []
        for eid, link in target.links.items():
            row = source(db, case.id, eid)
            status = "invalid"
            simulated = bool(row and row[0].checklist_key == "simulation")
            if row:
                item, file = row
                if file.sha256 == link.sha256 and storage.verify_file(
                    file.storage_key, link.sha256
                ):
                    if item.status == "staging":
                        status = "staging"
                    elif item.status == "archived" and item.chain_hash:
                        status = (
                            "checked" if link.checked and not simulated else "pending"
                        )
            records.append(
                Reference(
                    evidenceId=eid, kind=link.kind, status=status, simulated=simulated
                )
            )
    return refs


def material_evidence(db, case):
    """Return archived evidence that is safe to list in a dispute packet.

    The six legacy checklist keys are already confirmed by the explicit
    archive action. Item-level evidence has a separate user check, so it is
    eligible only while a target link is still present and checked, and only
    if the file still matches the hash recorded at bind time.
    """
    ctx = read(case)
    checked = {
        eid: link
        for target in ctx.targets
        for eid, link in target.links.items()
        if link.checked
    }
    rows = db.scalars(
        select(EvidenceItem)
        .where(
            EvidenceItem.case_id == case.id,
            EvidenceItem.status == "archived",
            EvidenceItem.checklist_key != "simulation",
        )
        .order_by(EvidenceItem.archived_at, EvidenceItem.created_at)
    ).all()
    eligible = []
    for item in rows:
        if item.checklist_key in LEGACY_CHECKLIST:
            eligible.append(item)
            continue
        link = checked.get(str(item.id))
        if link is None:
            continue
        file = db.get(StoredFile, item.file_id)
        if not file or file.sha256 != link.sha256:
            continue
        if not storage.verify_file(file.storage_key, file.sha256):
            continue
        eligible.append(item)
    return eligible


def view(db, case):
    ctx = read(case)
    return project(ctx, references(db, case, ctx))


def touch(case, ctx, event):
    ctx.revision += 1
    ctx.lastEvent = event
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
            target.links[cmd.evidenceId] = Link(kind=cmd.kind, sha256=file.sha256)
    if len(ctx.targets) > 50 or len(ctx.statements) > 50:
        raise HTTPException(422, "单案最多记录 50 项物件和 50 条陈述")
    ctx.receipt = digest
    ctx.receiptId = cmd.requestId
    touch(case, ctx, cmd.action)
    return view(db, case), True
