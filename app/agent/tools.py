"""A: narrow, deterministic baseline for synthetic plain-text clauses."""

import re
from decimal import Decimal

from contracts.review import Risk

AMOUNT = re.compile(
    r"(?:押金|保证金)\s*(?:为|是|共计|[：:])?\s*(?:人民币)?\s*[¥￥]?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*元"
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


def extract(text: str) -> tuple[int | None, str | None, str | None]:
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
    return amount, source, clause


def extract_candidates(text: str):
    """Preserve source spans (Unicode code points, end exclusive), group identical amounts."""
    from contracts.orchestration import Candidate, Citation

    amounts: dict[int, list[Citation]] = {}
    for sentence in re.finditer(r"[^。！？\n]+[。！？]?", text):
        raw = sentence.group()
        line = raw.strip()
        start = sentence.start() + len(raw) - len(raw.lstrip())
        for match in AMOUNT.finditer(line):
            digits = match[1].replace(",", "")
            if len(digits) > 19 or (fen := int(Decimal(digits) * 100)) > 999_999_999_999:
                raise ValueError("invalid_amount")
            ref = Citation(start=start, end=start + len(line), text=line)
            refs = amounts.setdefault(fen, [])
            if not refs or refs[-1] != ref:
                refs.append(ref)
    return [
        Candidate(id=f"opt-{i}", amountFen=amount, refs=refs)
        for i, (amount, refs) in enumerate(amounts.items(), 1)
    ]
