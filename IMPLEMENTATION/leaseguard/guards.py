"""B owns this shared check. C calls it inside the same transaction as each operation."""

from hashlib import sha256

from sqlalchemy import select

from .errors import DomainError
from .items import intact
from .schema import Case, Operation, Reference, Snapshot
from .store import cases


def check_revision(state: Snapshot, rev: int):
    if rev != state.inputRev:
        raise DomainError("stale", "核算依据已更新，请刷新案件并重新确认。")


def authorize(
    state: Snapshot, ref: Reference, operation: Operation, *, checked: bool, intact: bool
):
    check_revision(state, ref.inputRev)
    if ref.reconVersion != state.reconVersion:
        raise DomainError("stale", "核算版本已过期，请重新组装材料。")
    if state.confirmedVersion != state.reconVersion:
        raise DomainError("unconfirmed", "请先确认当前核算。")
    if operation != "assemble" and not checked:
        raise DomainError("unchecked", "请逐项确认事实、金额和诉求。")
    if not intact:
        raise DomainError("integrity", "存证校验失败，请复核原件。")


def evidence_ok(conn, case: Case) -> bool:
    if case.inventory is not None:
        return intact(conn, case)
    state = case.snapshot
    if not state.evidenceRefs:
        return True
    raw, digest = conn.execute(
        select(cases.c.photo, cases.c.digest).where(cases.c.id == state.caseId)
    ).one()
    return bool(raw and sha256(raw).hexdigest() == digest)
