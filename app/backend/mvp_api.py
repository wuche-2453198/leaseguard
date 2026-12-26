from __future__ import annotations

import hashlib
import io
import json
import mimetypes
import re
import uuid
import zipfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from contracts.evidence import Command, Plan
from agent.priority import Metrics
from agent.risks import scan as risk_scan
from agent.semantic import step as semantic_step
from contracts.orchestration import (
    AnswerQuestion,
    Decision,
    Rejected,
    RequestGuidance,
    ResolveDeposit,
)
from contracts.review_output import ReviewResponse
from contracts.risks import POLICY, ReviewRisks
from contracts.semantic import AnswerSemantic, StartSemantic

from . import evidence_agent, materials, review_agent, storage
from .db import get_db
from .documents import extract_fields, render_pdf, split_clauses
from .main import AuthContext, current_auth, require_csrf, require_roles
from .models import (
    AuditEvent,
    Case,
    CaseAccess,
    ConsentRecord,
    ContractReview,
    DataRequest,
    DepositClaim,
    DisputeMaterial,
    EvidenceItem,
    HandoffTask,
    Notification,
    ProcessingJob,
    Reconciliation,
    RuleVersion,
    StoredFile,
    User,
    UserSession,
)
from .mvp_service import (
    enqueue_job,
    invalidate_materials,
    invalidate_reconciliations,
    job_payload,
    review_payload,
)
from .rules import (
    CURRENT_VERSION,
    RuleDocumentError,
    ensure_current_rule,
    evaluate_regression,
    parse_rule_document,
    review_contract,
)
from .security import utcnow, verify_password
from .semantic_service import reserve, store_result

router = APIRouter(prefix="/api/v1")
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_KINDS = {"contract", "evidence", "attachment"}
CHECKLIST = [
    {"key": "entry", "area": "玄关", "label": "入户门、门框与门锁", "required": True, "hint": "拍清门锁、门框边缘和开合范围"},
    {"key": "living", "area": "客厅", "label": "墙面、地面、家具与设备", "required": True, "hint": "从入口连续拍摄，保留已有划痕"},
    {"key": "bedroom", "area": "卧室", "label": "衣柜、床架、床垫与窗户", "required": True, "hint": "打开柜门，记录内部和表面状态"},
    {"key": "kitchen", "area": "厨房", "label": "台面、橱柜、水槽、灶具与冰箱", "required": True, "hint": "记录台面缝隙、水槽和电器外观"},
    {"key": "bathroom", "area": "卫生间", "label": "洁具、淋浴、地漏与墙面缝隙", "required": True, "hint": "近拍地漏和墙地砖接缝"},
    {"key": "balcony", "area": "阳台", "label": "门窗、护栏、地面与排水", "required": False, "hint": "记录玻璃、锁扣、护栏和排水口"},
]
CHANNELS = {
    "12315": ["租赁合同", "押金核算表", "入住存证包", "房东主张与沟通记录", "身份证明"],
    "mediation": ["调解申请书", "租赁合同", "押金核算表", "入住存证包", "双方沟通记录"],
    "small-claims": ["起诉状草稿", "证据目录", "事实时间线", "押金核算表", "入住存证包", "身份证明"],
}
GuidanceAction = Annotated[RequestGuidance | AnswerQuestion, Field(discriminator="action")]
GUIDANCE_NO_RESULT = (
    "暂时无法根据这条诉求生成下一步建议。下一步建议只在当前审查仍存在对应缺口时提供"
    "（例如押金或付款凭据待核对、签署版本待确认、自然损耗责任待核实）；"
    "入住照片、交接清单或扣款凭据请前往入住存证页处理。"
)
GUIDANCE_NO_BUDGET = (
    "本次审查的步骤预算已用尽，暂时无法生成新的下一步建议。"
    "请先处理当前待办，或修正合同后重新发起审查。"
)
GUIDANCE_STALE = "合同或核对进度已变化，请刷新后再试。"


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReviewCreate(ApiModel):
    file_id: uuid.UUID


class PageCorrection(ApiModel):
    amounts_reviewed: bool = False
    text: str = Field(min_length=1, max_length=100_000)


class EvidenceCreate(ApiModel):
    file_id: uuid.UUID
    checklist_key: str = Field(min_length=1, max_length=80)
    captured_at: datetime


class EvidenceDelete(ApiModel):
    evidence_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class ClaimEvidence(ApiModel):
    evidence_item_id: uuid.UUID | None
    previous_evidence_item_id: uuid.UUID | None


class ClaimCreate(ApiModel):
    title: str = Field(min_length=2, max_length=160)
    amount: float = Field(gt=0, le=100_000_000)
    category: str = Field(default="other", max_length=50)
    description: str = Field(default="", max_length=4000)
    contract_basis: str | None = Field(default=None, max_length=4000)
    evidence_item_id: uuid.UUID | None = None


class ReconciliationCreate(ApiModel):
    deposit_amount: float = Field(gt=0, le=100_000_000)
    disputed_amount: float = Field(default=0, ge=0, le=100_000_000)
    litigation: bool = False
    manual_handoff: bool = False


class HandoffCreate(ApiModel):
    trigger: str = Field(default="tenant_request", min_length=2, max_length=80)
    question: str = Field(default="", max_length=2000)
    focus: str = Field(default="", max_length=100)
    contact: str = Field(default="", max_length=200)
    preferred_time: str = Field(default="", max_length=200)


class MaterialEventInput(ApiModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    type: str = Field(default="other", max_length=30)
    description: str = Field(min_length=1, max_length=2000)


class MaterialUpdate(ApiModel):
    fields: dict[str, str] | None = None
    events: list[MaterialEventInput] | None = Field(default=None, max_length=100)


class MaterialExport(ApiModel):
    include_appendix: bool = False


class DepositTotal(ApiModel):
    todo_id: str = Field(min_length=1, max_length=80)
    option_ids: list[str] = Field(min_length=1, max_length=20)


class NotificationPatch(ApiModel):
    read: bool | None = None
    dismissed: bool | None = None


class DeletionConfirm(ApiModel):
    password: str = Field(min_length=1, max_length=128)


class CounselOpinion(ApiModel):
    opinion: str = Field(min_length=10, max_length=10_000)
    basis: str = Field(min_length=2, max_length=10_000)
    next_action: str = Field(min_length=2, max_length=10_000)


class HandoffDecision(ApiModel):
    decision: Literal["adopted", "declined"]


class RuleSample(ApiModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1)
    expected_rule_ids: list[Annotated[str, Field(min_length=1)]]


class RuleCreate(ApiModel):
    yaml_text: str = Field(min_length=20, max_length=500_000)
    city: str = Field(default="上海", min_length=2, max_length=50)
    effective_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    change_note: str = Field(min_length=2, max_length=10_000)
    legal_basis: str = Field(min_length=2, max_length=20_000)
    regression_set: list[RuleSample] = Field(min_length=1, max_length=500)


class MaterialCreate(ApiModel):
    channel: Literal["12315", "mediation", "small-claims"]


class CaseAccessGrant(ApiModel):
    user_id: uuid.UUID


def _notify(
    db: Session,
    *,
    user_id: uuid.UUID,
    case_id: uuid.UUID | None,
    kind: str,
    message: str,
    link_view: str | None = None,
    entity_kind: str | None = None,
    entity_id: str | None = None,
) -> Notification:
    row = Notification(
        user_id=user_id,
        case_id=case_id,
        kind=kind,
        message=message,
        link_view=link_view,
        entity_kind=entity_kind,
        entity_id=entity_id,
    )
    db.add(row)
    return row


def _resolve_notifications(db: Session, user_id: uuid.UUID, case_id: uuid.UUID | None, kinds: tuple[str, ...]) -> None:
    """Collapse notifications that a later confirmation has made obsolete."""
    rows = db.scalars(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.case_id == case_id,
            Notification.kind.in_(kinds),
            Notification.dismissed_at.is_(None),
        )
    ).all()
    for row in rows:
        row.dismissed_at = utcnow()
        row.read_at = row.read_at or utcnow()


def _audit(
    db: Session,
    user: User,
    action: str,
    resource_type: str,
    resource_id: str,
    detail: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            actor_role=user.role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail or {},
        )
    )


def _own_case(db: Session, user: User, case_id: uuid.UUID) -> Case:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(404, "案件不存在")
    if user.role != "tenant" or case.owner_id != user.id:
        raise HTTPException(403, "只有案件所有者可以执行此操作")
    return case


def _case_read(db: Session, user: User, case_id: uuid.UUID) -> Case:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(404, "案件不存在")
    if user.role == "tenant" and case.owner_id == user.id:
        return case
    if user.role == "counsel":
        allowed = db.scalar(
            select(CaseAccess.id).where(
                CaseAccess.case_id == case.id,
                CaseAccess.user_id == user.id,
            )
        )
        if allowed:
            return case
    raise HTTPException(403, "无权访问该案件")


def _file_view(file: StoredFile) -> dict[str, Any]:
    token = storage.make_download_token(str(file.id))
    return {
        "id": str(file.id),
        "case_id": str(file.case_id) if file.case_id else None,
        "kind": file.kind,
        "original_name": file.original_name,
        "media_type": file.media_type,
        "size_bytes": file.size_bytes,
        "sha256": file.sha256,
        "status": file.status,
        "page_count": file.page_count,
        "created_at": file.created_at.isoformat(),
        "download_url": f"/api/v1/downloads/{token}",
        "expires_in": 600,
    }


def _store_generated(
    db: Session,
    user: User,
    data: bytes,
    name: str,
    media_type: str,
    *,
    case_id: uuid.UUID | None,
    kind: str = "export",
) -> StoredFile:
    storage_key, digest = storage.write_bytes(data)
    file = StoredFile(
        case_id=case_id,
        uploaded_by_id=user.id,
        kind=kind,
        original_name=name,
        media_type=media_type,
        size_bytes=len(data),
        sha256=digest,
        storage_key=storage_key,
        status="generated",
    )
    db.add(file)
    db.flush()
    return file


def _claim_hash(deposit_amount: float, claims: list[DepositClaim], states) -> str:
    payload = {
        "deposit_amount": f"{deposit_amount:.2f}",
        "claims": [
            {
                "id": str(item.id),
                "amount": f"{float(item.amount):.2f}",
                "basis": item.contract_basis,
                "evidence": str(item.evidence_item_id)
                if item.evidence_item_id
                else None,
                "category": item.category,
                **(
                    {"sha256": states[item.evidence_item_id].file.sha256}
                    if item.evidence_item_id
                    else {}
                ),
            }
            for item in sorted(claims, key=lambda row: str(row.id))
        ],
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def _valid_inputs(db, row, states):
    claims = db.scalars(
        select(DepositClaim).where(DepositClaim.case_id == row.case_id)
    ).all()
    return (
        all(
            not c.evidence_item_id
            or (
                c.evidence_item_id in states and states[c.evidence_item_id].allows(c.id)
            )
            for c in claims
        )
        and _claim_hash(float(row.deposit_amount), claims, states) == row.input_hash
    )


def _require_current_packet(db, case, row, material=None):
    states = evidence_agent.admissions(db, case)
    if not _valid_inputs(db, row, states):
        raise HTTPException(409, "核算证据已变化或失效，请重新核算并确认")
    manifest = evidence_agent.snapshot(states)
    if material and material.content.get("evidence_manifest") != manifest:
        raise HTTPException(409, "证据目录已变化或文件校验失败，请重新组装")
    return states, manifest


def _create_handoff(
    db: Session,
    case: Case,
    user: User,
    trigger: str,
    snapshot: dict[str, Any],
) -> HandoffTask:
    existing = db.scalar(
        select(HandoffTask).where(
            HandoffTask.case_id == case.id,
            HandoffTask.status.in_(("pending", "accepted", "opinion_returned")),
        )
    )
    if existing:
        return existing
    task = HandoffTask(
        case_id=case.id,
        opened_by_id=user.id,
        trigger=trigger,
        snapshot=snapshot,
    )
    db.add(task)
    db.flush()
    _audit(db, user, "创建人工交接", "handoff", str(task.id), {"trigger": trigger})
    return task


@router.get("/counselors")
def list_available_counselors(
    _context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(User)
        .where(User.role == "counsel", User.status == "active")
        .order_by(User.display_name)
    ).all()
    return [
        {"id": str(row.id), "username": row.username, "display_name": row.display_name}
        for row in rows
    ]


@router.get("/cases/{case_id}/access")
def list_case_access(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    case = _own_case(db, context.user, case_id)
    rows = db.scalars(
        select(CaseAccess)
        .where(CaseAccess.case_id == case.id)
        .order_by(CaseAccess.created_at)
    ).all()
    return [
        {
            "id": str(row.id),
            "user_id": str(row.user_id),
            "display_name": db.get(User, row.user_id).display_name,
            "access_level": row.access_level,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.post("/cases/{case_id}/access", status_code=201)
def grant_case_access_v1(
    case_id: uuid.UUID,
    payload: CaseAccessGrant,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _own_case(db, context.user, case_id)
    counselor = db.get(User, payload.user_id)
    if not counselor or counselor.role != "counsel" or counselor.status != "active":
        raise HTTPException(422, "只能授权给已激活的法律顾问账号")
    existing = db.scalar(
        select(CaseAccess).where(
            CaseAccess.case_id == case.id,
            CaseAccess.user_id == counselor.id,
        )
    )
    if not existing:
        existing = CaseAccess(
            case_id=case.id,
            user_id=counselor.id,
            access_level="counsel_review",
            created_by_id=context.user.id,
        )
        db.add(existing)
        db.flush()
        _audit(db, context.user, "授权顾问复核案件", "case", str(case.id), {"counsel_id": str(counselor.id)})
    db.commit()
    return {
        "id": str(existing.id),
        "user_id": str(counselor.id),
        "display_name": counselor.display_name,
        "access_level": existing.access_level,
        "created_at": existing.created_at.isoformat(),
    }


@router.post("/cases/{case_id}/files", status_code=201)
async def upload_file(
    case_id: uuid.UUID,
    file: UploadFile = File(...),
    kind: str = Form("attachment"),
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _own_case(db, context.user, case_id)
    if kind not in ALLOWED_KINDS:
        raise HTTPException(422, "文件用途无效")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "单个文件不能超过 25 MB")
    if not data:
        raise HTTPException(422, "文件内容为空")
    original_name = Path(file.filename or "upload.bin").name[:255]
    media_type = (file.content_type or mimetypes.guess_type(original_name)[0] or "application/octet-stream").lower()
    suffix = original_name.lower().rsplit(".", 1)[-1] if "." in original_name else ""
    document_allowed = (
        media_type == "application/pdf" or suffix == "pdf"
        or media_type.startswith("image/") or suffix in {"png", "jpg", "jpeg", "webp", "bmp"}
        or media_type.startswith("text/") or suffix in {"txt", "md"}
    )
    video_allowed = media_type.startswith("video/") or suffix in {"mp4", "mov", "webm"}
    if not document_allowed and not (kind == "evidence" and video_allowed):
        raise HTTPException(415, "合同支持 PDF、文本和图片；存证还支持常见视频格式")
    if kind == "contract" and video_allowed:
        raise HTTPException(415, "合同文件不能使用视频格式")
    if (media_type == "application/pdf" or suffix == "pdf") and not data.startswith(b"%PDF"):
        raise HTTPException(422, "文件头与 PDF 类型不一致")
    digest = hashlib.sha256(data).hexdigest()
    duplicate = db.scalar(
        select(StoredFile).where(
            StoredFile.case_id == case.id,
            StoredFile.kind == kind,
            StoredFile.sha256 == digest,
            StoredFile.status == "stored",
        )
    )
    if duplicate:
        return _file_view(duplicate)
    if kind == "evidence":
        count = db.scalar(
            select(func.count(StoredFile.id)).where(
                StoredFile.case_id == case.id,
                StoredFile.kind == "evidence",
            )
        )
        if int(count or 0) >= 30:
            raise HTTPException(422, "单个案件最多上传 30 张存证照片或视频")
    storage_key, digest = storage.write_bytes(data)
    stored = StoredFile(
        case_id=case.id,
        uploaded_by_id=context.user.id,
        kind=kind,
        original_name=original_name,
        media_type=media_type,
        size_bytes=len(data),
        sha256=digest,
        storage_key=storage_key,
    )
    db.add(stored)
    db.flush()
    _audit(db, context.user, "上传案件文件", "file", str(stored.id), {"kind": kind, "sha256": digest})
    db.commit()
    return _file_view(stored)


@router.get("/downloads/{token}")
def signed_download(token: str, inline: bool = False, db: Session = Depends(get_db)) -> StreamingResponse:
    try:
        file_id = uuid.UUID(storage.verify_download_token(token))
    except ValueError as exc:
        raise HTTPException(403, "下载链接无效或已过期") from exc
    stored = db.get(StoredFile, file_id)
    if not stored:
        raise HTTPException(404, "文件不存在")
    data = storage.read_bytes(stored.storage_key)
    filename = (stored.original_name or f"{stored.id}.bin").replace("\r", "").replace("\n", "")
    ascii_name = "".join(ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "_" for ch in filename) or f"{stored.id}.bin"
    previewable = stored.media_type in {
        "image/jpeg", "image/png", "image/gif", "image/bmp", "image/webp",
        "text/plain", "application/pdf", "image/avif", "video/mp4", "video/quicktime", "video/webm",
    }
    disposition = "inline" if inline and previewable else "attachment"
    return StreamingResponse(
        iter([data]),
        media_type=stored.media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f"{disposition}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename)}",
        },
    )


def _latest_review(db: Session, case_id: uuid.UUID) -> ContractReview | None:
    return db.scalar(
        select(ContractReview)
        .where(ContractReview.case_id == case_id)
        .execution_options(populate_existing=True)
        .order_by(ContractReview.created_at.desc(), ContractReview.id.desc())
        .limit(1)
    )


def _edit_review(db: Session, user: User, review_id: uuid.UUID, version: str | None = None) -> ContractReview:
    case_id = db.scalar(select(ContractReview.case_id).where(ContractReview.id == review_id))
    if not case_id:
        raise HTTPException(404, "审查记录不存在")
    _own_case(db, user, case_id)
    db.get(Case, case_id, with_for_update=True, populate_existing=True)
    review = _latest_review(db, case_id)
    if not review or review.id != review_id or review.status != "completed":
        raise HTTPException(409, "请在最新一份已完成的合同审查中操作。")
    plan = review_agent.public_plan(review) or {}
    current = f"{review.revision}.{plan.get('progressRev', 0)}"
    if version is not None and current != version:
        raise HTTPException(409, "合同或核对进度已变化，请刷新再试。")
    return review


@router.post("/contract-reviews/{review_id}/agent/semantic", response_model=ReviewResponse)
def review_semantics(
    review_id: uuid.UUID,
    payload: StartSemantic | AnswerSemantic,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _model_review(review_id, payload, request, context, db)


@router.post("/contract-reviews/{review_id}/agent/risks", response_model=ReviewResponse)
def review_risks(
    review_id: uuid.UUID,
    payload: ReviewRisks,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _model_review(review_id, payload, request, context, db)


def _model_review(review_id, payload, request, context, db):
    review = _edit_review(db, context.user, review_id)
    try:
        reservation = reserve(review, payload)
    except Rejected as exc:
        raise HTTPException(409, "复核处理中，或条款和问题已更新，请刷新核对。") from exc
    if not reservation:
        return review_payload(review)

    token, view, answer = reservation
    is_risk = isinstance(payload, ReviewRisks)
    event = "申请模型风险审查" if is_risk else ("申请条款复核" if answer is None else "回答复核追问")
    audit = {"revision": review.revision, "action": payload.action}
    if is_risk:
        audit.update(policy=POLICY, consent=payload.modelConsent, preview=payload.previewDigest,
                     selected=payload.passageIds, skipped=view.view.skipped)
    _audit(db, context.user, event, "contract_review", str(review.id), audit)
    db.commit()
    db.expire_all()
    metrics = Metrics()
    findings = None
    if is_risk:
        result, findings = risk_scan(view, metrics)
    else:
        result = semantic_step(view, answer, metrics)

    # During inference another tab can correct, confirm or replace the contract.
    user = current_auth(request, db).user
    review = _edit_review(db, user, review_id)
    try:
        store_result(review, token, payload, result, findings)
    except Rejected as exc:
        raise HTTPException(409, "合同或核对进度已变化，已丢弃旧版复核结果。") from exc
    _audit(db, user, "保存模型风险审查" if is_risk else "保存条款复核进度", "contract_review", str(review.id),
           {"revision": review.revision, "status": result.status,
            "provider_outcome": metrics.outcome, "elapsed_ms": metrics.elapsedMs})
    db.commit()
    return review_payload(review)


@router.post("/contract-reviews/{review_id}/agent/actions", response_model=ReviewResponse)
def agent_action(
    review_id: uuid.UUID,
    payload: ResolveDeposit,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = _edit_review(db, context.user, review_id)
    try:
        changed = review_agent.resolve(review, payload)
    except Rejected as exc:
        raise HTTPException(409, "候选项、请求号或合同版本已变化，请刷新再试。") from exc
    if changed:
        invalidate_reconciliations(db, review.case_id)
        _audit(db, context.user, "核对合同押金候选", "contract_review", str(review.id),
               {"revision": review.revision, "option_id": payload.optionId, "request_id": payload.requestId})
        db.commit()
    return review_payload(review)


@router.post("/contract-reviews/{review_id}/agent/guidance", response_model=ReviewResponse)
def review_guidance(
    review_id: uuid.UUID,
    payload: GuidanceAction,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = _edit_review(db, context.user, review_id)
    if isinstance(payload, AnswerQuestion):
        try:
            changed = review_agent.answer_guidance(review, payload)
        except Rejected as exc:
            if str(exc) == "request_conflict":
                raise HTTPException(
                    409, "该请求号已用于不同的请求，请换用新的请求号。"
                ) from exc
            raise HTTPException(
                409, "当前追问已过期、已作答或与请求不匹配，请刷新后再试。"
            ) from exc
        if changed:
            _audit(
                db,
                context.user,
                "回答下一步建议追问",
                "contract_review",
                str(review.id),
                {"questionId": payload.questionId, "answer": payload.answer},
            )
            db.commit()
        return review_payload(review)

    if not payload.goal.strip():
        raise HTTPException(422, "请填写 1 至 120 字的合成诉求。")
    try:
        ticket = review_agent.reserve_guidance(review, payload)
    except Rejected as exc:
        detail = {
            "guidance_asking": "已有待回答的下一步建议，请先回答当前问题后再重新生成。",
            "guidance_busy": "下一步建议正在生成，请稍后刷新后再试。",
            "request_conflict": "该请求号已用于不同的请求，请换用新的请求号。",
        }.get(str(exc), GUIDANCE_STALE)
        raise HTTPException(409, detail) from exc
    if ticket is None:
        return review_payload(review)

    metrics = Metrics()
    updated: Decision | None = None
    if ticket.mode == "rules":
        # Local rules never call the provider, so they stay inside the short locked transaction.
        try:
            updated, metrics = review_agent.generate_guidance(
                ticket, (review.agent_state or {})["decision"]
            )
            stored = review_agent.store_guidance(review, ticket, updated, metrics)
        except Rejected as exc:
            db.rollback()
            raise HTTPException(409, GUIDANCE_STALE) from exc
        if stored == "none":
            # No guidance, no budget change and no receipt: leave the checkpoint untouched.
            db.rollback()
            exhausted = "guidance_skipped_budget" in updated.agent.steps
            raise HTTPException(422, GUIDANCE_NO_BUDGET if exhausted else GUIDANCE_NO_RESULT)
        _audit(
            db,
            context.user,
            "生成下一步建议",
            "contract_review",
            str(review.id),
            review_agent.guidance_audit(ticket, updated, metrics),
        )
        db.commit()
        return review_payload(review)

    # Provider mode: commit only the short lease so no row lock or transaction spans the call.
    db.commit()
    db.expire_all()
    try:
        current = db.get(ContractReview, review_id)
        state = current.agent_state or {} if current is not None else {}
        if (
            current is None
            or "decision" not in state
            or state.get("guidanceLease", {}).get("token") != ticket.token
        ):
            raise Rejected("replaced")
        # Release the read transaction before the remote call; no lock or stale identity-map
        # instance survives across it. The fresh check happens again after the call returns.
        db.rollback()
        updated, metrics = review_agent.generate_guidance(ticket, state["decision"])
        user = current_auth(request, db).user
        # Another tab may have confirmed, corrected or resolved while the model was running.
        db.expire_all()
        review = _edit_review(db, user, review_id)
        stored = review_agent.store_guidance(review, ticket, updated, metrics)
    except Rejected as exc:
        db.rollback()
        fresh = db.get(ContractReview, review_id, populate_existing=True)
        if fresh is not None and review_agent.release_guidance(fresh, ticket.token):
            db.commit()
        raise HTTPException(409, GUIDANCE_STALE) from exc
    except HTTPException:
        db.rollback()
        fresh = db.get(ContractReview, review_id, populate_existing=True)
        if fresh is not None and review_agent.release_guidance(fresh, ticket.token):
            db.commit()
        raise
    except Exception:
        # Unexpected provider/agent failures must not keep the lease for its full lifetime.
        db.rollback()
        fresh = db.get(ContractReview, review_id, populate_existing=True)
        if fresh is not None and review_agent.release_guidance(fresh, ticket.token):
            db.commit()
        raise

    if stored == "none":
        # Release the lease only: no decision, receipt, budget or audit change.
        db.commit()
        exhausted = "guidance_skipped_budget" in updated.agent.steps
        raise HTTPException(422, GUIDANCE_NO_BUDGET if exhausted else GUIDANCE_NO_RESULT)

    _audit(
        db,
        context.user,
        "生成下一步建议",
        "contract_review",
        str(review.id),
        review_agent.guidance_audit(ticket, updated, metrics),
    )
    db.commit()
    return review_payload(review)


@router.post("/cases/{case_id}/contract-reviews", status_code=202)
def start_contract_review(
    case_id: uuid.UUID,
    payload: ReviewCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _own_case(db, context.user, case_id)
    file = db.get(StoredFile, payload.file_id)
    if not file or file.case_id != case.id or file.kind != "contract":
        raise HTTPException(422, "请选择本案已上传的合同文件")
    db.get(Case, case.id, with_for_update=True)
    key = idempotency_key or f"review:{file.id}"
    existing_job = db.scalar(select(ProcessingJob).where(ProcessingJob.idempotency_key == key))
    if existing_job:
        if (
            existing_job.kind != "contract_review"
            or existing_job.case_id != case.id
            or existing_job.requested_by_id != context.user.id
        ):
            raise HTTPException(409, "该幂等键已用于其他任务")
        review = db.get(ContractReview, uuid.UUID(str(existing_job.payload["review_id"])))
        return {"review": review_payload(review), "job": job_payload(existing_job)}
    prior_reconciliations = db.scalars(
        select(Reconciliation).where(
            Reconciliation.case_id == case.id,
            Reconciliation.status.in_(("draft", "confirmed")),
        )
    ).all()
    prior_materials = db.scalars(
        select(DisputeMaterial).where(
            DisputeMaterial.case_id == case.id,
            DisputeMaterial.status.in_(("draft", "confirmed")),
        )
    ).all()
    invalidate_reconciliations(db, case.id)
    _resolve_notifications(db, case.owner_id, case.id, ("review_ready", "review_confirmed"))
    review = ContractReview(case_id=case.id, file_id=file.id)
    db.add(review)
    db.flush()
    job = enqueue_job(
        db,
        kind="contract_review",
        requested_by_id=context.user.id,
        case_id=case.id,
        payload={"review_id": str(review.id)},
        idempotency_key=key,
    )
    _audit(db, context.user, "提交合同审查", "contract_review", str(review.id))
    db.commit()
    return {
        "review": review_payload(review),
        "job": job_payload(job),
        "invalidated": {
            "reconciliations": len(prior_reconciliations),
            "materials": len(prior_materials),
        },
    }


@router.get("/contract-reviews/{review_id}", response_model=ReviewResponse)
def get_review(
    review_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = db.get(ContractReview, review_id)
    if not review:
        raise HTTPException(404, "审查记录不存在")
    _case_read(db, context.user, review.case_id)
    return review_payload(review)


@router.get("/contract-reviews/{review_id}/pages/{page}/amounts/{index}", response_class=Response)
def amount_image(
    review_id: uuid.UUID,
    page: int,
    index: int,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> Response:
    """The server chooses the crop. Never accept arbitrary client coordinates."""
    from .amount_ocr import preview
    from .documents import render_page

    review = db.get(ContractReview, review_id)
    if not review:
        raise HTTPException(404, "审查记录不存在")
    _own_case(db, context.user, review.case_id)
    if not 1 <= page <= len(review.pages):
        raise HTTPException(404, "页码不存在")
    hints = review.pages[page-1].get("amount_hints", [])
    if not 0 <= index < len(hints):
        raise HTTPException(404, "金额区域不存在")
    file = db.get(StoredFile, review.file_id)
    if not file or file.case_id != review.case_id or not storage.verify_file(file.storage_key, file.sha256):
        raise HTTPException(409, "原件校验失败")
    data = storage.read_bytes(file.storage_key)
    if file.media_type == "application/pdf" or file.original_name.lower().endswith(".pdf"):
        data = render_page(data, page-1)
    return Response(preview(data, hints[index]["box"]), media_type="image/png",
                    headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


@router.get("/cases/{case_id}/contract-reviews", response_model=list[ReviewResponse])
def list_contract_reviews(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _case_read(db, context.user, case_id)
    rows = db.scalars(
        select(ContractReview)
        .where(ContractReview.case_id == case_id)
        .order_by(ContractReview.created_at.desc(), ContractReview.id.desc())
    ).all()
    return [review_payload(row) for row in rows]


@router.get("/jobs/{job_id}")
def get_processing_job(
    job_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    job = db.get(ProcessingJob, job_id)
    if not job:
        raise HTTPException(404, "任务不存在")
    if job.case_id:
        _case_read(db, context.user, job.case_id)
    elif job.requested_by_id != context.user.id and context.user.role != "admin":
        raise HTTPException(403, "无权查看该任务")
    return job_payload(job)


@router.post("/contract-reviews/{review_id}/pages/{page}/correct", response_model=ReviewResponse)
def correct_review_page(
    review_id: uuid.UUID,
    page: int,
    payload: PageCorrection,
    version: str | None = Header(default=None, alias="X-Review-Version"),
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = _edit_review(db, context.user, review_id, version)
    pages = [dict(item) for item in review.pages]
    if page < 1 or page > len(pages):
        raise HTTPException(404, "页码不存在")
    current = pages[page - 1]
    if current.get("amount_hints"):
        if not payload.amounts_reviewed or version is None:
            raise HTTPException(409, "请对照本页原图核对金额并提交当前版本")
        current.setdefault("ocr_text", current["text"])
        current["amounts_reviewed"] = True
    current.update({"text": payload.text, "needs_review": False, "corrected": True})
    rule_version = db.get(RuleVersion, review.rule_version_id) if review.rule_version_id else None
    if not rule_version:
        raise HTTPException(409, "审查尚未完成，不能修正")
    fields = extract_fields(pages)
    result = review_contract(pages, split_clauses(pages), fields, parse_rule_document(rule_version.yaml_text))
    review.pages = pages
    review.fields = fields
    review.findings = result["findings"]
    review.missing_terms = result["missing_terms"]
    review.revision_letter = result["revision_letter"]
    review.revision += 1
    review_agent.plan(review)
    review.confirmed_at = None
    review.confirmed_by_id = None
    invalidate_reconciliations(db, review.case_id)
    case = db.get(Case, review.case_id)
    if case:
        _resolve_notifications(db, case.owner_id, case.id, ("review_confirmed", "review_ready"))
    _audit(db, context.user, "修正识别文本", "contract_review", str(review.id), {"page": page, "revision": review.revision})
    db.commit()
    return review_payload(review)


@router.post("/contract-reviews/{review_id}/deposit-total", response_model=ReviewResponse)
def resolve_deposit_total(
    review_id: uuid.UUID,
    payload: DepositTotal,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Resolve several deposit candidates at once by summing the selected items."""
    review = _edit_review(db, context.user, review_id)
    if review.confirmed_at:
        raise HTTPException(409, "已确认的合同不能修改押金选择")
    plan = review_agent.public_plan(review) or {}
    if plan.get("status") == "unavailable" or plan.get("status") == "failed":
        raise HTTPException(409, "请先核对合同原文并保存修正")
    todo = next(
        (item for item in plan.get("todos", []) if item.get("id") == payload.todo_id and item.get("kind") == "resolve_deposit"),
        None,
    )
    if not todo:
        raise HTTPException(409, "押金候选已经变化，请刷新后再试")
    options = {item["id"]: item for item in todo.get("options", [])}
    unique_ids = list(dict.fromkeys(payload.option_ids))
    if any(option_id not in options for option_id in unique_ids):
        raise HTTPException(422, "押金候选无效，请刷新后再试")
    chosen = [options[option_id] for option_id in unique_ids]
    total = sum(int(item.get("amountFen", 0)) for item in chosen)
    if total <= 0:
        raise HTTPException(422, "所选押金合计必须大于 0")
    state = dict(review.agent_state or {})
    state["depositOverride"] = {
        "amountFen": total,
        "optionIds": unique_ids,
        "todoId": payload.todo_id,
        "refs": [ref for item in chosen for ref in item.get("refs", [])][:6],
    }
    review.agent_state = state
    review.fields = {
        **review.fields,
        "deposit": {
            "value": total / 100,
            "raw": " + ".join(
                str(ref.get("text", "")) for item in chosen for ref in item.get("refs", [])[:1]
            ),
        },
    }
    _audit(
        db,
        context.user,
        "合并多笔押金",
        "contract_review",
        str(review.id),
        {"option_ids": unique_ids, "amount_fen": total},
    )
    db.commit()
    return review_payload(review)


@router.post("/contract-reviews/{review_id}/confirm", response_model=ReviewResponse)
def confirm_review(
    review_id: uuid.UUID,
    version: str | None = Header(default=None, alias="X-Review-Version"),
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = _edit_review(db, context.user, review_id, version)
    plan = review_agent.public_plan(review)
    if plan and (plan["reason"] == "deposit_conflict" or plan["status"] in ("unavailable", "failed")):
        raise HTTPException(409, "请先核对押金候选或修正合同原文。")
    if any(item.get("needs_review") for item in review.pages):
        raise HTTPException(409, "仍有识别结果需要人工核对")
    review.confirmed_at = utcnow()
    review.confirmed_by_id = context.user.id
    review.error = None
    case = db.get(Case, review.case_id)
    if case:
        _resolve_notifications(db, case.owner_id, case.id, ("review_ready", "review_confirmed"))
        _notify(
            db,
            user_id=case.owner_id,
            case_id=case.id,
            kind="review_confirmed",
            message=f"合同审查结果（修订号 r{review.revision}）已确认，可以导出修订函或继续核对押金。",
            link_view="review",
            entity_kind="contract_review",
            entity_id=str(review.id),
        )
    _audit(db, context.user, "确认合同审查", "contract_review", str(review.id), {"revision": review.revision})
    db.commit()
    return review_payload(review)


@router.post("/contract-reviews/{review_id}/revision-letter")
def export_revision_letter(
    review_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    review = _edit_review(db, context.user, review_id)
    if not review.confirmed_at:
        raise HTTPException(409, "请先确认当前审查结果")
    case = db.get(Case, review.case_id)
    owner = db.get(User, case.owner_id) if case else context.user
    confirmed = review.confirmed_at
    day_text = materials.cn_date(confirmed)
    address = ""
    if case and isinstance(case.state, dict):
        address = str(case.state.get("address") or "")
    party_lines = (
        f"致：出租方\n承租人：{owner.display_name if owner else ''}\n"
        f"房屋：{address or (case.title if case else '')}\n确认日期：{day_text}"
    )
    missing_count = len(review.missing_terms)
    conclusion = f"本次审查共识别 {len(review.findings)} 处风险。"
    if missing_count:
        conclusion += f"另有 {missing_count} 项必备条款未能自动识别（待核对）。"
    conclusion += "以下修订建议按合同条款顺序排列，请结合已签署的合同原件核对。"
    pdf = render_pdf(
        "租赁合同修订函",
        [
            ("当事人与确认日期", party_lines),
            ("审查结论", conclusion),
            ("修订建议", review.revision_letter),
            (
                "说明",
                "标为“待核对”的必备条款仅表示系统未自动识别，请核对原文后再决定是否补充。",
            ),
            ("签署", f"承租人（签名）：________________\n日期：{day_text}"),
        ],
        f"LeaseGuard 修订函 · {case.title if case else ''} · 审查版本 r{review.revision} · {day_text}",
        cover={
            "eyebrow": "租赁合同修订函",
            "title": "租赁合同修订函",
            "case": f"房屋：{address or (case.title if case else '')}",
            "date": f"确认日期：{day_text}",
            "meta": f"共 {len(review.findings)} 处风险" + (f" · {missing_count} 项待核对" if missing_count else ""),
            "note": "本函由租客确认后导出。",
        },
    )
    filename = f"{materials.safe_filename(case.title if case else '案件')}_修订函_{confirmed.date().isoformat()}.pdf"
    file = _store_generated(db, context.user, pdf, filename, "application/pdf", case_id=review.case_id)
    _audit(db, context.user, "导出修订函", "contract_review", str(review.id))
    db.commit()
    return _file_view(file)


@router.get("/cases/{case_id}/agent/items", response_model=Plan)
def item_plan(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> Plan:
    return evidence_agent.view(db, _own_case(db, context.user, case_id))


@router.post("/cases/{case_id}/agent/items", response_model=Plan)
def item_action(
    case_id: uuid.UUID,
    payload: Command,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Plan:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    plan, changed = evidence_agent.apply(db, case, payload)
    if changed:
        _audit(db, context.user, "更新补证计划", "case", str(case.id),
               {"action": payload.action, "revision": plan.revision, "focusId": plan.focusId})
        if payload.action in {"bind", "check", "detach"}:
            linked = db.scalars(select(DepositClaim).where(
                DepositClaim.case_id == case.id, DepositClaim.evidence_item_id == uuid.UUID(payload.evidenceId)
            )).all()
            if linked:
                if payload.action == "detach":
                    for claim in linked:
                        claim.evidence_item_id = None
                invalidate_reconciliations(db, case.id)
            elif payload.action != "bind" or db.get(EvidenceItem, uuid.UUID(payload.evidenceId)).status == "archived":
                invalidate_materials(db, case.id)
        db.commit()
    return plan


@router.get("/cases/{case_id}/evidence")
def list_evidence(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _case_read(db, context.user, case_id)
    states = evidence_agent.admissions(db, case)
    items = db.scalars(select(EvidenceItem).where(EvidenceItem.case_id == case_id).order_by(EvidenceItem.created_at)).all()
    return {
        "checklist": CHECKLIST,
        "items": [
            {
                "id": str(item.id),
                "file_id": str(item.file_id),
                "file": _file_view(states[item.id].file),
                "admission": states[item.id].public(),
                "checklist_key": item.checklist_key,
                "captured_at": item.captured_at.isoformat(),
                "timestamp_kind": item.timestamp_kind,
                "status": item.status,
                "chain_hash": item.chain_hash,
                "archived_at": item.archived_at.isoformat() if item.archived_at else None,
            }
            for item in items if item.id in states
        ],
    }


@router.post("/cases/{case_id}/evidence", status_code=201)
def add_evidence(
    case_id: uuid.UUID,
    payload: EvidenceCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    file = db.get(StoredFile, payload.file_id)
    if not file or file.case_id != case.id or file.kind != "evidence":
        raise HTTPException(422, "请先上传本案的存证文件")
    if not storage.verify_file(file.storage_key, file.sha256):
        raise HTTPException(409, "文件完整性校验失败")
    previous = db.scalar(select(EvidenceItem).where(
        EvidenceItem.case_id == case.id, EvidenceItem.file_id == file.id,
        EvidenceItem.checklist_key != payload.checklist_key
    ))
    if previous:
        raise HTTPException(409, "同一文件不能改用其他材料类型重复登记")
    item = EvidenceItem(
        case_id=case.id,
        file_id=file.id,
        checklist_key=payload.checklist_key,
        captured_at=payload.captured_at,
        timestamp_kind="simulated",
    )
    db.add(item)
    db.flush()
    _audit(db, context.user, "暂存存证", "evidence", str(item.id))
    db.commit()
    return {"id": str(item.id), "status": item.status, "chain_hash": None}


@router.post("/evidence/{evidence_id}/archive", status_code=202)
def archive_evidence(
    evidence_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = db.get(EvidenceItem, evidence_id)
    if not item:
        raise HTTPException(404, "存证项不存在")
    _own_case(db, context.user, item.case_id)
    job = enqueue_job(
        db,
        kind="evidence_archive",
        requested_by_id=context.user.id,
        case_id=item.case_id,
        payload={"evidence_id": str(item.id)},
        idempotency_key=f"archive:{item.id}",
    )
    db.commit()
    return {"evidence_id": str(item.id), "job": job_payload(job)}


@router.delete("/cases/{case_id}/evidence")
def delete_evidence(
    case_id: uuid.UUID,
    payload: EvidenceDelete,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    requested_ids = list(dict.fromkeys(payload.evidence_ids))
    items = db.scalars(
        select(EvidenceItem)
        .where(EvidenceItem.case_id == case.id, EvidenceItem.id.in_(requested_ids))
        .with_for_update()
    ).all()
    if len(items) != len(requested_ids):
        raise HTTPException(404, "部分存证照片不存在或不属于当前案件")

    keys = [f"archive:{item.id}" for item in items]
    jobs = db.scalars(
        select(ProcessingJob).where(
            ProcessingJob.kind == "evidence_archive",
            ProcessingJob.idempotency_key.in_(keys),
            ProcessingJob.status.in_(("queued", "running")),
        )
    ).all()
    if any(job.status == "running" for job in jobs):
        raise HTTPException(409, "有照片正在归档，请稍后再删除")
    for job in jobs:
        job.status = "cancelled"
        job.stage = "cancelled"
        job.finished_at = utcnow()

    evidence_agent.on_delete(case, requested_ids)
    invalidated = any(item.status == "archived" for item in items)
    file_ids = {item.file_id for item in items}
    for item in items:
        db.delete(item)
    db.flush()

    storage_keys: set[str] = set()
    for file_id in file_ids:
        remaining = db.scalar(select(func.count(EvidenceItem.id)).where(EvidenceItem.file_id == file_id))
        if int(remaining or 0) > 0:
            continue
        stored = db.get(StoredFile, file_id)
        if stored and stored.kind == "evidence":
            storage_keys.add(stored.storage_key)
            db.delete(stored)
    db.flush()

    if invalidated:
        archived_items = db.scalars(
            select(EvidenceItem)
            .where(EvidenceItem.case_id == case.id, EvidenceItem.status == "archived")
            .order_by(EvidenceItem.archived_at, EvidenceItem.created_at)
        ).all()
        previous = "GENESIS"
        for archived_item in archived_items:
            stored = db.get(StoredFile, archived_item.file_id)
            if not stored:
                continue
            expected = hashlib.sha256(f"{previous}:{archived_item.id}:{stored.sha256}".encode()).hexdigest()
            archived_item.chain_hash = expected
            previous = expected
        invalidate_reconciliations(db, case.id)

    _audit(
        db,
        context.user,
        "删除存证照片",
        "case",
        str(case.id),
        {"evidence_ids": [str(item_id) for item_id in requested_ids]},
    )
    db.commit()

    if storage_keys:
        remaining_keys = set(
            db.scalars(select(StoredFile.storage_key).where(StoredFile.storage_key.in_(storage_keys))).all()
        )
        for key in storage_keys - remaining_keys:
            try:
                storage.delete_file(key)
            except OSError:
                pass

    return {"deleted_ids": [str(item_id) for item_id in requested_ids], "invalidated": invalidated}


@router.post("/cases/{case_id}/evidence/export")
def export_evidence(
    case_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _own_case(db, context.user, case_id)
    items = db.scalars(
        select(EvidenceItem).where(EvidenceItem.case_id == case.id, EvidenceItem.status == "archived").order_by(EvidenceItem.archived_at)
    ).all()
    if not items:
        raise HTTPException(409, "没有已归档的存证项")
    if any(item.checklist_key == "simulation" for item in items):
        raise HTTPException(409, "含模拟补证的实验案件不能导出存证包")
    manifest = []
    previous = "GENESIS"
    for item in items:
        file = db.get(StoredFile, item.file_id)
        if not file or not storage.verify_file(file.storage_key, file.sha256):
            raise HTTPException(409, "存证文件校验失败，导出已阻断")
        expected = hashlib.sha256(f"{previous}:{item.id}:{file.sha256}".encode()).hexdigest()
        if item.chain_hash != expected:
            raise HTTPException(409, "存证哈希链不一致，导出已阻断")
        previous = expected
        manifest.append(
            {
                "evidence_id": str(item.id),
                "checklist_key": item.checklist_key,
                "file_name": file.original_name,
                "sha256": file.sha256,
                "captured_at": item.captured_at.isoformat(),
                "timestamp_kind": item.timestamp_kind,
                "chain_hash": item.chain_hash,
            }
        )
    json_bytes = json.dumps({"case_id": str(case.id), "items": manifest}, ensure_ascii=False, indent=2).encode()
    hash_bytes = "\n".join(f"{item['sha256']}  {item['file_name']}" for item in manifest).encode()
    body = "\n".join(f"{index}. {item['file_name']} · {item['sha256']}" for index, item in enumerate(manifest, start=1))
    pdf_bytes = render_pdf(
        "入住存证包",
        [("证据清单", body), ("时间说明", "SHA-256 摘要与本地记录时间。")],
        f"LeaseGuard 存证包 {case.title} · 哈希链 {previous[:16]}",
        cover={
            "eyebrow": "入住存证包",
            "title": "入住存证清单",
            "case": f"案件：{case.title}",
            "date": f"导出日期：{materials.cn_date()}",
            "meta": f"已归档 {len(items)} 项",
            "note": "SHA-256 摘要与本地记录时间。",
        },
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("evidence-pack.pdf", pdf_bytes)
        archive.writestr("evidence-manifest.json", json_bytes)
        archive.writestr("evidence-sha256.txt", hash_bytes)
        for index, item in enumerate(items, start=1):
            file = db.get(StoredFile, item.file_id)
            if not file:
                continue
            safe_name = materials.safe_filename(file.original_name, 100)
            archive.writestr(f"originals/{index:02d}_{safe_name}", storage.read_bytes(file.storage_key))
        archive.writestr(
            "README.txt",
            "本存证包包含：存证清单 PDF、manifest JSON、SHA-256 清单以及 originals/ 下的存证原件。\n"
            "请解压后对照 evidence-sha256.txt 核验原件摘要。拍摄时间与哈希链为本地记录。\n",
        )
    outputs = [
        _store_generated(db, context.user, buffer.getvalue(), f"{materials.safe_filename(case.title)}_存证包（含原件）.zip", "application/zip", case_id=case.id),
        _store_generated(db, context.user, pdf_bytes, "evidence-pack.pdf", "application/pdf", case_id=case.id),
        _store_generated(db, context.user, json_bytes, "evidence-manifest.json", "application/json", case_id=case.id),
        _store_generated(db, context.user, hash_bytes, "evidence-sha256.txt", "text/plain", case_id=case.id),
    ]
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="evidence_exported",
        message="存证包（含原件 ZIP）已生成，可在页面下载。",
        link_view="evidence",
        entity_kind="case",
        entity_id=str(case.id),
    )
    _audit(db, context.user, "导出存证包", "case", str(case.id))
    db.commit()
    return {"files": [_file_view(item) for item in outputs]}


@router.get("/cases/{case_id}/claims")
def list_claims(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _case_read(db, context.user, case_id)
    claims = db.scalars(select(DepositClaim).where(DepositClaim.case_id == case_id).order_by(DepositClaim.created_at)).all()
    return [_claim_view(item) for item in claims]


def _claim_view(item: DepositClaim) -> dict[str, Any]:
    return {
        "id": str(item.id),
        "title": item.title,
        "amount": float(item.amount),
        "category": item.category,
        "description": item.description,
        "contract_basis": item.contract_basis,
        "evidence_item_id": str(item.evidence_item_id) if item.evidence_item_id else None,
        "created_at": item.created_at.isoformat(),
    }


@router.post("/cases/{case_id}/claims", status_code=201)
def create_claim(
    case_id: uuid.UUID,
    payload: ClaimCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    if payload.evidence_item_id:
        evidence_agent.require_allowed(evidence_agent.admissions(db, case), payload.evidence_item_id)
    claim = DepositClaim(case_id=case.id, **payload.model_dump())
    db.add(claim)
    db.flush()
    invalidate_reconciliations(db, case.id)
    _audit(db, context.user, "添加房东主张", "claim", str(claim.id))
    db.commit()
    return _claim_view(claim)


@router.put("/claims/{claim_id}/evidence")
def update_claim_evidence(
    claim_id: uuid.UUID,
    payload: ClaimEvidence,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case_id = db.scalar(select(DepositClaim.case_id).where(DepositClaim.id == claim_id))
    if not case_id:
        raise HTTPException(404, "主张不存在")
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    claim = db.get(DepositClaim, claim_id)
    if not claim or claim.evidence_item_id != payload.previous_evidence_item_id:
        raise HTTPException(409, "关联已变化，请刷新主张")
    evidence_agent.require_allowed(evidence_agent.admissions(db, case), payload.evidence_item_id, claim.id)
    if claim.evidence_item_id != payload.evidence_item_id:
        claim.evidence_item_id = payload.evidence_item_id
        invalidate_reconciliations(db, case_id)
        _audit(db, context.user, "更新主张存证", "claim", str(claim.id), payload.model_dump(mode="json"))
        db.commit()
    return _claim_view(claim)


@router.delete("/claims/{claim_id}", status_code=204)
def delete_claim(
    claim_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    claim = db.get(DepositClaim, claim_id)
    if not claim:
        raise HTTPException(404, "主张不存在")
    _own_case(db, context.user, claim.case_id)
    evidence_agent.drop_claim(evidence_agent.lock(db, claim.case_id), claim.id)
    invalidate_reconciliations(db, claim.case_id)
    db.delete(claim)
    db.commit()
    return Response(status_code=204)


@router.post("/cases/{case_id}/reconciliations", status_code=201)
def create_reconciliation(
    case_id: uuid.UUID,
    payload: ReconciliationCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    review = _latest_review(db, case_id)
    if review:
        if review.status != "completed" or not review.confirmed_at:
            raise HTTPException(409, "请先完成并确认最新的合同审查。")
        plan = review_agent.public_plan(review)
        if plan and (plan.get("depositFen") is None or
                     Decimal(str(payload.deposit_amount)) * 100 != plan["depositFen"]):
            raise HTTPException(409, "押金与已确认的合同不一致或缺失，请重新核对。")
    claims = db.scalars(select(DepositClaim).where(DepositClaim.case_id == case.id)).all()
    states = evidence_agent.admissions(db, case)
    assessed = []
    max_deduction = 0.0
    for claim in claims:
        evidence_agent.require_allowed(states, claim.evidence_item_id, claim.id)
        evidence_ok = claim.evidence_item_id is not None
        basis_ok = bool(claim.contract_basis and claim.contract_basis.strip())
        amount = float(claim.amount)
        if claim.category == "natural_wear":
            support, upper = "excluded", 0.0
        elif basis_ok and evidence_ok:
            support, upper = "supported", amount
        elif basis_ok or evidence_ok:
            support, upper = "partial", round(amount * 0.5, 2)
        else:
            support, upper = "insufficient", 0.0
        max_deduction += upper
        assessed.append(
            {
                "claim_id": str(claim.id),
                "title": claim.title,
                "amount": amount,
                "support": support,
                "contract_basis": claim.contract_basis,
                "evidence_item_id": str(claim.evidence_item_id) if claim.evidence_item_id else None,
                "deduction_low": 0.0,
                "deduction_high": upper,
            }
        )
    low_refund = max(0.0, round(payload.deposit_amount - max_deduction, 2))
    result = {
        "claims": assessed,
        "review_id": str(review.id) if review else None,
        "review_revision": review.revision if review else None,
        "total_claims": round(sum(float(item.amount) for item in claims), 2),
        "refund_low": low_refund,
        "refund_high": round(payload.deposit_amount, 2),
        "disputed_amount": payload.disputed_amount,
        "litigation": payload.litigation,
        "manual_handoff": payload.manual_handoff,
        "disclaimer": "支持程度只表示现有依据与证据是否齐全。",
    }
    case_rows = db.scalars(select(Reconciliation).where(Reconciliation.case_id == case.id)).all()
    revision = max((row.revision for row in case_rows), default=0) + 1
    for row in case_rows:
        if row.status in {"draft", "confirmed"}:
            row.status = "superseded"
    invalidate_materials(db, case.id)
    reconciliation = Reconciliation(
        case_id=case.id,
        revision=revision,
        deposit_amount=payload.deposit_amount,
        result=result,
        input_hash=_claim_hash(payload.deposit_amount, claims, states),
    )
    db.add(reconciliation)
    db.flush()
    triggers = []
    if payload.disputed_amount > 5000:
        triggers.append("amount_over_5000")
    if payload.litigation:
        triggers.append("litigation_or_arbitration")
    if payload.manual_handoff:
        triggers.append("tenant_request")
    for trigger in triggers:
        _create_handoff(db, case, context.user, trigger, {"reconciliation_id": str(reconciliation.id), **result})
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="reconciliation_ready",
        message=f"押金核算 v{revision} 已生成，请逐项核对并确认。",
        link_view="deposit",
        entity_kind="reconciliation",
        entity_id=str(reconciliation.id),
    )
    _audit(db, context.user, "生成押金核算", "reconciliation", str(reconciliation.id), {"revision": revision})
    db.commit()
    return reconciliation_payload(reconciliation)


def reconciliation_payload(row: Reconciliation) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "case_id": str(row.case_id),
        "revision": row.revision,
        "deposit_amount": float(row.deposit_amount),
        "status": row.status,
        "result": row.result,
        "input_hash": row.input_hash,
        "confirmed_at": row.confirmed_at.isoformat() if row.confirmed_at else None,
        "created_at": row.created_at.isoformat(),
    }


@router.get("/cases/{case_id}/reconciliations")
def list_reconciliations(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _case_read(db, context.user, case_id)
    rows = db.scalars(select(Reconciliation).where(Reconciliation.case_id == case_id).order_by(Reconciliation.revision.desc())).all()
    if not rows:
        return []
    states = evidence_agent.admissions(db, db.get(Case, case_id))
    result = []
    for row in rows:
        view = reconciliation_payload(row)
        if row.status in {"draft", "confirmed"} and not _valid_inputs(db, row, states):
            view.update(status="superseded", confirmed_at=None)
        result.append(view)
    return result


@router.post("/reconciliations/{reconciliation_id}/confirm")
def confirm_reconciliation(
    reconciliation_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(Reconciliation, reconciliation_id)
    if not row:
        raise HTTPException(404, "核算记录不存在")
    _own_case(db, context.user, row.case_id)
    case = evidence_agent.lock(db, row.case_id)
    db.refresh(row)
    latest = db.scalar(
        select(Reconciliation).where(Reconciliation.case_id == row.case_id).order_by(Reconciliation.revision.desc()).limit(1)
    )
    if latest.id != row.id or row.status != "draft":
        raise HTTPException(409, "只能确认最新且尚未失效的核算结果")
    if not _valid_inputs(db, row, evidence_agent.admissions(db, case)):
        raise HTTPException(409, "核算输入已变化，请重新核算")
    row.status = "confirmed"
    row.confirmed_at = utcnow()
    row.confirmed_by_id = context.user.id
    case = db.get(Case, row.case_id)
    if case:
        _resolve_notifications(db, case.owner_id, case.id, ("reconciliation_ready", "reconciliation_confirmed"))
        _notify(
            db,
            user_id=case.owner_id,
            case_id=case.id,
            kind="reconciliation_confirmed",
            message=f"押金核算 v{row.revision} 已确认，可以组装争议材料。",
            link_view="deposit",
            entity_kind="reconciliation",
            entity_id=str(row.id),
        )
    _audit(db, context.user, "确认押金核算", "reconciliation", str(row.id), {"revision": row.revision})
    db.commit()
    return reconciliation_payload(row)


@router.get("/handoffs")
def list_handoffs(
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    query = select(HandoffTask).order_by(HandoffTask.created_at.desc())
    if context.user.role == "tenant":
        query = query.join(Case, Case.id == HandoffTask.case_id).where(Case.owner_id == context.user.id)
    elif context.user.role == "counsel":
        query = (
            query.join(CaseAccess, CaseAccess.case_id == HandoffTask.case_id)
            .where(CaseAccess.user_id == context.user.id)
        )
    else:
        return []
    rows = db.scalars(query).all()
    return [_handoff_view(row) for row in rows]


def _handoff_view(row: HandoffTask) -> dict[str, Any]:
    snapshot = row.snapshot or {}
    return {
        "id": str(row.id),
        "case_id": str(row.case_id),
        "trigger": row.trigger,
        "status": row.status,
        "snapshot": snapshot,
        "request": snapshot.get("request") if isinstance(snapshot.get("request"), dict) else None,
        "assigned_to_id": str(row.assigned_to_id) if row.assigned_to_id else None,
        "opinion": row.opinion,
        "escalated_at": row.escalated_at.isoformat() if row.escalated_at else None,
        "created_at": row.created_at.isoformat(),
        "updated_at": row.updated_at.isoformat(),
    }


@router.post("/cases/{case_id}/handoffs", status_code=201)
def request_handoff(
    case_id: uuid.UUID,
    payload: HandoffCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = _own_case(db, context.user, case_id)
    latest_review = db.scalar(
        select(ContractReview).where(ContractReview.case_id == case.id).order_by(ContractReview.updated_at.desc()).limit(1)
    )
    latest_reconciliation = db.scalar(
        select(Reconciliation).where(Reconciliation.case_id == case.id).order_by(Reconciliation.revision.desc()).limit(1)
    )
    question = payload.question.strip()
    if payload.trigger == "tenant_request" and len(question) < 4:
        raise HTTPException(422, "请先填写想请顾问复核的问题（至少 4 个字）")
    snapshot = {
        "review": review_payload(latest_review) if latest_review else None,
        "reconciliation": reconciliation_payload(latest_reconciliation) if latest_reconciliation else None,
        "request": {
            "question": question,
            "focus": payload.focus.strip(),
            "contact": payload.contact.strip(),
            "preferred_time": payload.preferred_time.strip(),
        },
    }
    task = _create_handoff(db, case, context.user, payload.trigger, snapshot)
    if not task.snapshot.get("request"):
        task.snapshot = {**task.snapshot, "request": snapshot["request"]}
    counselors = db.scalars(select(User).where(User.role == "counsel", User.status == "active")).all()
    for counselor in counselors:
        _notify(
            db,
            user_id=counselor.id,
            case_id=case.id,
            kind="handoff_new",
            message=f"有新的租客人工复核申请等待接单：{question[:60]}",
            link_view="handoff",
            entity_kind="handoff",
            entity_id=str(task.id),
        )
    if not counselors:
        admins = db.scalars(select(User).where(User.role == "admin", User.status == "active")).all()
        for admin in admins:
            _notify(
                db,
                user_id=admin.id,
                case_id=case.id,
                kind="handoff_new",
                message="有新的租客人工复核申请，但当前没有可接单的顾问，请安排。",
                link_view="handoff",
                entity_kind="handoff",
                entity_id=str(task.id),
            )
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="handoff_requested",
        message="人工复核申请已提交，等待顾问接单。可在交接页查看状态或撤回。",
        link_view="handoff",
        entity_kind="handoff",
        entity_id=str(task.id),
    )
    db.commit()
    return _handoff_view(task)


@router.patch("/handoffs/{handoff_id}")
def update_handoff_request(
    handoff_id: uuid.UUID,
    payload: HandoffCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = db.get(HandoffTask, handoff_id)
    if not task:
        raise HTTPException(404, "交接任务不存在")
    _own_case(db, context.user, task.case_id)
    if task.status != "pending":
        raise HTTPException(409, "顾问已接单，不能再修改复核问题")
    question = payload.question.strip()
    if len(question) < 4:
        raise HTTPException(422, "请填写想请顾问复核的问题（至少 4 个字）")
    task.snapshot = {
        **(task.snapshot or {}),
        "request": {
            "question": question,
            "focus": payload.focus.strip(),
            "contact": payload.contact.strip(),
            "preferred_time": payload.preferred_time.strip(),
        },
    }
    _audit(db, context.user, "修改人工复核问题", "handoff", str(task.id))
    db.commit()
    return _handoff_view(task)


@router.post("/handoffs/{handoff_id}/accept")
def accept_handoff(
    handoff_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if context.user.role != "counsel":
        raise HTTPException(403, "只有法律顾问可以接单")
    task = db.get(HandoffTask, handoff_id)
    if not task:
        raise HTTPException(404, "交接任务不存在")
    _case_read(db, context.user, task.case_id)
    if task.status != "pending":
        raise HTTPException(409, "该交接任务当前不能接单")
    task.status = "accepted"
    task.assigned_to_id = context.user.id
    case = db.get(Case, task.case_id)
    if case:
        _resolve_notifications(db, case.owner_id, case.id, ("handoff_requested",))
        _notify(
            db,
            user_id=case.owner_id,
            case_id=case.id,
            kind="handoff_accepted",
            message=f"顾问 {context.user.display_name} 已接单，正在复核你提交的问题。",
            link_view="handoff",
            entity_kind="handoff",
            entity_id=str(task.id),
        )
    _audit(db, context.user, "接受人工交接", "handoff", str(task.id))
    db.commit()
    return _handoff_view(task)


@router.post("/handoffs/{handoff_id}/opinion")
def submit_handoff_opinion(
    handoff_id: uuid.UUID,
    payload: CounselOpinion,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = db.get(HandoffTask, handoff_id)
    if not task:
        raise HTTPException(404, "交接任务不存在")
    if task.status != "accepted" or task.assigned_to_id != context.user.id or context.user.role != "counsel":
        raise HTTPException(403, "只有接单顾问可以提交复核意见")
    task.opinion = {**payload.model_dump(), "submitted_at": utcnow().isoformat()}
    task.status = "opinion_returned"
    case = db.get(Case, task.case_id)
    _resolve_notifications(db, case.owner_id, case.id, ("handoff_accepted",))
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="handoff_opinion",
        message="顾问已返回复核意见，请决定是否采纳。",
        link_view="handoff",
        entity_kind="handoff",
        entity_id=str(task.id),
    )
    _audit(db, context.user, "提交复核意见", "handoff", str(task.id))
    db.commit()
    return _handoff_view(task)


@router.post("/handoffs/{handoff_id}/decision")
def decide_handoff(
    handoff_id: uuid.UUID,
    payload: HandoffDecision,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = db.get(HandoffTask, handoff_id)
    if not task:
        raise HTTPException(404, "交接任务不存在")
    _own_case(db, context.user, task.case_id)
    if task.status != "opinion_returned" or not task.opinion:
        raise HTTPException(409, "当前没有可以处理的顾问意见")
    task.status = payload.decision
    if payload.decision == "adopted":
        invalidate_materials(db, task.case_id)
    _audit(db, context.user, "处理顾问意见", "handoff", str(task.id), {"decision": payload.decision})
    db.commit()
    return _handoff_view(task)


@router.post("/handoffs/{handoff_id}/withdraw")
def withdraw_handoff(
    handoff_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = db.get(HandoffTask, handoff_id)
    if not task:
        raise HTTPException(404, "交接任务不存在")
    _own_case(db, context.user, task.case_id)
    if task.status != "pending":
        raise HTTPException(409, "顾问接单后不能撤回")
    task.status = "withdrawn"
    case = db.get(Case, task.case_id)
    if case:
        _resolve_notifications(db, case.owner_id, case.id, ("handoff_requested",))
        _notify(
            db,
            user_id=case.owner_id,
            case_id=case.id,
            kind="handoff_withdrawn",
            message="人工复核申请已撤回。",
            link_view="handoff",
            entity_kind="handoff",
            entity_id=str(task.id),
        )
    _audit(db, context.user, "撤回人工交接", "handoff", str(task.id))
    db.commit()
    return _handoff_view(task)


@router.get("/rule-versions")
def list_rules(
    context: AuthContext = Depends(require_roles("operator", "admin", csrf=False)),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    ensure_current_rule(db)
    db.commit()
    rows = db.scalars(select(RuleVersion).order_by(RuleVersion.created_at.desc())).all()
    return [_rule_view(row) for row in rows]


def _rule_view(row: RuleVersion) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "version": row.version,
        "city": row.city,
        "effective_date": row.effective_date,
        "status": row.status,
        "yaml_text": row.yaml_text,
        "change_note": row.change_note,
        "legal_basis": row.legal_basis,
        "regression_set": row.regression_set,
        "metrics": row.metrics,
        "regression_detail": row.regression_detail,
        "activated_at": row.activated_at.isoformat() if row.activated_at else None,
        "rolled_back_at": row.rolled_back_at.isoformat() if row.rolled_back_at else None,
    }


@router.post("/rule-versions", status_code=201)
def create_rule_version(
    payload: RuleCreate,
    context: AuthContext = Depends(require_roles("operator")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        document = parse_rule_document(payload.yaml_text)
    except RuleDocumentError as exc:
        raise HTTPException(422, str(exc)) from exc
    if document.get("city", payload.city) != payload.city:
        raise HTTPException(422, "YAML 中的城市与提交内容不一致")
    if str(document.get("effective_date", payload.effective_date)) != payload.effective_date:
        raise HTTPException(422, "YAML 中的生效日期与提交内容不一致")
    duplicate = db.scalar(
        select(RuleVersion).where(RuleVersion.version == document["version"], RuleVersion.city == payload.city)
    )
    if duplicate:
        raise HTTPException(409, "该城市已经存在同名规则版本")
    row = RuleVersion(
        version=document["version"],
        city=payload.city,
        effective_date=payload.effective_date,
        yaml_text=payload.yaml_text,
        change_note=payload.change_note,
        legal_basis=payload.legal_basis,
        regression_set=[sample.model_dump() for sample in payload.regression_set],
        created_by_id=context.user.id,
    )
    db.add(row)
    db.flush()
    _audit(db, context.user, "创建规则草稿", "rule_version", str(row.id), {"version": row.version})
    db.commit()
    return _rule_view(row)


@router.post("/rule-versions/{rule_id}/validate")
def validate_rule(
    rule_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("operator")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(RuleVersion, rule_id)
    if not row:
        raise HTTPException(404, "规则版本不存在")
    if row.status not in {"draft", "rejected"}:
        raise HTTPException(409, "当前状态不能重复校验")
    parse_rule_document(row.yaml_text)
    row.status = "validated"
    _audit(db, context.user, "校验规则结构", "rule_version", str(row.id))
    db.commit()
    return _rule_view(row)


@router.post("/rule-versions/{rule_id}/regression")
def run_rule_regression(
    rule_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("operator")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(RuleVersion, rule_id)
    if not row:
        raise HTTPException(404, "规则版本不存在")
    if row.status != "validated":
        raise HTTPException(409, "请先通过结构校验")
    evaluate_regression(row, db)
    _audit(db, context.user, "运行规则回归", "rule_version", str(row.id), row.metrics or {})
    db.commit()
    return _rule_view(row)


@router.post("/rule-versions/{rule_id}/gray")
def start_rule_gray(
    rule_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(RuleVersion, rule_id)
    if not row:
        raise HTTPException(404, "规则版本不存在")
    if row.status != "regression_passed":
        raise HTTPException(409, "只有通过回归的版本可以进入灰度")
    row.status = "gray"
    _audit(db, context.user, "启动规则灰度", "rule_version", str(row.id))
    db.commit()
    return _rule_view(row)


@router.post("/rule-versions/{rule_id}/release")
def release_rule(
    rule_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(RuleVersion, rule_id)
    if not row:
        raise HTTPException(404, "规则版本不存在")
    if row.status != "gray":
        raise HTTPException(409, "规则版本需要先完成灰度")
    current = db.scalars(
        select(RuleVersion).where(
            RuleVersion.city == row.city,
            RuleVersion.status == "released",
        )
    ).all()
    # 生效日期在未来时先保留当前已发布版本继续服务，等新版本生效日再切换；
    # 生效日期不晚于今天才立即让旧版本失效。
    if row.effective_date <= date.today().isoformat():
        for item in current:
            item.status = "superseded"
    row.status = "released"
    row.activated_at = utcnow()
    _audit(db, context.user, "正式发布规则", "rule_version", str(row.id), {"version": row.version})
    db.commit()
    return _rule_view(row)


@router.post("/rule-versions/{rule_id}/rollback")
def rollback_rule(
    rule_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(RuleVersion, rule_id)
    if not row:
        raise HTTPException(404, "规则版本不存在")
    if row.status not in {"gray", "released"}:
        raise HTTPException(409, "当前版本不能回滚")
    if row.version in {"v0.1-demo", CURRENT_VERSION}:
        raise HTTPException(409, "内置规则版本不能回滚，请发布新的版本")
    row.status = "rolled_back"
    row.rolled_back_at = utcnow()
    previous = db.scalar(
        select(RuleVersion)
        .where(RuleVersion.city == row.city, RuleVersion.status == "superseded", RuleVersion.id != row.id)
        .order_by(RuleVersion.activated_at.desc().nullslast())
        .limit(1)
    )
    if previous:
        previous.status = "released"
        previous.activated_at = utcnow()
    _audit(db, context.user, "回滚规则", "rule_version", str(row.id))
    db.commit()
    return _rule_view(row)


@router.post("/cases/{case_id}/materials", status_code=201)
def assemble_material(
    case_id: uuid.UUID,
    payload: MaterialCreate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _own_case(db, context.user, case_id)
    case = evidence_agent.lock(db, case_id)
    reconciliation = db.scalar(
        select(Reconciliation).where(Reconciliation.case_id == case.id, Reconciliation.status == "confirmed").order_by(Reconciliation.revision.desc()).limit(1)
    )
    if not reconciliation:
        raise HTTPException(409, "请先确认当前押金核算结果")
    states, manifest = _require_current_packet(db, case, reconciliation)
    previous_same_rows = db.scalars(
        select(DisputeMaterial)
        .where(DisputeMaterial.case_id == case.id, DisputeMaterial.channel == payload.channel)
        .order_by(DisputeMaterial.created_at.desc(), DisputeMaterial.id.desc())
    ).all()
    previous_any_rows = db.scalars(
        select(DisputeMaterial)
        .where(DisputeMaterial.case_id == case.id)
        .order_by(DisputeMaterial.created_at.desc(), DisputeMaterial.id.desc())
    ).all()
    source = previous_same_rows[0] if previous_same_rows else (previous_any_rows[0] if previous_any_rows else None)
    # Merge the newest non-empty value for each field across previous materials.
    # This also recovers content that an older reassembly had dropped, while a
    # newer deliberate edit still wins.
    inherited_fields: dict[str, str] = {}
    for rows in (previous_same_rows, previous_any_rows):
        for row in rows:
            fields = row.content.get("fields") if isinstance(row.content.get("fields"), dict) else {}
            for key, value in fields.items():
                if isinstance(value, str) and value.strip() and key not in inherited_fields:
                    inherited_fields[key] = value
    inherited_events: list[dict[str, Any]] = []
    for rows in (previous_same_rows, previous_any_rows):
        for row in rows:
            events = row.content.get("manual_events")
            if isinstance(events, list) and events:
                inherited_events = events
                break
        if inherited_events:
            break
    content = materials.build_content(
        db, case, payload.channel, reconciliation, states, manifest,
        fields=inherited_fields or None,
        manual_events=inherited_events or None,
        owner=context.user,
    )
    if source:
        content["inherited"] = {
            "from_material_id": str(source.id),
            "same_channel": source.channel == payload.channel,
            "fields": [key for key, value in inherited_fields.items() if value.strip()],
            "events": len(inherited_events),
        }
    # A new draft for the same channel replaces earlier active versions.
    active_same = db.scalars(
        select(DisputeMaterial).where(
            DisputeMaterial.case_id == case.id,
            DisputeMaterial.channel == payload.channel,
            DisputeMaterial.status.in_(("draft", "confirmed")),
        )
    ).all()
    for row in active_same:
        row.status = "invalidated"
    if active_same:
        _resolve_notifications(db, case.owner_id, case.id, ("material_confirmed", "material_exported"))
    material = DisputeMaterial(
        case_id=case.id,
        reconciliation_id=reconciliation.id,
        channel=payload.channel,
        content=content,
    )
    db.add(material)
    db.flush()
    _audit(db, context.user, "组装争议材料", "material", str(material.id), {"channel": payload.channel})
    db.commit()
    return _material_view(material)


def _material_view(row: DisputeMaterial) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "case_id": str(row.case_id),
        "reconciliation_id": str(row.reconciliation_id),
        "channel": row.channel,
        "status": row.status,
        "content": row.content,
        "confirmed_at": row.confirmed_at.isoformat() if row.confirmed_at else None,
        "exported_file_id": str(row.exported_file_id) if row.exported_file_id else None,
        "created_at": row.created_at.isoformat(),
    }


def _derived_content(db: Session, row: DisputeMaterial, *, persist: bool = False) -> dict[str, Any]:
    """Rebuild structured content for materials assembled before the upgrade."""
    case = db.get(Case, row.case_id)
    reconciliation = db.get(Reconciliation, row.reconciliation_id)
    if not case or not reconciliation:
        return row.content
    states = evidence_agent.admissions(db, case)
    manifest = row.content.get("evidence_manifest")
    if manifest is None:
        manifest = evidence_agent.snapshot(states)
    content = materials.build_content(
        db,
        case,
        row.channel,
        reconciliation,
        states,
        manifest,
        fields=row.content.get("fields") if isinstance(row.content.get("fields"), dict) else None,
        manual_events=row.content.get("manual_events") if isinstance(row.content.get("manual_events"), list) else None,
        owner=db.get(User, case.owner_id),
    )
    if persist:
        row.content = content
    return content


def _enriched_material_view(db: Session, row: DisputeMaterial) -> dict[str, Any]:
    view = _material_view(row)
    if row.content.get("version") != 4:
        view["content"] = _derived_content(db, row)
    return view


@router.get("/cases/{case_id}/materials")
def list_materials(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _case_read(db, context.user, case_id)
    rows = db.scalars(select(DisputeMaterial).where(DisputeMaterial.case_id == case_id).order_by(DisputeMaterial.created_at.desc())).all()
    if not rows:
        return []
    states = evidence_agent.admissions(db, db.get(Case, case_id))
    manifest = evidence_agent.snapshot(states)
    result = []
    for row in rows:
        view = _enriched_material_view(db, row)
        if row.status in {"draft", "confirmed"}:
            recon = db.get(Reconciliation, row.reconciliation_id)
            if (row.content.get("evidence_manifest") != manifest or not recon
                    or recon.status != "confirmed" or not _valid_inputs(db, recon, states)):
                view.update(status="invalidated", confirmed_at=None)
        result.append(view)
    return result


@router.patch("/materials/{material_id}")
def update_material(
    material_id: uuid.UUID,
    payload: MaterialUpdate,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    material = db.get(DisputeMaterial, material_id)
    if not material:
        raise HTTPException(404, "材料不存在")
    _own_case(db, context.user, material.case_id)
    case = evidence_agent.lock(db, material.case_id)
    db.refresh(material)
    if material.status == "invalidated":
        raise HTTPException(409, "材料已失效，请重新组装后再编辑")
    reconciliation = db.get(Reconciliation, material.reconciliation_id)
    if not reconciliation or reconciliation.status != "confirmed":
        raise HTTPException(409, "核算结果已经变化，请重新组装材料")
    states, manifest = _require_current_packet(db, case, reconciliation, material)
    content = material.content if material.content.get("version") == 4 else _derived_content(db, material)
    fields = dict(content.get("fields") or {})
    if payload.fields is not None:
        allowed = {"applicant", "contact", "respondent", "address", "lease_term", "move_out_date", "facts", "requests"}
        for key, value in payload.fields.items():
            if key not in allowed:
                continue
            if len(value) > 8000:
                raise HTTPException(422, "补充内容过长，请精简后再保存")
            fields[key] = value
    events = content.get("manual_events") or []
    if payload.events is not None:
        events = [item.model_dump() for item in payload.events]
    content = materials.build_content(
        db,
        case,
        material.channel,
        reconciliation,
        states,
        manifest,
        fields=fields,
        manual_events=events,
        owner=db.get(User, case.owner_id),
    )
    material.content = content
    if material.status == "confirmed":
        material.status = "draft"
        material.confirmed_at = None
        material.confirmed_by_id = None
        _resolve_notifications(db, case.owner_id, case.id, ("material_confirmed", "material_exported"))
    _audit(db, context.user, "编辑争议材料", "material", str(material.id))
    db.commit()
    return _enriched_material_view(db, material)


@router.post("/materials/{material_id}/confirm")
def confirm_material(
    material_id: uuid.UUID,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    material = db.get(DisputeMaterial, material_id)
    if not material:
        raise HTTPException(404, "材料不存在")
    _own_case(db, context.user, material.case_id)
    case = evidence_agent.lock(db, material.case_id)
    db.refresh(material)
    reconciliation = db.get(Reconciliation, material.reconciliation_id)
    if not reconciliation or reconciliation.status != "confirmed":
        raise HTTPException(409, "核算结果已经变化，请重新组装材料")
    if material.status != "draft":
        raise HTTPException(409, "该材料当前不能确认")
    states, manifest = _require_current_packet(db, case, reconciliation, material)
    content = materials.build_content(
        db,
        case,
        material.channel,
        reconciliation,
        states,
        manifest,
        fields=material.content.get("fields") if isinstance(material.content.get("fields"), dict) else None,
        manual_events=material.content.get("manual_events") if isinstance(material.content.get("manual_events"), list) else None,
        owner=db.get(User, case.owner_id),
    )
    missing = materials.missing_requirements(content["requirement_status"])
    if missing:
        raise HTTPException(409, "材料尚缺：" + "、".join(missing) + "。请先补齐后再确认。")
    material.content = content
    material.status = "confirmed"
    material.confirmed_at = utcnow()
    material.confirmed_by_id = context.user.id
    _resolve_notifications(db, case.owner_id, case.id, ("material_confirmed", "material_exported"))
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="material_confirmed",
        message=f"争议材料（{materials.CHANNEL_NAMES.get(material.channel, material.channel)}，核算 v{reconciliation.revision}）已确认，可以导出 PDF。",
        link_view="dispute",
        entity_kind="dispute_material",
        entity_id=str(material.id),
    )
    _audit(db, context.user, "确认争议材料", "material", str(material.id))
    db.commit()
    return _material_view(material)


@router.post("/materials/{material_id}/export")
def export_material(
    material_id: uuid.UUID,
    payload: MaterialExport | None = None,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    material = db.get(DisputeMaterial, material_id)
    if not material:
        raise HTTPException(404, "材料不存在")
    _own_case(db, context.user, material.case_id)
    case = evidence_agent.lock(db, material.case_id)
    db.refresh(material)
    reconciliation = db.get(Reconciliation, material.reconciliation_id)
    if material.status != "confirmed" or not reconciliation or reconciliation.status != "confirmed":
        raise HTTPException(409, "只能导出当前有效且已确认的材料")
    _require_current_packet(db, case, reconciliation, material)
    content = material.content if material.content.get("version") == 4 else _derived_content(db, material)
    draft = content.get("draft") or ""
    appendix = content.get("appendix") or ""
    include_appendix = bool(payload and payload.include_appendix)
    title = content.get("title") or f"{material.channel} 争议材料"
    sections: list[tuple[str, str]] = [("", draft)]
    if include_appendix and appendix:
        sections.append(("", appendix))
    channel_short = {"12315": "12315投诉材料", "mediation": "人民调解申请书", "small-claims": "小额诉讼起诉状草稿"}.get(material.channel, "争议材料")
    edition = "完整版" if include_appendix else "正文版"
    pdf = render_pdf(
        title,
        sections,
        f"LeaseGuard 版本水印 · 材料 {material.id} · 核算 r{reconciliation.revision} · {materials.cn_date()}",
        cover={
            "eyebrow": f"{materials.CHANNEL_NAMES.get(material.channel, material.channel)} · 争议材料",
            "title": title,
            "case": f"案件：{case.title}",
            "date": f"日期：{materials.cn_date()}",
            "meta": f"核算版本 v{reconciliation.revision} · {edition}",
            "note": "本文件由租客核对后导出。",
        },
    )
    filename = f"{materials.safe_filename(case.title)}_争议材料_{channel_short}_{edition}_{materials.cn_date().replace('年','-').replace('月','-').replace('日','')}.pdf"
    stored = _store_generated(db, context.user, pdf, filename, "application/pdf", case_id=material.case_id)
    material.exported_file_id = stored.id
    if material.content.get("version") != 4:
        material.content = content
    _resolve_notifications(db, case.owner_id, case.id, ("material_exported",))
    _notify(
        db,
        user_id=case.owner_id,
        case_id=case.id,
        kind="material_exported",
        message=f"争议材料 PDF（{edition}，核算 v{reconciliation.revision}）已生成。",
        link_view="dispute",
        entity_kind="dispute_material",
        entity_id=str(material.id),
    )
    _audit(db, context.user, "导出争议材料", "material", str(material.id))
    db.commit()
    return _file_view(stored)


def _notification_still_current(db: Session, row: Notification) -> bool:
    """Check the entity behind a notification, including legacy rows without ids."""
    kind = row.kind
    entity_id = row.entity_id
    if entity_id and row.entity_kind == "contract_review":
        try:
            review = db.get(ContractReview, uuid.UUID(entity_id))
        except ValueError:
            return False
        if not review:
            return False
        latest = _latest_review(db, review.case_id)
        if kind == "review_ready":
            return review.status == "completed" and review.confirmed_at is None and latest is not None and latest.id == review.id
        if kind == "review_confirmed":
            return review.confirmed_at is not None and latest is not None and latest.id == review.id
    if entity_id and row.entity_kind == "reconciliation":
        try:
            reconciliation = db.get(Reconciliation, uuid.UUID(entity_id))
        except ValueError:
            return False
        if not reconciliation:
            return False
        latest = db.scalar(
            select(Reconciliation).where(Reconciliation.case_id == reconciliation.case_id).order_by(Reconciliation.revision.desc()).limit(1)
        )
        if kind == "reconciliation_ready":
            return reconciliation.status == "draft" and latest is not None and latest.id == reconciliation.id
        if kind == "reconciliation_confirmed":
            return reconciliation.status == "confirmed" and latest is not None and latest.id == reconciliation.id
    if entity_id and row.entity_kind == "dispute_material":
        try:
            material = db.get(DisputeMaterial, uuid.UUID(entity_id))
        except ValueError:
            return False
        if not material:
            return False
        if kind == "material_confirmed":
            return material.status == "confirmed"
        if kind == "material_exported":
            return material.status == "confirmed" and material.exported_file_id is not None
    if entity_id and row.entity_kind == "handoff":
        try:
            task = db.get(HandoffTask, uuid.UUID(entity_id))
        except ValueError:
            return False
        if not task:
            return False
        if kind == "handoff_new":
            return task.status == "pending"
        if kind in ("handoff_requested", "handoff_accepted", "handoff_opinion"):
            return task.status in ("pending", "accepted", "opinion_returned")
    # Legacy notifications created before entity ids existed.
    if row.case_id and not entity_id:
        if kind == "material_confirmed":
            return db.scalar(
                select(DisputeMaterial.id).where(DisputeMaterial.case_id == row.case_id, DisputeMaterial.status == "confirmed").limit(1)
            ) is not None
        if kind == "material_exported":
            return db.scalar(
                select(DisputeMaterial.id).where(
                    DisputeMaterial.case_id == row.case_id,
                    DisputeMaterial.status == "confirmed",
                    DisputeMaterial.exported_file_id.is_not(None),
                ).limit(1)
            ) is not None
        if kind == "reconciliation_confirmed":
            latest = db.scalar(
                select(Reconciliation).where(Reconciliation.case_id == row.case_id).order_by(Reconciliation.revision.desc()).limit(1)
            )
            return bool(latest and latest.status == "confirmed")
        if kind == "reconciliation_ready":
            latest = db.scalar(
                select(Reconciliation).where(Reconciliation.case_id == row.case_id).order_by(Reconciliation.revision.desc()).limit(1)
            )
            return bool(latest and latest.status == "draft")
        if kind == "review_confirmed":
            latest = _latest_review(db, row.case_id)
            return bool(latest and latest.confirmed_at)
        if kind == "review_ready":
            latest = _latest_review(db, row.case_id)
            return bool(latest and latest.status == "completed" and not latest.confirmed_at)
    return True


@router.get("/notifications")
def list_notifications(
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(Notification).where(Notification.user_id == context.user.id).order_by(Notification.created_at.desc()).limit(100)
    ).all()
    changed = False
    for row in rows:
        if row.dismissed_at is None and not _notification_still_current(db, row):
            row.dismissed_at = utcnow()
            row.read_at = row.read_at or utcnow()
            changed = True
    # Legacy rows have no entity id; keep only the newest notice of each kind
    # per case so old versions collapse into history.
    collapse_kinds = {
        "review_ready", "review_confirmed", "reconciliation_ready",
        "reconciliation_confirmed", "material_confirmed", "material_exported",
    }
    seen: set[tuple[str | None, str]] = set()
    for row in rows:
        if row.dismissed_at is not None or row.kind not in collapse_kinds:
            continue
        key = (str(row.case_id) if row.case_id else None, row.kind)
        if key in seen:
            row.dismissed_at = utcnow()
            row.read_at = row.read_at or utcnow()
            changed = True
        else:
            seen.add(key)
    if changed:
        db.commit()
    return [
        {
            "id": str(row.id),
            "case_id": str(row.case_id) if row.case_id else None,
            "kind": row.kind,
            "message": row.message,
            "link_view": row.link_view,
            "read_at": row.read_at.isoformat() if row.read_at else None,
            "dismissed_at": row.dismissed_at.isoformat() if row.dismissed_at else None,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.patch("/notifications/{notification_id}")
def update_notification(
    notification_id: uuid.UUID,
    payload: NotificationPatch,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(Notification, notification_id)
    if not row or row.user_id != context.user.id:
        raise HTTPException(404, "通知不存在")
    if payload.read is True and row.read_at is None:
        row.read_at = utcnow()
    if payload.read is False:
        row.read_at = None
    if payload.dismissed is True:
        row.dismissed_at = utcnow()
        row.read_at = row.read_at or utcnow()
    if payload.dismissed is False:
        row.dismissed_at = None
    db.commit()
    return {
        "id": str(row.id),
        "case_id": str(row.case_id) if row.case_id else None,
        "kind": row.kind,
        "message": row.message,
        "link_view": row.link_view,
        "read_at": row.read_at.isoformat() if row.read_at else None,
        "dismissed_at": row.dismissed_at.isoformat() if row.dismissed_at else None,
        "created_at": row.created_at.isoformat(),
    }


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = db.scalars(
        select(Notification).where(
            Notification.user_id == context.user.id,
            Notification.read_at.is_(None),
            Notification.dismissed_at.is_(None),
        )
    ).all()
    now = utcnow()
    for row in rows:
        row.read_at = now
    db.commit()
    return {"marked": len(rows)}


def _json_default(value: Any) -> str:
    return value.isoformat() if isinstance(value, datetime) else str(value)


@router.post("/me/export")
def request_data_export(
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    cases = db.scalars(select(Case).where(Case.owner_id == context.user.id)).all()
    case_ids = [case.id for case in cases]
    evidence_rows = db.scalars(
        select(EvidenceItem).where(EvidenceItem.case_id.in_(case_ids))
    ).all() if case_ids else []
    handoff_rows = db.scalars(
        select(HandoffTask).join(Case, Case.id == HandoffTask.case_id).where(Case.owner_id == context.user.id)
    ).all()
    material_rows = db.scalars(
        select(DisputeMaterial).where(DisputeMaterial.case_id.in_(case_ids))
    ).all() if case_ids else []
    audit_rows = db.scalars(
        select(AuditEvent).where(AuditEvent.actor_user_id == context.user.id).order_by(AuditEvent.created_at)
    ).all()
    payload = {
        "account": {
            "id": str(context.user.id),
            "phone": context.user.phone,
            "display_name": context.user.display_name,
            "role": context.user.role,
        },
        "exported_at": utcnow().isoformat(),
        "cases": [
            {
                "id": str(case.id),
                "title": case.title,
                "state": case.state,
                "created_at": case.created_at,
            }
            for case in cases
        ],
        "contract_reviews": [review_payload(row) for row in db.scalars(select(ContractReview).where(ContractReview.case_id.in_(case_ids))).all()] if case_ids else [],
        "claims": [_claim_view(row) for row in db.scalars(select(DepositClaim).where(DepositClaim.case_id.in_(case_ids))).all()] if case_ids else [],
        "reconciliations": [reconciliation_payload(row) for row in db.scalars(select(Reconciliation).where(Reconciliation.case_id.in_(case_ids))).all()] if case_ids else [],
        "evidence": [
            {
                "id": str(row.id),
                "file_id": str(row.file_id),
                "checklist_key": row.checklist_key,
                "captured_at": row.captured_at,
                "timestamp_kind": row.timestamp_kind,
                "status": row.status,
                "chain_hash": row.chain_hash,
            }
            for row in evidence_rows
        ],
        "handoffs": [_handoff_view(row) for row in handoff_rows],
        "materials": [_material_view(row) for row in material_rows],
        "audit": [
            {
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "detail": row.detail,
                "created_at": row.created_at,
            }
            for row in audit_rows
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default).encode()
    stored = _store_generated(db, context.user, encoded, "leaseguard-personal-data.json", "application/json", case_id=None)
    request = DataRequest(user_id=context.user.id, kind="export", status="completed", result_file_id=stored.id, completed_at=utcnow())
    db.add(request)
    _notify(
        db,
        user_id=context.user.id,
        case_id=None,
        kind="data_exported",
        message="个人数据 JSON 已生成。",
        link_view="authority",
    )
    _audit(db, context.user, "导出个人数据", "user", str(context.user.id))
    db.commit()
    return {"request_id": str(request.id), "file": _file_view(stored)}


@router.get("/me/deletion-preview")
def deletion_preview(
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if context.user.role != "tenant":
        raise HTTPException(403, "当前原型只开放租客自助删除")
    cases = db.scalars(select(Case).where(Case.owner_id == context.user.id)).all()
    case_ids = [case.id for case in cases]
    def count(model, column):
        query = select(func.count(model.id)).where(column.in_(case_ids)) if case_ids else select(func.count(model.id)).where(column.is_(None))
        return int(db.scalar(query) or 0)
    files = int(db.scalar(select(func.count(StoredFile.id)).where(
        (StoredFile.uploaded_by_id == context.user.id) | (StoredFile.case_id.in_(case_ids))
    )) or 0) if case_ids else int(db.scalar(select(func.count(StoredFile.id)).where(StoredFile.uploaded_by_id == context.user.id)) or 0)
    audit_rows = int(db.scalar(select(func.count(AuditEvent.id)).where(AuditEvent.actor_user_id == context.user.id)) or 0)
    return {
        "cases": len(cases),
        "files": files,
        "evidence": count(EvidenceItem, EvidenceItem.case_id),
        "reconciliations": count(Reconciliation, Reconciliation.case_id),
        "materials": count(DisputeMaterial, DisputeMaterial.case_id),
        "handoffs": count(HandoffTask, HandoffTask.case_id),
        "audit_events": audit_rows,
        "audit_retained": "删除后仅保留最小审计事件（匿名化，不再关联到你的身份）。",
        "reminder": "删除不可恢复。建议先导出个人数据，并下载仍需保留的合同、存证和争议材料。",
    }


@router.post("/me/deletion", status_code=202)
def request_data_deletion(
    payload: DeletionConfirm,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if context.user.role != "tenant":
        raise HTTPException(403, "当前原型只开放租客自助删除")
    if not verify_password(payload.password, context.user.password_hash):
        raise HTTPException(403, "密码不正确，无法删除个人数据")
    cases = db.scalars(select(Case).where(Case.owner_id == context.user.id)).all()
    storage_keys = set()
    files = db.scalars(
        select(StoredFile).where(
            (StoredFile.uploaded_by_id == context.user.id)
            | (StoredFile.case_id.in_([case.id for case in cases]))
        )
    ).all() if cases else db.scalars(select(StoredFile).where(StoredFile.uploaded_by_id == context.user.id)).all()
    storage_keys.update(file.storage_key for file in files)
    for file in files:
        db.delete(file)
    db.flush()
    for case in cases:
        db.delete(case)
    db.flush()
    remaining_keys = (
        set(db.scalars(select(StoredFile.storage_key).where(StoredFile.storage_key.in_(storage_keys))).all())
        if storage_keys
        else set()
    )
    audit_rows = db.scalars(select(AuditEvent).where(AuditEvent.actor_user_id == context.user.id)).all()
    for row in audit_rows:
        row.actor_user_id = None
    for session in db.scalars(select(UserSession).where(UserSession.user_id == context.user.id)).all():
        db.delete(session)
    for consent in db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == context.user.id)).all():
        db.delete(consent)
    for notification in db.scalars(select(Notification).where(Notification.user_id == context.user.id)).all():
        db.delete(notification)
    request = DataRequest(user_id=None, kind="deletion", status="completed", completed_at=utcnow())
    db.add(request)
    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=None,
            actor_role="system",
            action="完成个人数据删除",
            resource_type="data_request",
            resource_id=str(request.id),
            detail={"deleted_cases": len(cases)},
        )
    )
    context.user.phone = None
    context.user.username = None
    context.user.display_name = "已删除用户"
    context.user.password_hash = None
    context.user.status = "disabled"
    db.commit()
    for key in storage_keys - remaining_keys:
        try:
            storage.delete_file(key)
        except OSError:
            pass
    return {"request_id": str(request.id), "status": "completed", "deleted_cases": len(cases)}
