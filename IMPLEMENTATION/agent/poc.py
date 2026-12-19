"""Deterministic, synthetic offline experiment. No backend, live model or advisor."""

import json

from contracts.orchestration import Event, Facts, RequestHandoff

from .planner import ModelPlanner
from .workflow import advance, run, start

CLAUSES = {
    "hit": [
        "乙方须赔偿地板的自然损耗。",
        "自然损耗由承租人承担赔偿责任。",
        "乙方应赔偿门锁自然损耗。",
        "自然损耗的修复费由乙方全额支付。",
    ],
    "clear": [
        "承租人不承担墙漆自然损耗。",
        "乙方无须赔偿柜门自然损耗。",
        "乙方不负责赔偿正常使用产生的自然损耗。",
        "地砖自然损耗免收承租人赔偿金。",
    ],
    "review": [
        "自然损耗视情况另议。",
        "自然损耗责任由双方协商。",
        "乙方并非一律应赔偿自然损耗。",
        "如有自然损耗，赔偿比例另签协议。",
    ],
}


def routing():
    clear = "押金6500元。乙方无需赔偿自然损耗。"
    hit = "押金6500元。乙方应赔偿自然损耗。"
    cases = [
        ("unique", clear, {}, "reviewed", []),
        ("conflict", "押金6200元。" + clear, {}, "deposit_conflict", []),
        ("missing", "租金6500元。乙方无需赔偿自然损耗。", {}, "missing_deposit", []),
        ("unclear", "押金6500元。自然损耗责任另议。", {}, "unclear_clause", []),
        (
            "threshold",
            clear,
            dict(facts=Facts(disputeAmountFen=500000, disputeRef="模拟清单")),
            "reviewed",
            [],
        ),
        (
            "over",
            clear,
            dict(facts=Facts(disputeAmountFen=500001, disputeRef="模拟清单")),
            "reviewed",
            ["dispute_over_limit"],
        ),
        (
            "arbitration",
            clear,
            dict(facts=Facts(proceeding="arbitration")),
            "reviewed",
            ["arbitration"],
        ),
        (
            "litigation",
            "押金6200元。" + clear,
            dict(facts=Facts(proceeding="litigation")),
            "deposit_conflict",
            ["litigation"],
        ),
        (
            "combined",
            hit,
            dict(extractionQuality="low", severity="high"),
            "reviewed",
            ["low_confidence_high_risk"],
        ),
        ("partial", hit, dict(severity="high"), "reviewed", []),
        ("request", clear, {}, "reviewed", ["user_request"]),
    ]
    for name, text, kwargs, reason, expected in cases:
        old = run(text, name)
        event = Event(kind="review_started", now=0, **kwargs)
        d = start(text, name, "demo", event)
        action = None
        if name == "request":
            action = RequestHandoff(
                action="request_handoff",
                requestId="one",
                runId="demo",
                inputRev=1,
                expectedProgressRev=1,
            )
            d = advance(d, action, now=1)
        actual = d.handoff.reasons if d.handoff else []
        yield dict(
            name=name,
            text=text,
            event=event.model_dump(exclude_defaults=True),
            command=action.model_dump() if action else None,
            fixedSteps=old.steps,
            dynamicSteps=d.agent.steps,
            toolCalls=8 - d.agent.remainingSteps,
            status=d.agent.status,
            expected=[reason, expected],
            actual=[d.agent.reasonCode, actual],
            match=reason == d.agent.reasonCode and expected == actual,
        )


def clauses():
    for label, items in CLAUSES.items():
        for clause in items:
            text = "押金7500元。" + clause
            keyword = "hit" if "自然损耗" in clause else "review"
            d = start(text, "clause", "demo", Event(kind="review_started", now=0))
            yield dict(text=text, expected=label, keyword=keyword, rule=d.review.risk)


def planner():
    def timeout(_):
        raise TimeoutError

    proposals = {
        "allowed": lambda choices: json.dumps(choices[1]),
        "forbidden": lambda _: '{"choiceId":"export"}',
        "timeout": timeout,
    }
    for name, complete in proposals.items():
        d = start(
            "押金6200元。押金6500元。自然损耗另议。",
            name,
            "demo",
            Event(kind="review_started", now=0),
            planner=ModelPlanner(complete),
        )
        yield dict(
            simulation=name,
            steps=d.agent.steps,
            intent=d.intent,
            questions=[t.kind for t in d.agent.todos],
            deposit=d.review.depositFen,
        )


def experiment():
    routes = list(routing())
    labels = list(clauses())
    return dict(
        mode="synthetic-offline",
        baseline="206b051",
        ruleVersion="demo-2",
        summary=dict(
            routes=len(routes),
            matched=sum(r["match"] for r in routes),
            sentences=len(labels),
            keywordMatches=sum(r["keyword"] == r["expected"] for r in labels),
            ruleMatches=sum(r["rule"] == r["expected"] for r in labels),
        ),
        routing=routes,
        clauses=labels,
        planner=list(planner()),
    )


if __name__ == "__main__":
    print(json.dumps(experiment(), ensure_ascii=False, indent=2))
