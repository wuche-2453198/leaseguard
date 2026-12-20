"""Tenant commands only. Version check, event receipt and state commit share one transaction."""

from fastapi import APIRouter, Request
from sqlalchemy import Column, String, Table, Text, select

from contracts.orchestration import TenantAction

from ..errors import DomainError
from ..ledger.service import calculate
from ..schema import Case
from ..store import metadata, read_case, save_case
from .bridge import observe, transition

router = APIRouter(tags=["Agent"])
receipts = Table(
    "agent_receipts",
    metadata,
    Column("case_id", String, primary_key=True),
    Column("request_id", String, primary_key=True),
    Column("command", Text, nullable=False),
)


@router.post("/cases/{case_id}/agent/actions")
def act(case_id: str, payload: TenantAction, request: Request) -> Case:
    """回答当前追问、选择押金候选、主动申请或撤回内部复核。重试返回本案最新快照。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        body = payload.model_dump_json()
        seen = conn.scalar(
            select(receipts.c.command).where(
                receipts.c.case_id == case_id, receipts.c.request_id == payload.requestId
            )
        )
        if seen:
            if seen != body:
                raise DomainError("request_conflict", "此请求号已用于其他操作。")
            return case
        intent = transition(case, payload)
        if intent == "calculate":
            s = case.snapshot
            s.confirmedVersion = s.reconVersion = s.rangeFen = None
            calculate(case)
            observe(case, "reconciliation_calculated")
        conn.execute(
            receipts.insert().values(case_id=case_id, request_id=payload.requestId, command=body)
        )
        return save_case(conn, case)
