"""A: narrow, deterministic baseline for synthetic plain-text clauses."""

import re
from decimal import Decimal

from ..schema import Review, Risk

AMOUNT = re.compile(
    r"押金\s*(?:为|是|共计|[：:])?\s*(?:人民币)?\s*[¥￥]?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*元"
)


def classify(clause: str | None) -> Risk:
    # Limit a decision to the phrase that mentions wear. Do not inherit a
    # negation or a responsible party from an unrelated adjoining phrase.
    parts = [p for p in re.split("[，,；;但]", clause or "") if "自然损耗" in p]
    if len(parts) != 1:
        return "review"
    phrase = parts[0]
    if not re.search("乙方|承租人", phrase) or re.search("甲方|出租人|双方|并非|不得不", phrase):
        return "review"
    if re.search("无需赔偿|不承担|不负责赔偿|不应赔偿|无须赔偿", phrase):
        return "clear"
    if re.search("不|未|除外|例外|另议|视情况", phrase):
        return "review"
    if re.search("承担赔偿|须赔偿|应赔偿", phrase):
        return "hit"
    return "review"


def review_text(text: str, case_id: str) -> Review:
    lines = [s.strip() for s in re.findall(r"[^。！？\n]+[。！？]?", text) if s.strip()]
    deposits = [
        (int(Decimal(match[1].replace(",", "")) * 100), line)
        for line in lines
        for match in AMOUNT.finditer(line)
        if len(match[1]) < 20
    ]
    amount, source = None, None
    if len({a for a, _ in deposits}) == 1 and deposits[0][0] <= 999_999_999_999:
        amount, source = deposits[0]
    clauses = [line for line in lines if "自然损耗" in line]
    clause = clauses[0] if len(clauses) == 1 else None
    return Review(
        caseId=case_id,
        contractVersion=1,
        depositFen=amount,
        depositRef=source,
        clauseRef=clause,
        ruleVersion="demo-2",
        risk=classify(clause),
        coverage="complete" if amount is not None and clause else "partial",
    )
