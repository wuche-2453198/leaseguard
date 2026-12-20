from hashlib import sha256
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import Field
from sqlalchemy import select

from contracts.items import Focus, Key, Material
from contracts.orchestration import ActionBase

from .. import items
from ..errors import DomainError
from ..guards import check_revision
from ..review.bridge import observe
from ..samples import PHOTO
from ..schema import Case, Reference, Version
from ..store import cases, first_request, read_case, save_case
from .service import calculate

router = APIRouter(prefix="/cases/{case_id}", tags=["B · 存证核算"])


class Archive(Version):
    requestId: str = Field(min_length=1, max_length=80)
    sourceChecked: bool


class ItemArchive(ActionBase):
    action: Literal["archive_item"]
    focus: Focus
    kind: Material
    sourceChecked: bool


class ItemCheck(ActionBase):
    action: Literal["check_item"]
    focus: Focus
    ref: Key
    sourceChecked: bool


def item_change(conn, case: Case, payload: ItemArchive | ItemCheck) -> Case:
    s = case.snapshot
    if not first_request(conn, s.caseId, payload):
        return case
    check_revision(s, payload.inputRev)
    a = s.agent
    if not a or a.runId != payload.runId or s.progressRev != payload.expectedProgressRev:
        raise DomainError("stale", "当前问题已变化，请刷新案件。")
    if not a.itemPlan or a.itemPlan.focus != payload.focus:
        raise DomainError("invalid_focus", "请先选择对应的核对项目。")
    item = items.target(case, payload.focus)
    if not items.intact(conn, case):
        raise DomainError("integrity", "存证校验失败，请复核原件。")
    if isinstance(payload, ItemArchive):
        items.archive(conn, case, item, payload.kind)
    else:
        items.check(item, payload.ref, case)
    items.sync(case)
    invalidate(case)
    return save_case(conn, case)


def invalidate(case: Case):
    s = case.snapshot
    s.inputRev += 1
    s.evidenceVersion += 1
    s.rangeFen = s.confirmedVersion = s.reconVersion = None
    s.nextAction = "recalculate"
    observe(case, "evidence_archived")


@router.post("/calculate")
def reconcile(case_id: str, payload: Version, request: Request) -> Case:
    """按指定输入版本计算。重复计算已确认的同一版不会清除确认。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        check_revision(case.snapshot, payload.inputRev)
        if case.snapshot.agent and case.snapshot.agent.status in ("failed", "reconciling"):
            raise DomainError("blocked", "工具结果未核实，暂不能计算。")
        previous = case.snapshot.reconVersion
        calculate(case)
        if previous != case.snapshot.reconVersion:
            observe(case, "reconciliation_calculated")
        return save_case(conn, case)


@router.post("/confirm")
def confirm(case_id: str, payload: Reference, request: Request) -> Case:
    """确认当前核算，不能在重算前沿用旧确认。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        s = case.snapshot
        check_revision(s, payload.inputRev)
        if s.reconVersion != payload.reconVersion:
            raise DomainError("stale", "请先重算并查看当前结果。")
        if s.confirmedVersion != s.reconVersion:
            observe(case, "calculation_confirmed")
        s.confirmedVersion = s.reconVersion
        s.nextAction = "assemble"
        return save_case(conn, case)


@router.post("/evidence")
def archive(case_id: str, payload: Archive | ItemArchive | ItemCheck, request: Request) -> Case:
    """按所选物件归档或模拟人工核对，旧演示案仍支持归档合成旧照。"""
    if not payload.sourceChecked:
        raise DomainError("unchecked", "请先核对合成存证的来源。")
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        s = case.snapshot
        if isinstance(payload, (ItemArchive, ItemCheck)):
            return item_change(conn, case, payload)
        if case.inventory is not None:
            raise DomainError("invalid_focus", "请按物件归档本案材料。")
        key = conn.scalar(select(cases.c.archive_key).where(cases.c.id == case_id))
        if key == payload.requestId and s.inputRev == payload.inputRev + 1:
            return case
        check_revision(s, payload.inputRev)
        if s.evidenceRefs:
            raise DomainError("duplicate", "合成旧照已归档。")
        if not s.reconVersion:
            raise DomainError("not_calculated", "请先核算首版。")
        raw = PHOTO.read_bytes()
        s.evidenceRefs = ["入住旧照-01"]
        s.gaps = []
        invalidate(case)
        return save_case(
            conn, case, photo=raw, digest=sha256(raw).hexdigest(), archive_key=payload.requestId
        )
