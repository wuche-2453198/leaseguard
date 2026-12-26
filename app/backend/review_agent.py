"""Review checkpoints and bounded guidance. Callers own DB transactions and short provider leases."""

import time
import re
from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from agent import risks
from agent.guidance import Inventory, assist
from agent.priority import Metrics
from agent.semantic import prepare
from agent.tools import AMOUNT
from agent.workflow import advance, start
from contracts.orchestration import (
    AnswerQuestion,
    Decision,
    Event,
    Rejected,
    RequestGuidance,
    ResolveDeposit,
)
from contracts.risks import RiskScan
from contracts.semantic import SemanticView

from .documents import split_clauses
from .models import ContractReview

GUIDANCE_LEASE_SECONDS = 45
# Only these old markers make guidance.assist() refuse to run again. Keep ask_*/answered_* history.
_GUIDANCE_GUARDS = frozenset(
    {"plan_guidance", "no_guidance", "guidance_skipped_budget", "gap_not_supported"}
)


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
    # Selecting a deposit must not trigger a calculation.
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


@dataclass(frozen=True)
class GuidanceTicket:
    token: str
    request: RequestGuidance
    mode: str


def _is_current(review: ContractReview, decision: Decision, command) -> bool:
    return (
        review.status == "completed"
        and not review.confirmed_at
        and not any(page.get("needs_review") for page in review.pages)
        and decision.review.caseId == str(review.case_id)
        and decision.review.contractVersion == review.revision
        and decision.agent.runId == command.runId
        and decision.inputRev == command.inputRev
        and decision.progressRev == command.expectedProgressRev
    )


def reserve_guidance(review: ContractReview, command: RequestGuidance) -> GuidanceTicket | None:
    """Deduplicate first, then validate and lease one short inference slot. None means replay."""
    state = review.agent_state or {}
    if "decision" not in state or review.status != "completed":
        raise Rejected("stale")
    previous = state.get("guidanceReceipts", {}).get(command.requestId)
    if previous is not None:
        if previous != command.model_dump():
            raise Rejected("request_conflict")
        return None
    decision = Decision.model_validate(state["decision"])
    if not _is_current(review, decision, command):
        raise Rejected("stale")
    lease = state.get("guidanceLease")
    if lease and lease.get("until", 0) > time.time():
        raise Rejected("guidance_busy")
    guide = decision.agent.guidance
    if guide is not None and guide.status == "asking":
        raise Rejected("guidance_asking")
    mode = "provider" if command.syntheticConsent else "rules"
    token = uuid4().hex
    if mode == "provider":
        # Local rules run inside the caller's short transaction; only remote calls need a lease.
        review.agent_state = {
            **state,
            "guidanceLease": {"token": token, "until": time.time() + GUIDANCE_LEASE_SECONDS},
        }
    return GuidanceTicket(token=token, request=command, mode=mode)


def release_guidance(review: ContractReview, token: str) -> bool:
    """Drop only the lease owned by this attempt; the checkpoint and receipts stay untouched."""
    state = dict(review.agent_state or {})
    if state.get("guidanceLease", {}).get("token") != token:
        return False
    state.pop("guidanceLease", None)
    review.agent_state = state
    return True


def generate_guidance(ticket: GuidanceTicket, raw: dict) -> tuple[Decision, Metrics]:
    """Reuse guidance.assist on a private copy, outside any database transaction."""
    request = ticket.request
    decision = Decision.model_validate(raw)
    agent = decision.agent
    if (
        agent.runId != request.runId
        or decision.inputRev != request.inputRev
        or decision.progressRev != request.expectedProgressRev
    ):
        raise Rejected("stale")
    regenerating = agent.guidance is not None or any(
        step in _GUIDANCE_GUARDS for step in agent.steps
    )
    if regenerating:
        # Clear the old tree and the guard markers that would stop assist(); keep history.
        agent.guidance = None
        agent.steps = [step for step in agent.steps if step not in _GUIDANCE_GUARDS]
    metrics = Metrics()
    assist(decision, request.goal, ticket.mode, Inventory(), metrics)
    return decision, metrics


def store_guidance(
    review: ContractReview,
    ticket: GuidanceTicket,
    updated: Decision,
    metrics: Metrics,
) -> str:
    """Write back only if the lease and every version still match. Returns stored|none."""
    state = dict(review.agent_state or {})
    lease = state.pop("guidanceLease", None)
    if ticket.mode == "provider" and (lease or {}).get("token") != ticket.token:
        raise Rejected("replaced")
    decision = Decision.model_validate(state["decision"])
    request = ticket.request
    if not _is_current(review, decision, request):
        raise Rejected("stale")
    if (
        updated.agent.runId != decision.agent.runId
        or updated.inputRev != decision.inputRev
        or updated.progressRev != decision.progressRev
    ):
        raise Rejected("stale")
    # A real provider call must be receipted even when it yields no question, so a retry
    # with the same requestId never sends the synthetic goal out a second time.
    provider_attempted = ticket.mode == "provider" and metrics.outcome not in (
        "skipped",
        "unconfigured",
    )
    if updated.agent.guidance is None and not provider_attempted:
        review.agent_state = state
        return "none"
    updated.progressRev = decision.progressRev + 1
    review.agent_state = {
        **state,
        "decision": updated.model_dump(mode="json"),
        "guidanceReceipts": {
            **state.get("guidanceReceipts", {}),
            request.requestId: request.model_dump(),
        },
    }
    return "stored"


def guidance_audit(ticket: GuidanceTicket, updated: Decision, metrics: Metrics) -> dict:
    """Sanitized telemetry: never the goal text, raw model reply, or provider settings."""
    guide = updated.agent.guidance
    if guide is not None:
        source, gap, tool = guide.source, guide.gap, guide.tool
    else:
        source = "rules"
        if ticket.mode == "provider":
            source = "fallback" if "guidance_fallback" in updated.agent.steps else "provider"
        gap = tool = None
    return {
        "source": source,
        "provider_outcome": metrics.outcome,
        "gap": gap,
        "tool": tool,
    }


def answer_guidance(review: ContractReview, command: AnswerQuestion) -> bool:
    """Deduplicate, then let engine.advance consume the answer with an empty inventory."""
    state = review.agent_state or {}
    if "decision" not in state or review.status != "completed":
        raise Rejected("stale")
    previous = state.get("guidanceReceipts", {}).get(command.requestId)
    if previous is not None:
        if previous != command.model_dump():
            raise Rejected("request_conflict")
        return False
    decision = Decision.model_validate(state["decision"])
    if not _is_current(review, decision, command):
        raise Rejected("stale")
    updated = advance(decision, command, inventory=[])
    review.agent_state = {
        **state,
        "decision": updated.model_dump(mode="json"),
        "guidanceReceipts": {
            **state.get("guidanceReceipts", {}),
            command.requestId: command.model_dump(),
        },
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
    lease = state.get("semanticLease", {})
    if lease.get("action") == "review_risks" and lease["until"] > time.time():
        risk_scan = RiskScan(status="running").model_dump()
    else:
        risk_scan = state.get("riskScan")
        if not risk_scan or risk_scan.get("retry"):
            preview = risk_inputs(review).view.model_dump()
            if risk_scan and preview["status"] == "ready":
                preview.update(status="fallback", retry=True, reason=risk_scan["reason"])
            risk_scan = preview
    result = {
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
        "guidance": agent.guidance.model_dump() if agent.guidance else None,
        "semantic": semantic_view(review).model_dump(),
        "riskScan": risk_scan,
    }
    # A tenant may need to sum several deposits (rent + utilities + furniture).
    # The override is explicit and only applies while the original conflict todo
    # is still unresolved; editing the text or re-planning discards it.
    override = state.get("depositOverride")
    if override and decision.review.depositFen is None:
        result["depositFen"] = int(override.get("amountFen", 0))
        result["depositRef"] = " + ".join(
            str(ref.get("text", "")) for ref in override.get("refs", [])[:6]
        )
        result["selectedOptionId"] = "+".join(override.get("optionIds", []))
        result["todos"] = [
            todo for todo in result["todos"] if todo.get("id") != override.get("todoId")
        ]
        result["status"] = "ready"
        result["reason"] = "deposit_resolved"
    return result


def risk_inputs(review: ContractReview) -> risks.Inputs:
    return risks.prepare(review.pages, split_clauses(review.pages), review.findings or [])


def semantic_view(review: ContractReview) -> SemanticView:
    stored = (review.agent_state or {}).get("semantic")
    if not stored:
        return prepare(review.pages)
    view = SemanticView.model_validate(stored)
    # Attach only known rule IDs, by page AND source span, not just rule number.
    # Keep the legacy demo IDs so historical reviews retain their mismatch hints.
    opposite = {
        "exempt": {"R-LEASE-02", "R-DEMO-02"},
        "owner": {"R-LEASE-01", "R-DEMO-01"},
    }
    for reading in view.readings:
        snippet = view.snippets[reading.ref - 1]
        rules = opposite.get(reading.label, set())
        reading.ruleMismatch = next(
            (
                f["rule_id"]
                for f in (review.agent_state or {}).get("originalFindings", review.findings)
                if f["rule_id"] in rules
                and f["page"] == snippet.page
                and _semantic_snippet_in_quote(snippet.text, f["quote"])
            ),
            None,
        )
    return view


def _semantic_snippet_in_quote(snippet_text: str, quote: str) -> bool:
    """Match a redacted semantic snippet against a rule finding's original quote."""
    target = re.sub(r"押金金额#\d+", "押金金额#", snippet_text.strip())
    for part in re.split(r"[。！？；;\n]", quote):
        part = re.sub(r"^第[一二三四五六七八九十\d]+条\s*", "", part.strip())
        part = re.sub(r"押金金额#\d+", "押金金额#", AMOUNT.sub("押金金额#", part))
        if target == part:
            return True
    return False
