"""Bounded local suggestions. Statements never create facts or evidence references."""

from uuid import uuid4

from contracts.evidence import Context, ItemView, Plan, Target
from contracts.items import Focus, MATERIAL_NAMES
from .guidance import QUESTIONS
from .items import progress

TOPICS = {
    "condition": "入住物件",
    "deduction": "扣款主张",
    "payment": "签约与付款",
    "authority": "原房出租权限",
    "access": "搬离与门锁",
    "relocation": "换房与交接",
}
REQUIRED = {
    "condition": ["photo", "checklist"],
    "deduction": ["invoice", "breakdown"],
    "payment": ["transfer", "signed"],
    "authority": ["upstream", "authorization", "ownership"],
    "access": ["notice", "messages"],
    "relocation": ["rider", "handover", "ownership"],
}
NAMES = {
    **MATERIAL_NAMES,
    "transfer": "独立付款凭证",
    "signed": "完整签署合同",
    "upstream": "完整上游租约",
    "authorization": "出租或转租授权",
    "ownership": "对应房屋权属证明",
    "notice": "搬离通知",
    "messages": "原始沟通记录",
    "rider": "换房书面约定",
    "handover": "换房交接记录",
}
ASK = {
    **QUESTIONS,
    "transfer": "有能核对收款方、金额与用途的独立付款凭证吗？",
    "signed": "有包含签署页的完整合同吗？",
    "upstream": "能提供完整上游租约，核对转租限制吗？",
    "authorization": "签约人有对应房屋的出租或转租授权吗？",
    "ownership": "能提供对应房屋的权属证明吗？",
    "notice": "有要求搬离的原始通知吗？",
    "messages": "有关于搬离或换锁的原始沟通记录吗？",
    "rider": "有书面确认新房、租金和押金如何处理的约定吗？",
    "handover": "有新旧房屋交接记录吗？",
}


def add(ctx, topic, label, claim=None, automatic=False):
    target = Target(
        focus=Focus(itemId=str(uuid4()), claimId=claim),
        topic=topic,
        label=label,
        automatic=automatic,
    )
    ctx.targets.append(target)
    ctx.focusId = target.focus.itemId
    return target


def intake(ctx: Context, text: str):
    ctx.statements.append(text)
    # The user may always override the topic or create separate physical objects.
    topics = []
    if any(k in text for k in ("签约", "付款", "押金", "转账", "年租", "月租")):
        topics.append("payment")
    moving = any(k in text for k in ("换房", "换到", "新房", "另租", "另换"))
    if any(k in text for k in ("转租", "授权", "上游")) or (
        "产权" in text and not moving
    ):
        topics.append("authority")
    if any(k in text for k in ("换锁", "搬离", "搬走", "清退")):
        topics.append("access")
    if moving:
        topics.insert(0, "relocation")
    if not topics:
        ctx.focusId = None
        return
    for topic in reversed(topics):
        existing = next(
            (t for t in ctx.targets if t.automatic and t.topic == topic), None
        )
        if existing:
            ctx.focusId = existing.focus.itemId
        else:
            add(ctx, topic, TOPICS[topic], automatic=True)


def project(ctx: Context, refs: dict) -> Plan:
    views = []
    question = kind = None
    for target in ctx.targets:
        key = target.focus.itemId
        required = REQUIRED[target.topic]
        records = refs.get(key, [])
        archived = {r.kind for r in records if r.status in ("pending", "checked")}
        checked = {r.kind for r in records if r.status == "checked"}
        status, missing, pending = progress(required, archived, checked)
        views.append(
            ItemView(
                focus=target.focus,
                label=target.label,
                topic=target.topic,
                status=status,
                required=required,
                missing=missing,
                pending=pending,
                answers=target.answers,
                refs=records,
            )
        )
        if key != ctx.focusId:
            continue
        staged = {r.kind for r in records if r.status == "staging"}
        askable = [k for k in missing if k not in staged]
        kind = next((k for k in askable if k not in target.answers), None)
        if kind:
            question = ASK[kind]
        elif any(target.answers.get(k) == "available" for k in askable):
            question = "请上传已找到的材料，回答本身不算补证。"
        elif staged.intersection(missing):
            question = "有文件待归档，请先核对文件与物件。"
        elif pending:
            question = "请对照原件核对归档文件与该项是否相符。"
        elif missing:
            question = "仍有材料暂缺，可稍后补充或申请人工复核。"
    return Plan(
        revision=ctx.revision,
        focusId=ctx.focusId,
        items=views,
        statements=ctx.statements,
        question=question,
        nextKind=kind,
        lastEvent=ctx.lastEvent,
        names=NAMES,
        topics=TOPICS,
    )
