"""Deterministic local orchestration. Tools receive no storage or network capabilities."""

from collections.abc import Callable
from dataclasses import dataclass

from contracts.review import Review, Risk

from .engine import advance
from .tools import classify, extract

__all__ = ["Run", "Tools", "advance", "review_text", "run", "start"]


@dataclass(frozen=True)
class Tools:
    extract: Callable[[str], tuple[int | None, str | None, str | None]] = extract
    classify: Callable[[str | None], Risk] = classify


@dataclass(frozen=True)
class Run:
    review: Review
    steps: tuple[str, ...]


def run(text: str, case_id: str, *, tools: Tools = Tools(), budget: int = 2) -> Run:
    """Extract once, verify citations, then classify. Fail closed on uncertainty."""
    if not text.strip() or len(text) > 12000 or not case_id:
        raise ValueError("需要案件号和 1 至 12000 字的非空合成条款。")
    steps = []
    amount = source = clause = None
    risk: Risk = "review"
    try:
        if budget < 1:
            steps.append("budget_exhausted")
        else:
            steps.append("extract")
            amount, source, clause = tools.extract(text)
            if (
                amount is None
                or type(amount) is not int
                or not (0 <= amount <= 999_999_999_999)
                or not source
                or source not in text
            ):
                amount = source = None
                steps.append("check_deposit")
            if not clause or clause not in text:
                clause = None
                steps.append("check_clause")
            elif budget < 2:
                steps.append("budget_exhausted")
            else:
                steps.append("classify")
                risk = tools.classify(clause)
    except TimeoutError:
        steps.append("tool_timeout")
    steps.append("manual_review" if risk == "review" or amount is None else "completed")
    return Run(
        Review(
            caseId=case_id,
            contractVersion=1,
            depositFen=amount,
            depositRef=source,
            clauseRef=clause,
            ruleVersion="demo-2",
            risk=risk,
            coverage="complete" if amount is not None and clause else "partial",
        ),
        tuple(steps),
    )


def review_text(text: str, case_id: str) -> Review:
    return run(text, case_id).review


def start(text, case_id, run_id, event, *, tools=Tools(), **kwargs):
    """Start the constrained workflow; run() above stays the fixed PoC control."""
    from .engine import start as begin

    return begin(text, case_id, run_id, event, tools, **kwargs)
