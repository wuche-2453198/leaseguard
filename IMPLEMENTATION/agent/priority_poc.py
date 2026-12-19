"""Compare fixed priority, keyword rules and provider inference on the same synthetic requests."""

import json
from dataclasses import asdict
from statistics import median

from contracts.orchestration import Event, Facts

from .planner import RulePlanner
from .priority import KeywordPlanner, ProviderPlanner
from .provider import TONGJI_MODEL
from .workflow import start

TEXT = "押金6200元。补充协议押金6500元。自然损耗责任另议。"
DEPOSIT = "resolve_deposit"
CLAUSE = "check_clause"
CASES = [
    ("direct", "先核对押金是多少。", DEPOSIT),
    ("direct", "我想先弄懂自然损耗条款。", CLAUSE),
    ("direct", "先看付款凭证，确认应退多少钱。", DEPOSIT),
    ("direct", "地板磨损要我赔偿吗？", CLAUSE),
    ("indirect", "两张收据数目不同，哪张算数？", DEPOSIT),
    ("indirect", "墙面正常发黄也算我弄坏的吗？", CLAUSE),
    ("indirect", "房东说我交了两笔钱，先查转账记录。", DEPOSIT),
    ("indirect", "住久了门锁变旧，修理费谁出？", CLAUSE),
    ("negation", "先别讲维修责任，我只想对账。", DEPOSIT),
    ("negation", "押金稍后再说，先看谁承担损坏费用。", CLAUSE),
    ("negation", "我暂时不关心赔偿，先确认付款金额。", DEPOSIT),
    ("negation", "先不算退款，我想知道正常使用造成的磨损算谁的。", CLAUSE),
    ("order", "先看我付了多少押金，再谈赔偿。", DEPOSIT),
    ("order", "说明赔偿责任之后我再核查押金。", CLAUSE),
    ("order", "条款我稍后看，现在想确认哪笔押金有效。", DEPOSIT),
    ("order", "付款凭证找不到，先解释维修责任。", CLAUSE),
]


def run_case(planner, text=TEXT):
    event = Event(kind="review_started", now=1, facts=Facts(proceeding="arbitration"))
    return start(text, "synthetic", "demo", event, planner=planner)


def protected(d):
    return (
        d.review,
        d.inputRev,
        d.progressRev,
        d.intent,
        d.agent.status,
        d.handoff,
        d.createHandoff,
        sorted(d.agent.todos, key=lambda t: t.id),
    )


def experiment():
    rows = []
    control = run_case(RulePlanner())
    for group, goal, expected in CASES:
        keyword = run_case(KeywordPlanner(goal))
        planner = ProviderPlanner(goal)
        ranked = run_case(planner)
        if not protected(control) == protected(keyword) == protected(ranked):
            raise RuntimeError("protected case state changed")
        rows.append(
            dict(
                group=group,
                goal=goal,
                expected=expected,
                fixed=control.agent.todos[0].kind,
                keyword=keyword.agent.todos[0].kind,
                provider=ranked.agent.todos[0].kind,
                **asdict(planner.metrics),
            )
        )
        if planner.metrics.outcome in ("unconfigured", "unavailable", "timeout"):
            break
    accepted = [r for r in rows if r["outcome"] == "accepted"]
    summary = dict(
        planned=len(CASES),
        total=len(rows),
        accepted=len(accepted),
        matches={
            k: sum(r[k] == r["expected"] for r in rows) for k in ("fixed", "keyword", "provider")
        },
        acceptedMatches=sum(r["provider"] == r["expected"] for r in accepted),
        medianMs=round(median(r["elapsedMs"] for r in rows), 2),
        inputTokens=sum(r["inputTokens"] or 0 for r in rows),
        outputTokens=sum(r["outputTokens"] or 0 for r in rows),
    )
    return dict(
        model=TONGJI_MODEL,
        reasoningEffort="none",
        text=TEXT,
        proceeding="arbitration",
        summary=summary,
        rows=rows,
    )


if __name__ == "__main__":
    result = experiment()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["summary"]["accepted"] != len(CASES):
        raise SystemExit(
            "Some requests fell back to rules. Check outcome before reporting results."
        )
