"""One local plan per review revision. No DB writes, network, or automatic financial actions."""

from decimal import Decimal
from uuid import uuid4

from agent.semantic import prepare
from agent.workflow import advance, start
from contracts.orchestration import Decision, Event, Rejected, ResolveDeposit
from contracts.semantic import SemanticView

from .models import ContractReview


def plan(review: ContractReview) -> None:
    text = "\n".join(page["text"] for page in review.pages)
    # Never accept the first regex hit as a confirmed amount when candidates disagree.
    fields = dict(review.fields)
    baseline = fields.pop("deposit", None)
    review.fields = fields
    if not text.strip() or len(text) > 12_000:
        review.agent_state = {"unavailable": "empty" if not text.strip() else "too_long"}
        return

    decision = start(text, str(review.case_id), uuid4().hex, Event(kind="review_started", now=0))
    decision.review.contractVersion = review.revision
    if sum(len(task.options) for task in decision.agent.todos) > 20:
        review.agent_state = {"unavailable": "too_many_amounts"}
        return
    amount = decision.review.depositFen
    if amount is not None:
        if baseline and Decimal(str(baseline["value"])) * 100 != amount:
            review.agent_state = {"unavailable": "inconsistent"}
            return
        fields["deposit"] = {"value": amount / 100, "raw": decision.review.depositRef}
    review.agent_state = {"decision": decision.model_dump(mode="json")}


def resolve(review: ContractReview, command: ResolveDeposit) -> bool:
    state = review.agent_state or {}
    if "decision" not in state or review.status != "completed":
        raise Rejected("stale")
    receipt = state.get("receipt")
    if receipt and receipt["requestId"] == command.requestId:
        if receipt != command.model_dump():
            raise Rejected("request_conflict")
        return False
    decision = Decision.model_validate(state["decision"])
    if (
        decision.review.caseId != str(review.case_id)
        or decision.review.contractVersion != review.revision
        or review.confirmed_at
        or any(p["needs_review"] for p in review.pages)
    ):
        raise Rejected("stale")
    # No inventory in round six. A choice never executes the calculation tool.
    updated = advance(decision, command, inventory=[])
    review.fields = {
        **review.fields,
        "deposit": {
            "value": updated.review.depositFen / 100,
            "raw": updated.review.depositRef,
        },
    }
    review.agent_state = {
        **{k: v for k, v in state.items() if k != "semanticLease"},
        "decision": updated.model_dump(mode="json"),
        "receipt": command.model_dump(),
    }
    return True


def public_plan(review: ContractReview) -> dict | None:
    state = review.agent_state
    if not state:
        return None  # Legacy review or a job that has not completed.
    if "unavailable" in state:
        return {"status": "unavailable", "reason": state["unavailable"]}

    decision = Decision.model_validate(state["decision"])
    agent = decision.agent
    page_starts = []
    offset = 0
    for page in review.pages:
        page_starts.append((offset, page["page"]))
        offset += len(page["text"]) + 1

    def cite(ref):
        page = next(n for start, n in reversed(page_starts) if start <= ref.start)
        return {"page": page, "text": ref.text}

    todos = [
        {
            "id": todo.id,
            "kind": todo.kind,
            "message": todo.message,
            "options": [
                {"id": o.id, "amountFen": o.amountFen, "refs": [cite(r) for r in o.refs]}
                for o in todo.options
            ],
        }
        for todo in agent.todos
    ]
    return {
        "status": agent.status,
        "reason": agent.reasonCode,
        "runId": agent.runId,
        "inputRev": decision.inputRev,
        "progressRev": decision.progressRev,
        "depositFen": decision.review.depositFen,
        "depositRef": decision.review.depositRef,
        "selectedOptionId": agent.selectedOptionId,
        "clauseRisk": decision.review.risk,
        "selectedRefs": [cite(r) for r in agent.selectedRefs or []],
        "todos": todos,
        "steps": agent.steps,
        "semantic": semantic_view(review).model_dump(),
    }


def semantic_view(review: ContractReview) -> SemanticView:
    stored = (review.agent_state or {}).get("semantic")
    if not stored:
        return prepare(review.pages)
    view = SemanticView.model_validate(stored)
    # Attach only known demo rules, by page AND source span, not just rule number.
    opposite = {"exempt": "R-DEMO-02", "owner": "R-DEMO-01"}
    for reading in view.readings:
        snippet = view.snippets[reading.ref - 1]
        rule = opposite.get(reading.label)
        if rule and any(
            f["rule_version"] == "v0.1-demo"
            and f["rule_id"] == rule
            and f["page"] == snippet.page
            and snippet.text in f["quote"]
            for f in review.findings
        ):
            reading.ruleMismatch = rule
    return view
