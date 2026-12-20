"""C: immutable, server-generated material text. Do not reuse the fixture case ID."""

from uuid import uuid4

from ..samples import fixture
from ..schema import Case, Packet, Reference


def assemble_text(case: Case, ref: Reference) -> Packet:
    context = fixture("snapshots.json")["materialContext"]
    s = case.snapshot
    low, high = s.rangeFen
    if case.inventory is None:
        details = [
            "证据引用：" + ("、".join(s.evidenceRefs) or "未补录旧照"),
            *[context["evidenceLabel"][key] for key in s.evidenceRefs],
            "待补材料：" + ("、".join(s.gaps) or "地板对照已补齐"),
            "",
            "事实时间线（合成）",
            *[event["date"] + "  " + event["event"] for event in context["timeline"]],
        ]
    else:
        details = [
            "本案物件与材料（模拟核对）",
            *[f"{c.name} · {c.amountFen / 100:,.2f} 元" for c in case.claims],
            *[
                f"{r.summary} · {'已核对' if r.checked else '已归档，待核对'} · {r.ref}"
                for i in case.inventory
                for r in i.records
            ],
            "待补或待核对：" + ("、".join(s.gaps) or "当前清单已核对"),
        ]
    body = [
        "租安 LeaseGuard · 争议材料（合成样例）",
        f"案件：{s.caseId}",
        f"核算版本：v{s.reconVersion} · 存证版本：v{s.evidenceVersion}",
        f"通道：{context['channel']} · 去向：{context['destination']}",
        f"诉求：{context['request']}",
        f"押金原文：{case.review.depositRef}",
        f"合同依据：{s.clauseRef or '未定位，需复核'}",
        f"参考返还区间：{low / 100:,.2f} 至 {high / 100:,.2f} 元",
        *details,
        "",
        context["notice"],
        "仅供租客自行下载和核对，系统不代提交。",
    ]
    return Packet(
        **ref.model_dump(),
        packetId=uuid4().hex,
        caseId=s.caseId,
        channel=context["channel"],
        body="\n".join(body) + "\n",
    )
