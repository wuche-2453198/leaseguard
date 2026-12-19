from hashlib import sha256

from fastapi import APIRouter, Request
from pydantic import Field
from sqlalchemy import select

from ..errors import DomainError
from ..guards import check_revision
from ..review.bridge import observe
from ..samples import PHOTO
from ..schema import Case, Reference, Version
from ..store import cases, read_case, save_case
from .service import calculate

router = APIRouter(prefix="/cases/{case_id}", tags=["B · 存证核算"])


class Archive(Version):
    requestId: str = Field(min_length=1, max_length=80)
    sourceChecked: bool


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
def archive(case_id: str, payload: Archive, request: Request) -> Case:
    """仅归档仓库自带的一张合成旧照。归档提交即失效，重算单独触发。"""
    if not payload.sourceChecked:
        raise DomainError("unchecked", "请先核对合成照片的来源。")
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        s = case.snapshot
        key = conn.scalar(select(cases.c.archive_key).where(cases.c.id == case_id))
        if key == payload.requestId and s.inputRev == payload.inputRev + 1:
            return case
        check_revision(s, payload.inputRev)
        if s.evidenceRefs:
            raise DomainError("duplicate", "合成旧照已归档。")
        if not s.reconVersion:
            raise DomainError("not_calculated", "请先核算首版。")
        raw = PHOTO.read_bytes()
        s.inputRev += 1
        s.evidenceVersion += 1
        s.evidenceRefs = ["入住旧照-01"]
        s.gaps = []
        s.rangeFen = s.confirmedVersion = s.reconVersion = None
        s.nextAction = "recalculate"
        observe(case, "evidence_archived")
        return save_case(
            conn, case, photo=raw, digest=sha256(raw).hexdigest(), archive_key=payload.requestId
        )
