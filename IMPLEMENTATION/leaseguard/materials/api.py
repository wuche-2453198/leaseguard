from uuid import uuid4

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from ..errors import DomainError
from ..guards import authorize, evidence_ok
from ..schema import Model, Packet, Reference
from ..store import packets, read_case, read_packet
from .service import assemble_text

router = APIRouter(prefix="/cases/{case_id}", tags=["C · 争议材料"])


class Checks(Model):
    facts: bool
    amount: bool
    purpose: bool


class Release(Model):
    downloadId: str


@router.post("/packets", status_code=201)
def assemble(case_id: str, ref: Reference, request: Request) -> Packet:
    """按已确认版本组装不可编辑的单通道草稿。"""
    with request.app.state.store.transaction() as conn:
        case = read_case(conn, case_id)
        authorize(case.snapshot, ref, "assemble", checked=False, intact=evidence_ok(conn, case))
        packet = assemble_text(case, ref)
        conn.execute(
            packets.insert().values(
                id=packet.packetId, case_id=case_id, data=packet.model_dump_json()
            )
        )
        return packet


@router.post("/packets/{packet_id}/export")
def export(case_id: str, packet_id: str, checks: Checks, request: Request) -> Release:
    """逐项确认不可变草稿。相同草稿重复调用返回同一下载标识。"""
    with request.app.state.store.transaction() as conn:
        packet, existing = read_packet(conn, case_id, packet_id)
        case = read_case(conn, case_id)
        s = case.snapshot
        authorize(
            s,
            packet,
            "export",
            checked=all(checks.model_dump().values()),
            intact=evidence_ok(conn, case),
        )
        ticket = existing or uuid4().hex
        if not existing:
            conn.execute(
                packets.update().where(packets.c.id == packet_id).values(release_id=ticket)
            )
        return Release(downloadId=ticket)


@router.get(
    "/downloads/{download_id}",
    response_class=Response,
    responses={200: {"content": {"text/plain": {"schema": {"type": "string"}}}}},
)
def download(case_id: str, download_id: str, request: Request) -> Response:
    """下载前再次核对服务端记录，不接受浏览器指定的文件内容和校验状态。"""
    with request.app.state.store.transaction() as conn:
        body = conn.scalar(
            select(packets.c.data).where(
                packets.c.case_id == case_id, packets.c.release_id == download_id
            )
        )
        if body is None:
            raise DomainError("not_found", "下载记录不存在。", 404)
        packet = Packet.model_validate_json(body)
        case = read_case(conn, case_id)
        s = case.snapshot
        authorize(s, packet, "download", checked=True, intact=evidence_ok(conn, case))
        return Response(
            packet.body,
            media_type="text/plain",
            headers={
                "Content-Disposition": f'attachment; filename="LeaseGuard-v{packet.reconVersion}.txt"',
                "Cache-Control": "no-store",
            },
        )
