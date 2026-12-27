"""Structured dispute-material content: requirement checks, timeline and draft.

Kept separate from the HTTP layer so both assembly and export share one source
of truth about what the tenant actually has, what is missing and what they must
prepare outside the system.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import evidence_agent
from .models import Case, ContractReview, DepositClaim, Reconciliation, User

CHANNEL_TITLES = {
    "12315": "住宅租赁押金争议投诉书",
    "mediation": "住宅租赁押金争议调解申请书",
    "small-claims": "民事起诉状草稿（小额诉讼）",
}

CHANNEL_NAMES = {
    "12315": "12315 投诉",
    "mediation": "人民调解",
    "small-claims": "小额诉讼",
}

# kind: contract / reconciliation / evidence / document / timeline / self_prepare
CHANNEL_REQUIREMENTS: dict[str, list[dict[str, str]]] = {
    "12315": [
        {"name": "租赁合同", "kind": "contract"},
        {"name": "押金核算表", "kind": "reconciliation"},
        {"name": "入住存证包", "kind": "evidence"},
        {
            "name": "房东主张与沟通记录",
            "kind": "self_prepare",
            "hint": "请自行整理聊天记录、催告或扣款通知的截图或复印件，随申请提交。",
        },
        {
            "name": "身份证明",
            "kind": "self_prepare",
            "hint": "请准备本人身份证件的复印件或照片，随申请提交。",
        },
    ],
    "mediation": [
        {"name": "调解申请书", "kind": "document"},
        {"name": "租赁合同", "kind": "contract"},
        {"name": "押金核算表", "kind": "reconciliation"},
        {"name": "入住存证包", "kind": "evidence"},
        {
            "name": "双方沟通记录",
            "kind": "self_prepare",
            "hint": "请自行整理与房东或中介的沟通、催告记录。",
        },
    ],
    "small-claims": [
        {"name": "起诉状草稿", "kind": "document"},
        {"name": "证据目录", "kind": "evidence"},
        {"name": "事实时间线", "kind": "timeline"},
        {"name": "押金核算表", "kind": "reconciliation"},
        {"name": "入住存证包", "kind": "evidence"},
        {
            "name": "身份证明",
            "kind": "self_prepare",
            "hint": "请准备本人身份证件的复印件或照片。",
        },
    ],
}

AREA_NAMES = {
    "entry": "玄关",
    "living": "客厅",
    "bedroom": "卧室",
    "kitchen": "厨房",
    "bathroom": "卫生间",
    "balcony": "阳台",
    "simulation": "模拟补证",
}

EVENT_TYPE_LABELS = {
    "contract": "合同约定",
    "payment": "付款事实",
    "notice": "通知催告",
    "communication": "沟通记录",
    "repair": "报修维修",
    "moveout": "退租交接",
    "evidence": "存证归档",
    "review": "合同审查",
    "reconciliation": "押金核算",
    "other": "其他",
}

SUPPORT_TEXT = {
    "supported": "合同依据与存证均已提供，暂按主张金额计入参考扣减",
    "partial": "仅提供了合同依据或存证之一，参考按主张金额的 50% 计入扣减",
    "insufficient": "合同依据与存证均不足，暂不计入参考扣减",
    "excluded": "属于自然损耗，暂不计入参考扣减",
}

OPINION_TEXT = {
    "supported": "合同依据与对应存证见证据目录，我对该项金额暂未提出异议，请出租方提供费用票据。",
    "partial": "该项仅有部分依据，金额与依据仍需核实，请出租方提供完整凭证。",
    "insufficient": "该项缺少合同依据与存证，我对此项扣款有异议，请求依法核实。",
    "excluded": "该项属于房屋自然损耗或正常磨损，依合同约定不应由承租人承担。",
}

DEFAULT_REQUESTS = {
    "12315": (
        "1. 请求依法受理本投诉并组织调解；\n"
        "2. 请求被投诉人返还押金人民币 {low}，并说明各项扣款的合同依据与费用凭证；\n"
        "3. 请求被投诉人限期处理并书面回复。"
    ),
    "mediation": (
        "1. 请求调解组织主持调解，促成双方就押金返还达成一致；\n"
        "2. 请求被申请人返还押金人民币 {low}，并说明各项扣款的合同依据与费用凭证；\n"
        "3. 请求被申请人限期答复调解意见。"
    ),
    "small-claims": (
        "1. 判令被告返还押金人民币 {low}；\n"
        "2. 判令被告承担本案诉讼费用。"
    ),
}


def money(value: Any) -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return "¥0"
    if abs(amount - round(amount)) < 0.005:
        return f"¥{int(round(amount)):,}"
    return f"¥{amount:,.2f}"


def cn_date(value: datetime | date | None = None) -> str:
    day = value.date() if isinstance(value, datetime) else value or date.today()
    return f"{day.year}年{day.month}月{day.day}日"


def safe_filename(name: str, limit: int = 80) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name or "").strip(" ._")
    cleaned = re.sub(r"\s+", "_", cleaned)
    return (cleaned or "未命名案件")[:limit]


def latest_confirmed_review(db: Session, case_id) -> ContractReview | None:
    return db.scalar(
        select(ContractReview)
        .where(ContractReview.case_id == case_id, ContractReview.confirmed_at.is_not(None))
        .order_by(ContractReview.updated_at.desc())
        .limit(1)
    )


def _lease_term_text(review: ContractReview | None, case: Case) -> str:
    state = case.state if isinstance(case.state, dict) else {}
    if state.get("lease_term"):
        return str(state["lease_term"])
    raw = ((review.fields or {}).get("lease_term") or {}).get("raw") if review else ""
    match = re.search(r"([0-9一二三四五六七八九十]+)\s*(个月|年)", raw or "")
    if match:
        return f"{match.group(1)} {match.group(2)}"
    return ""


def _default_requests(channel: str, reconciliation: Reconciliation) -> str:
    result = reconciliation.result or {}
    low = money(result.get("refund_low", 0))
    high = money(result.get("refund_high", 0))
    return DEFAULT_REQUESTS.get(channel, DEFAULT_REQUESTS["12315"]).format(low=low, high=high)


def build_timeline(
    case: Case,
    review: ContractReview | None,
    reconciliation: Reconciliation,
    states: dict,
    manual_events: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(at: str, text: str, kind: str, source: str = "auto") -> None:
        if not at:
            return
        # "system" rows document operations inside LeaseGuard and are for the
        # tenant's own review only; they never go into the submitted document.
        rows.append({"at": at, "event": text, "type": kind, "source": source, "scope": "system"})

    if case.created_at:
        add(case.created_at.isoformat(), "在租安建立案件", "other")
    if review and review.confirmed_at:
        add(review.confirmed_at.isoformat(), f"确认合同审查结果（修订号 r{review.revision}）", "review")
    for state in states.values():
        item = state.item
        if state.eligible and item.archived_at:
            area = AREA_NAMES.get(item.checklist_key, item.checklist_key)
            add(item.archived_at.isoformat(), f"归档入住存证：{area}", "evidence")
    if reconciliation.confirmed_at:
        result = reconciliation.result or {}
        add(
            reconciliation.confirmed_at.isoformat(),
            f"确认押金核算 v{reconciliation.revision}（参考返还 {money(result.get('refund_low', 0))} 至 {money(result.get('refund_high', 0))}）",
            "reconciliation",
        )
    for event in manual_events or []:
        raw_date = str(event.get("date") or "").strip()
        description = str(event.get("description") or "").strip()
        if not raw_date or not description:
            continue
        at = raw_date if "T" in raw_date else f"{raw_date}T00:00:00"
        rows.append(
            {
                "at": at,
                "date": raw_date[:10],
                "event": description,
                "type": str(event.get("type") or "other"),
                "source": "manual",
                "scope": "fact",
            }
        )
    rows.sort(key=lambda row: str(row.get("at") or ""))
    return rows


def requirement_statuses(
    db: Session,
    case: Case,
    channel: str,
    reconciliation: Reconciliation,
    states: dict,
) -> list[dict[str, str]]:
    review = latest_confirmed_review(db, case.id)
    eligible = [state for state in states.values() if state.eligible]
    rows: list[dict[str, str]] = []
    for spec in CHANNEL_REQUIREMENTS.get(channel, CHANNEL_REQUIREMENTS["12315"]):
        kind = spec["kind"]
        if kind == "contract":
            if review:
                status, note = "ready", f"已确认合同审查（修订号 r{review.revision}）"
            else:
                status, note = "missing", "尚未确认合同审查"
        elif kind == "reconciliation":
            if reconciliation and reconciliation.status == "confirmed":
                status, note = "ready", f"已确认押金核算 v{reconciliation.revision}"
            else:
                status, note = "missing", "尚未确认押金核算"
        elif kind == "evidence":
            if eligible:
                status, note = "ready", f"已归档 {len(eligible)} 项可用存证"
            else:
                status, note = "missing", "尚无已归档且可用的存证"
        elif kind == "document":
            status, note = "ready", "由本系统根据当前案件生成"
        elif kind == "timeline":
            if eligible or review:
                status, note = "ready", "由合同审查与归档存证生成，可在下方补录"
            else:
                status, note = "missing", "尚无可用的事实来源"
        else:
            status, note = "self_prepare", spec.get("hint", "请自行准备并随申请提交")
        rows.append({"name": spec["name"], "status": status, "note": note})
    return rows


def missing_requirements(rows: list[dict[str, str]]) -> list[str]:
    return [row["name"] for row in rows if row["status"] == "missing"]


def build_content(
    db: Session,
    case: Case,
    channel: str,
    reconciliation: Reconciliation,
    states: dict,
    manifest: list[dict[str, Any]],
    fields: dict[str, str] | None = None,
    manual_events: list[dict[str, Any]] | None = None,
    owner: User | None = None,
) -> dict[str, Any]:
    owner = owner or db.get(User, case.owner_id)
    review = latest_confirmed_review(db, case.id)
    claims = db.scalars(
        select(DepositClaim).where(DepositClaim.case_id == case.id).order_by(DepositClaim.created_at)
    ).all()
    result = reconciliation.result or {}
    assessments = result.get("claims", [])
    claim_by_id = {str(claim.id): claim for claim in claims}
    state_by_id = {str(state.item.id): state for state in states.values()}

    merged_fields: dict[str, str] = {
        "applicant": owner.display_name if owner else "",
        "contact": (owner.phone or owner.username or "") if owner else "",
        "respondent": "",
        "address": str((case.state or {}).get("address") or "") if isinstance(case.state, dict) else "",
        "lease_term": _lease_term_text(review, case),
        "move_out_date": "",
        "facts": "",
        "requests": _default_requests(channel, reconciliation),
    }
    for key, value in (fields or {}).items():
        if isinstance(value, str) and key in merged_fields:
            merged_fields[key] = value
    if not merged_fields.get("requests", "").strip():
        merged_fields["requests"] = _default_requests(channel, reconciliation)

    requirements = requirement_statuses(db, case, channel, reconciliation, states)
    timeline = build_timeline(case, review, reconciliation, states, manual_events)

    total_claims = float(result.get("total_claims", 0) or 0)
    refund_low = float(result.get("refund_low", 0) or 0)
    refund_high = float(result.get("refund_high", 0) or 0)
    deduction = sum(float(item.get("deduction_high", 0) or 0) for item in assessments)
    excluded = round(max(0.0, total_claims - deduction), 2)

    applicant_label = "原告" if channel == "small-claims" else "申请人" if channel == "mediation" else "投诉人"
    respondent_label = "被告" if channel == "small-claims" else "被申请人" if channel == "mediation" else "被投诉人"
    fact_timeline = [event for event in timeline if event.get("scope") == "fact"]

    # ---- Submission body: facts and requests only, no system jargon ----
    lines: list[str] = []
    lines.append(f"{applicant_label}：{merged_fields['applicant'] or '（请补充）'}")
    lines.append(f"联系电话：{merged_fields['contact'] or '（请补充）'}")
    lines.append(f"{respondent_label}：{merged_fields['respondent'] or '（请补充出租方名称）'}")
    lines.append(f"房屋地址：{merged_fields['address'] or '（请补充）'}")
    lines.append(f"租赁期限：{merged_fields['lease_term'] or '（请补充）'}")
    lines.append(f"退租时间：{merged_fields['move_out_date'] or '（请补充）'}")
    lines.append("")
    lines.append("一、事实与理由")
    lines.append(
        f"1. {applicant_label}承租上述房屋，租赁期限为{merged_fields['lease_term'] or '（请补充）'}，"
        f"已向出租方支付押金 {money(reconciliation.deposit_amount)}。"
    )
    if merged_fields.get("move_out_date"):
        lines.append(f"2. 双方于 {merged_fields['move_out_date']} 办理退租交接。")
    lines.append(
        f"{'3' if merged_fields.get('move_out_date') else '2'}. 退租时，出租方共提出 {len(assessments)} 项扣款主张："
    )
    for index, item in enumerate(assessments, start=1):
        claim = claim_by_id.get(str(item.get("claim_id")))
        text = f"（{index}）{item.get('title', '未命名主张')}：{money(item.get('amount', 0))}。"
        if claim and claim.description:
            text += f"出租方说明：{str(claim.description).rstrip('。；; ')}。"
        basis = (claim.contract_basis if claim else None) or item.get("contract_basis")
        if basis:
            text += f"合同依据：{str(basis).rstrip('。；; ')}。"
        else:
            text += "出租方未提供明确的合同依据。"
        opinion = OPINION_TEXT.get(str(item.get("support")), "")
        if opinion:
            text += f"我的意见：{opinion}"
        lines.append(text)
    lines.append(
        f"出租方主张扣款合计 {money(total_claims)}。我对此提出异议，"
        "请求按合同约定和实际损失核算后退还押金。"
    )
    if merged_fields.get("facts", "").strip():
        lines.append("")
        lines.append(merged_fields["facts"].strip())
    lines.append("")
    lines.append("二、请求事项")
    lines.append(merged_fields["requests"].strip())
    lines.append("")
    lines.append("三、证据目录")
    if manifest:
        for index, entry in enumerate(manifest, start=1):
            state = state_by_id.get(str(entry.get("id")))
            area = AREA_NAMES.get(state.item.checklist_key, "") if state else ""
            area_text = f"（{area}）" if area else ""
            lines.append(f"{index}. {entry.get('name', '存证文件')}{area_text}")
    else:
        lines.append("暂无已归档证据。")
    lines.append("")
    lines.append("四、附件清单")
    attachment_label = {
        "ready": "已在租安内备妥",
        "missing": "待补充",
        "self_prepare": "需自行准备",
    }
    for row in requirements:
        lines.append(f"- {row['name']}：{attachment_label.get(row['status'], '待补充')}")
    lines.append(
        "说明：本 PDF 仅含文书内容，不含合同、核算表与存证包等附件原件；"
        "上述附件请另行下载或准备后，随本材料一并提交。"
    )
    if fact_timeline:
        lines.append("")
        lines.append("五、事实时间线")
        for event in fact_timeline:
            raw_at = str(event.get("date") or event.get("at") or "")
            day = raw_at[:10].replace("-", "年", 1).replace("-", "月", 1) + "日" if len(raw_at) >= 10 else raw_at
            lines.append(f"{day}　{event['event']}")
    if channel == "small-claims":
        lines.append("")
        lines.append("此致")
        lines.append("____________人民法院")
    lines.append("")
    lines.append(f"{applicant_label}（签名）：________________")
    lines.append(f"日期：{cn_date()}")
    draft = "\n".join(lines)

    # ---- Appendix: system checks, for the tenant's own review only ----
    appendix: list[str] = [
        "附录：核对数据",
        "",
        "一、参考返还区间",
        f"押金 {money(reconciliation.deposit_amount)}，房东主张合计 {money(total_claims)}；"
        f"参考返还区间 {money(refund_low)} 至 {money(refund_high)}。",
        f"其中暂可计入参考扣减 {money(deduction)}，依据不足或属于自然损耗、暂不计入扣减 {money(excluded)}。",
        "",
        "二、逐项核对口径",
    ]
    if assessments:
        for index, item in enumerate(assessments, start=1):
            appendix.append(
                f"{index}. {item.get('title', '未命名主张')} {money(item.get('amount', 0))}："
                f"{SUPPORT_TEXT.get(str(item.get('support')), '')}。"
            )
    else:
        appendix.append("尚无房东主张。")
    appendix.append("")
    appendix.append("三、系统记录（仅供自查，不进入正文）")
    system_timeline = [event for event in timeline if event.get("scope") != "fact"]
    if system_timeline:
        for event in system_timeline:
            appendix.append(f"- {str(event.get('at', ''))[:16].replace('T', ' ')}　{event['event']}")
    else:
        appendix.append("暂无系统记录。")
    appendix.append("")
    appendix.append("四、提交材料清单说明")
    for row in requirements:
        appendix.append(f"- {row['name']}：{row['note']}")
    if manifest:
        appendix.append("")
        appendix.append("五、证据文件摘要")
        for index, entry in enumerate(manifest, start=1):
            appendix.append(f"{index}. {entry.get('name', '存证文件')}　SHA-256 {entry.get('sha256', '')}")
    if channel == "small-claims":
        appendix.append("")
        appendix.append("提示：小额诉讼的管辖、受案范围与标的额以受理法院的规定为准。")
    appendix_text = "\n".join(appendix)

    return {
        "version": 4,
        "title": CHANNEL_TITLES.get(channel, CHANNEL_TITLES["12315"]),
        "channel": channel,
        "channel_name": CHANNEL_NAMES.get(channel, channel),
        "requirements": [row["name"] for row in requirements],
        "requirement_status": requirements,
        "evidence_directory": [entry.get("name", "") for entry in manifest],
        "evidence_manifest": manifest,
        "timeline": timeline,
        "fact_timeline": fact_timeline,
        "reconciliation": {
            "id": str(reconciliation.id),
            "revision": reconciliation.revision,
            **result,
        },
        "fields": merged_fields,
        "manual_events": manual_events or [],
        "draft": draft,
        "appendix": appendix_text,
        "word_count": len(re.sub(r"\s+", "", draft)),
        "generated_at": datetime.now().astimezone().isoformat(),
    }
