"""Short transactions around, never across, external inference."""

import time
from uuid import uuid4

from agent.risks import select_passages
from contracts.orchestration import Decision, Rejected
from contracts.risks import ReviewRisks, RiskScan
from contracts.semantic import AnswerSemantic, SemanticView, StartSemantic

from .models import ContractReview
from .review_agent import risk_inputs, semantic_view
from .rules import revision_letter

Command = StartSemantic | AnswerSemantic | ReviewRisks


def reserve(review: ContractReview, command: Command):
    state = review.agent_state or {}
    if "decision" not in state:
        raise Rejected("not_ready")
    previous = state.get("semanticReceipts", {}).get(command.requestId)
    if previous is not None:
        if previous != command.model_dump():
            raise Rejected("request_conflict")
        return None
    decision = Decision.model_validate(state["decision"])
    if (
        review.confirmed_at
        or decision.agent.status == "failed"
        or decision.review.contractVersion != review.revision
        or decision.review.caseId != str(review.case_id)
        or decision.agent.runId != command.runId
        or decision.inputRev != command.inputRev
        or decision.progressRev != command.expectedProgressRev
        or state.get("semanticLease", {}).get("until", 0) > time.time()
        or any(p["needs_review"] for p in review.pages)
    ):
        raise Rejected("stale")
    if isinstance(command, ReviewRisks):
        previous_scan = state.get("riskScan", {})
        if previous_scan and not previous_scan.get("retry"):
            raise Rejected("already_scanned")
        try:
            view = select_passages(
                risk_inputs(review), command.previewDigest, command.passageIds
            )
        except ValueError as exc:
            raise Rejected("invalid_preview") from exc
        answer = None
    elif isinstance(command, StartSemantic):
        view = semantic_view(review)
        if view.status != "ready":
            raise Rejected("not_ready")
        answer = None
    else:
        view = semantic_view(review)
        if (
            view.status != "asking"
            or not view.question
            or view.question.id != command.questionId
        ):
            raise Rejected("wrong_question")
        answer = command.answer
    token = uuid4().hex
    seconds = 120 if isinstance(command, ReviewRisks) else 45
    review.agent_state = {
        **state,
        "semanticLease": {
            "token": token,
            "until": time.time() + seconds,
            "action": command.action,
        },
    }
    return token, view, answer


def store_result(
    review: ContractReview,
    token: str,
    command: Command,
    view: SemanticView | RiskScan,
    findings: list[dict] | None = None,
):
    state = dict(review.agent_state or {})
    lease = state.pop("semanticLease", {})
    if lease.get("token") != token or lease.get("until", 0) <= time.time():
        raise Rejected("replaced")
    decision = Decision.model_validate(state["decision"])
    if (
        review.confirmed_at
        or decision.agent.runId != command.runId
        or decision.progressRev != command.expectedProgressRev
        or decision.inputRev != command.inputRev
    ):
        raise Rejected("stale")
    decision.progressRev += 1
    key = "riskScan" if isinstance(command, ReviewRisks) else "semantic"
    if isinstance(view, RiskScan) and view.status == "fallback" and key not in state:
        view.retry = True
        # Recompute the current preview on demand. Receipts store only its digest and selection.
    if key == "riskScan" and view.status == "done":
        if findings is None:
            raise Rejected("missing_findings")
        state["originalFindings"] = review.findings
        review.findings = findings
        review.revision_letter = revision_letter(findings, review.missing_terms)
    decision.agent.steps.append(key + "_" + view.status)
    review.agent_state = {
        **state,
        "decision": decision.model_dump(mode="json"),
        key: view.model_dump(mode="json"),
        "semanticReceipts": {
            **state.get("semanticReceipts", {}),
            command.requestId: command.model_dump(),
        },
    }
