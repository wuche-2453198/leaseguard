"""B: pure reconciliation logic. Simulated claims have already been classified by a person."""

from ..errors import DomainError
from ..schema import Case


def calculate(case: Case) -> Case:
    s = case.snapshot
    if case.review.depositFen is None:
        raise DomainError("missing_deposit", "押金缺失或有歧义，请先补齐合同字段。")
    upper = max(
        0, case.review.depositFen - sum(c.amountFen for c in case.claims if c.support == "full")
    )
    lower = max(0, upper - sum(c.amountFen for c in case.claims if c.support == "partial"))
    s.rangeFen = [lower, upper]
    s.reconVersion = s.inputRev
    s.nextAction = "assemble" if s.confirmedVersion == s.reconVersion else "confirm"
    return case
