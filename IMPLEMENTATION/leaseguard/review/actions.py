"""Tenant commands only. Version check, event receipt and state commit share one transaction."""

from fastapi import APIRouter, Request

from contracts.orchestration import TenantAction

from ..ledger.service import calculate
from ..schema import Case
from ..store import first_request, read_case, save_case
from .bridge import observe, transition

router = APIRouter(tags=["Agent"])


@router.post("/cases/{case_id}/agent/actions")
def act(case_id: str, payload: TenantAction, request: Request) -> Case:
    """选择核对物件、回答当前追问、选择押金候选、主动申请或撤回内部复核。重试返回本案最新快照。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        if not first_request(conn, case_id, payload):
            return case
        intent = transition(case, payload)
        if intent == "calculate":
            s = case.snapshot
            s.confirmedVersion = s.reconVersion = s.rangeFen = None
            calculate(case)
            observe(case, "reconciliation_calculated")
        return save_case(conn, case)
