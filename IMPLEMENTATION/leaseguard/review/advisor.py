"""人工复核工作台：顾问接单 / 回填（本机原型，无登录与角色校验，仅内部请求）。"""

from time import time

from fastapi import APIRouter, Request
from sqlalchemy import Column, String, Table, Text, select

from contracts.orchestration import Event

from ..errors import DomainError
from ..schema import AdvisorAccept, AdvisorAnswer, Case
from ..store import cases, metadata, read_case, save_case
from .bridge import transition

router = APIRouter(tags=["Advisor · 人工复核工作台"])
receipts = Table(
    "advisor_receipts",
    metadata,
    Column("case_id", String, primary_key=True),
    Column("request_id", String, primary_key=True),
    Column("command", Text, nullable=False),
)


def _replay(conn, case_id: str, request_id: str, body: str) -> bool:
    seen = conn.scalar(
        select(receipts.c.command).where(
            receipts.c.case_id == case_id, receipts.c.request_id == request_id
        )
    )
    if not seen:
        return False
    if seen != body:
        raise DomainError("request_conflict", "此请求号已用于其他操作。")
    return True


@router.get("/advisor/handoffs")
def list_handoffs(request: Request) -> list[Case]:
    """列出带人工复核任务的案件，供顾问工作台取队列。"""
    with request.app.state.store.engine.connect() as conn:
        rows = conn.execute(select(cases.c.data)).scalars().all()
    items = [Case.model_validate_json(row) for row in rows]
    items = [c for c in items if c.snapshot.handoff]
    items.sort(key=lambda c: (c.snapshot.handoff.createdAt, c.snapshot.caseId))
    return items


@router.post("/cases/{case_id}/advisor/accept")
def accept(case_id: str, payload: AdvisorAccept, request: Request) -> Case:
    """顾问接单：queued / pending 且未过期 → accepted。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        body = payload.model_dump_json()
        if _replay(conn, case_id, payload.requestId, body):
            return case
        transition(
            case,
            Event(kind="advisor_accepted", now=int(time()), handoffId=payload.handoffId),
        )
        conn.execute(
            receipts.insert().values(case_id=case_id, request_id=payload.requestId, command=body)
        )
        return save_case(conn, case)


@router.post("/cases/{case_id}/advisor/answer")
def answer(case_id: str, payload: AdvisorAnswer, request: Request) -> Case:
    """顾问回填复核意见：accepted 且未过期 → answered（回答只在此写入，租客随后 A1 采纳）。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        body = payload.model_dump_json()
        if _replay(conn, case_id, payload.requestId, body):
            return case
        transition(
            case,
            Event(
                kind="advisor_answered",
                now=int(time()),
                handoffId=payload.handoffId,
                answer=payload.answer,
            ),
        )
        conn.execute(
            receipts.insert().values(case_id=case_id, request_id=payload.requestId, command=body)
        )
        return save_case(conn, case)
