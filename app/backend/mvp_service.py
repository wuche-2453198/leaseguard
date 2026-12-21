from __future__ import annotations

import hashlib
import time
import uuid
from datetime import timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import evidence_agent, review_agent, storage
from .documents import extract_fields, extract_pages, split_clauses
from .models import (
    Case,
    ContractReview,
    DisputeMaterial,
    EvidenceItem,
    HandoffTask,
    Notification,
    ProcessingJob,
    Reconciliation,
    StoredFile,
    User,
)
from .rules import applicable_rule, parse_rule_document, review_contract
from .security import utcnow


def enqueue_job(
    db: Session,
    *,
    kind: str,
    requested_by_id: uuid.UUID,
    payload: dict[str, Any],
    case_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
) -> ProcessingJob:
    if idempotency_key:
        existing = db.scalar(
            select(ProcessingJob).where(ProcessingJob.idempotency_key == idempotency_key)
        )
        if existing:
            return existing
    job = ProcessingJob(
        kind=kind,
        requested_by_id=requested_by_id,
        case_id=case_id,
        payload=payload,
        idempotency_key=idempotency_key,
    )
    db.add(job)
    db.flush()
    return job


def job_payload(job: ProcessingJob) -> dict[str, Any]:
    return {
        "id": str(job.id),
        "kind": job.kind,
        "status": job.status,
        "stage": job.stage,
        "progress": job.progress,
        "result": job.result,
        "error": job.error,
        "attempts": job.attempts,
        "created_at": job.created_at.isoformat(),
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }


def invalidate_materials(db: Session, case_id: uuid.UUID) -> None:
    materials = db.scalars(
        select(DisputeMaterial).where(
            DisputeMaterial.case_id == case_id,
            DisputeMaterial.status.in_(("draft", "confirmed")),
        )
    ).all()
    for material in materials:
        material.status = "invalidated"


def invalidate_reconciliations(db: Session, case_id: uuid.UUID) -> None:
    rows = db.scalars(
        select(Reconciliation).where(
            Reconciliation.case_id == case_id,
            Reconciliation.status.in_(("draft", "confirmed")),
        )
    ).all()
    for row in rows:
        row.status = "superseded"
    invalidate_materials(db, case_id)


def _run_contract_review(db: Session, job: ProcessingJob) -> dict[str, Any]:
    review_id = uuid.UUID(str(job.payload["review_id"]))
    review = db.get(ContractReview, review_id)
    if not review:
        raise ValueError("审查记录不存在")
    file = db.get(StoredFile, review.file_id)
    if not file:
        raise ValueError("合同文件不存在")
    job.stage = "extract"
    job.progress = 15
    db.commit()
    data = storage.read_bytes(file.storage_key)
    pages = extract_pages(data, file.media_type, file.original_name)
    if len(pages) > 20:
        raise ValueError("合同超过 20 页，请拆分后重新上传")
    file.page_count = len(pages)
    review.pages = pages
    job.stage = "extract_fields"
    job.progress = 40
    db.commit()
    fields = extract_fields(pages)
    clauses = split_clauses(pages)
    job.stage = "rule_match"
    job.progress = 70
    db.commit()
    rule_version = applicable_rule(db, "上海")
    rule_document = parse_rule_document(rule_version.yaml_text)
    result = review_contract(pages, clauses, fields, rule_document)
    review.rule_version_id = rule_version.id
    review.findings = result["findings"]
    review.missing_terms = result["missing_terms"]
    review.revision_letter = result["revision_letter"]
    review.fields = fields
    review_agent.plan(review)
    review.status = "completed"
    owner = db.get(User, review.confirmed_by_id or db.get(Case, review.case_id).owner_id)
    db.add(
        Notification(
            user_id=owner.id,
            case_id=review.case_id,
            kind="review_ready",
            message="合同已在本地解析，请核对脱敏预览并选择是否授权模型审查。",
        )
    )
    if any(page["needs_review"] for page in pages) and any(
        item["risk_level"] == "high" for item in result["findings"]
    ):
        existing = db.scalar(
            select(HandoffTask.id).where(
                HandoffTask.case_id == review.case_id,
                HandoffTask.status.in_(("pending", "accepted", "opinion_returned")),
            )
        )
        if not existing:
            db.add(
                HandoffTask(
                    case_id=review.case_id,
                    opened_by_id=owner.id,
                    trigger="low_confidence_high_risk",
                    snapshot={
                        "review_id": str(review.id),
                        "needs_review_pages": [page["page"] for page in pages if page["needs_review"]],
                        "rule_version": result["rule_version"],
                    },
                )
            )
    result_payload = {
        "review_id": str(review.id),
        "rule_version": result["rule_version"],
        "finding_count": len(result["findings"]),
        "missing_count": len(result["missing_terms"]),
        "needs_review_pages": [page["page"] for page in pages if page["needs_review"]],
        "disclaimer": result["disclaimer"],
    }
    job.result = result_payload
    job.stage = "completed"
    job.progress = 100
    return result_payload


def _run_evidence_archive(db: Session, job: ProcessingJob) -> dict[str, Any]:
    case = evidence_agent.lock(db, job.case_id)
    item = db.get(EvidenceItem, uuid.UUID(str(job.payload["evidence_id"])), populate_existing=True)
    if not item or not case or item.case_id != case.id:
        raise ValueError("存证项不存在")
    file = db.get(StoredFile, item.file_id)
    if not file or not storage.verify_file(file.storage_key, file.sha256):
        raise ValueError("文件完整性校验失败，已停止归档")
    if item.status == "archived":
        return {"evidence_id": str(item.id), "status": "archived", "chain_hash": item.chain_hash}
    previous = db.scalar(
        select(EvidenceItem)
        .where(
            EvidenceItem.case_id == item.case_id,
            EvidenceItem.status == "archived",
            EvidenceItem.id != item.id,
        )
        .order_by(EvidenceItem.archived_at.desc(), EvidenceItem.created_at.desc())
        .limit(1)
    )
    material = f"{previous.chain_hash if previous else 'GENESIS'}:{item.id}:{file.sha256}"
    item.chain_hash = hashlib.sha256(material.encode()).hexdigest()
    item.status = "archived"
    item.archived_at = utcnow()
    evidence_agent.on_archive(case, item)
    invalidate_reconciliations(db, item.case_id)
    result = {"evidence_id": str(item.id), "status": "archived", "chain_hash": item.chain_hash}
    job.result = result
    return result


def _escalate_handoffs(db: Session, job: ProcessingJob) -> dict[str, Any]:
    cutoff = utcnow() - timedelta(hours=48)
    stale = db.scalars(
        select(HandoffTask).where(
            HandoffTask.status == "pending",
            HandoffTask.created_at <= cutoff,
            HandoffTask.escalated_at.is_(None),
        )
    ).all()
    admins = db.scalars(select(User).where(User.role == "admin", User.status == "active")).all()
    for handoff in stale:
        handoff.escalated_at = utcnow()
        for admin in admins:
            db.add(
                Notification(
                    user_id=admin.id,
                    case_id=handoff.case_id,
                    kind="handoff_escalated",
                    message="一笔人工交接超过 48 小时仍无人接单，请安排顾问处理。",
                )
            )
    return {"escalated": len(stale)}


def execute_job(db: Session, job: ProcessingJob) -> dict[str, Any]:
    job.status = "running"
    job.started_at = utcnow()
    job.attempts += 1
    job.stage = "started"
    job.progress = 5
    db.commit()
    try:
        if job.kind == "contract_review":
            result = _run_contract_review(db, job)
        elif job.kind == "evidence_archive":
            result = _run_evidence_archive(db, job)
        elif job.kind == "handoff_escalation":
            result = _escalate_handoffs(db, job)
        else:
            raise ValueError(f"未知任务类型：{job.kind}")
        job.status = "completed"
        job.result = result
        job.error = None
        job.finished_at = utcnow()
        job.stage = "completed"
        job.progress = 100
        db.commit()
        return result
    except Exception as exc:
        db.rollback()
        job.error = str(exc)[:1000]
        if job.attempts < 3:
            job.status = "queued"
            job.available_at = utcnow() + timedelta(seconds=30 * job.attempts)
            job.stage = "retry_wait"
        else:
            job.status = "failed"
            job.finished_at = utcnow()
            job.stage = "failed"
        if job.kind == "contract_review":
            review = db.get(ContractReview, uuid.UUID(str(job.payload["review_id"])))
            if review:
                review.status = "failed" if job.status == "failed" else "retrying"
        db.commit()
        return {"error": job.error}


def process_one(db: Session) -> bool:
    job = db.scalar(
        select(ProcessingJob)
        .where(
            ProcessingJob.status == "queued",
            ProcessingJob.available_at <= utcnow(),
        )
        .order_by(ProcessingJob.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if not job:
        return False
    execute_job(db, job)
    return True


def worker_loop(poll_seconds: float = 1.0) -> None:
    from .db import SessionLocal

    last_escalation = 0.0
    while True:
        with SessionLocal() as db:
            processed = process_one(db)
            if time.monotonic() - last_escalation > 60:
                admin = db.scalar(select(User).where(User.role == "admin", User.status == "active"))
                if admin:
                    job = enqueue_job(
                        db,
                        kind="handoff_escalation",
                        requested_by_id=admin.id,
                        payload={},
                        idempotency_key=f"escalation:{int(time.time() // 60)}",
                    )
                    db.commit()
                    execute_job(db, job)
                last_escalation = time.monotonic()
        if not processed:
            time.sleep(poll_seconds)


def review_payload(review: ContractReview) -> dict[str, Any]:
    return {
        "id": str(review.id),
        "case_id": str(review.case_id),
        "file_id": str(review.file_id),
        "rule_version_id": str(review.rule_version_id) if review.rule_version_id else None,
        "status": review.status,
        "revision": review.revision,
        "pages": review.pages,
        "fields": review.fields,
        "agent": review_agent.public_plan(review),
        "findings": review.findings,
        "missing_terms": review.missing_terms,
        "revision_letter": review.revision_letter,
        "confirmed_at": review.confirmed_at.astimezone(timezone.utc).isoformat() if review.confirmed_at else None,
        "created_at": review.created_at.astimezone(timezone.utc).isoformat(),
        "updated_at": review.updated_at.astimezone(timezone.utc).isoformat(),
    }
