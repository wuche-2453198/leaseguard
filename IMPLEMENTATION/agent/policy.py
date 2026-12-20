"""Mandatory internal referral rules. No output here grants access to a document."""

from contracts.orchestration import Decision, Event, Handoff, Reason, Rejected


def reasons(event: Event, risk: str) -> list[Reason]:
    result: list[Reason] = []
    facts = event.facts
    if facts:
        if facts.disputeAmountFen is not None and facts.disputeAmountFen > 500_000:
            result.append("dispute_over_limit")
        if facts.proceeding != "none":
            result.append(facts.proceeding)
    if risk == "hit" and event.severity == "high" and event.extractionQuality == "low":
        result.append("low_confidence_high_risk")
    return result


def refer(d: Decision, triggers: list[Reason], now: int):
    if not triggers:
        return
    old = d.handoff
    if old and old.status in ("pending", "queued", "accepted") and not old.outdated:
        old.reasons = list(dict.fromkeys(old.reasons + triggers))
        return
    if (
        old
        and "user_request" not in triggers
        and set(triggers) <= set(old.reasons)
        and old.sourceInputRev == d.inputRev
    ):
        return
    queued = d.agent.remainingSteps > 0
    if queued:
        d.agent.remainingSteps -= 1
    d.agent.steps.append("human_handoff" if queued else "handoff_pending")
    d.handoff = Handoff(
        id=f"h-{d.progressRev}",
        status="queued" if queued else "pending",
        reasons=triggers,
        createdAt=now,
        sourceInputRev=d.inputRev,
    )
    d.createHandoff = True


def update_handoff(d: Decision, event: Event):
    h = d.handoff
    if h and h.sourceInputRev != d.inputRev:
        if not h.outdated:
            h.outdated = True
            # 输入依据变化后，旧采纳随之失效（A1 绑定当前内容）。
            h.adoption = None
            h.adoptedAt = None
    if h and h.status in ("pending", "queued") and event.now - h.createdAt >= 48 * 3600:
        h.escalated = True
    if event.kind in ("advisor_accepted", "advisor_answered") and (
        not h or h.id != event.handoffId
    ):
        raise Rejected("stale")
    if event.kind == "advisor_accepted":
        if not h or h.status not in ("pending", "queued") or h.outdated:
            raise Rejected("stale")
        h.status = "accepted"
    if event.kind == "advisor_answered":
        if not h or h.status != "accepted" or h.outdated:
            raise Rejected("stale")
        if not event.answer or not event.answer.strip():
            raise Rejected("missing_answer")
        h.status = "answered"
        h.answer = event.answer.strip()
        h.answeredAt = event.now
        h.adoption = None
        h.adoptedAt = None
    refer(d, reasons(event, d.review.risk), event.now)
