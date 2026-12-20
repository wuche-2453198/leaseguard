"""Short transactions around, never across, a single external inference."""

import time
from uuid import uuid4

from contracts.orchestration import Decision, Rejected
from contracts.semantic import AnswerSemantic, SemanticView, StartSemantic

from .models import ContractReview
from .review_agent import semantic_view


def reserve(review: ContractReview, command: StartSemantic | AnswerSemantic):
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
    view = semantic_view(review)
    if isinstance(command, StartSemantic):
        if view.status != "ready":
            raise Rejected("not_ready")
        answer = None
    else:
        if view.status != "asking" or not view.question or view.question.id != command.questionId:
            raise Rejected("wrong_question")
        answer = command.answer
    token = uuid4().hex
    review.agent_state = {**state, "semanticLease": {"token": token, "until": time.time() + 45}}
    return token, view, answer


def store_result(
    review: ContractReview, token: str, command: StartSemantic | AnswerSemantic, view: SemanticView
):
    state = dict(review.agent_state or {})
    if state.pop("semanticLease", {}).get("token") != token:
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
    decision.agent.steps.append("semantic_" + view.status)
    review.agent_state = {
        **state,
        "decision": decision.model_dump(mode="json"),
        "semantic": view.model_dump(mode="json"),
        "semanticReceipts": {
            **state.get("semanticReceipts", {}),
            command.requestId: command.model_dump(),
        },
    }
