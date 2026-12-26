"""Offline deterministic probe. Synthetic demo documents only. Run from app/."""

import json
from pathlib import Path
from uuid import UUID

from agent.tools import AMOUNT, decimal_amount
from backend.documents import extract_fields, extract_pages, split_clauses
from backend.models import ContractReview
from backend.review_agent import plan, public_plan, resolve
from backend.rules import DEMO_RULES, parse_rule_document, review_contract
from contracts.orchestration import ResolveDeposit

DEMO = Path(__file__).resolve().parents[1] / "demo"


def replay(name, pages):
    fields = extract_fields(pages)
    result = review_contract(pages, split_clauses(pages), fields, parse_rule_document(DEMO_RULES))
    review = ContractReview(
        status="completed", case_id=UUID(int=1), pages=pages, revision=1, fields=fields
    )
    plan(review)
    state = public_plan(review)
    # Keep the historical first-hit comparator separate from current conflict handling.
    first = AMOUNT.search("\n".join(p["text"] for p in pages))
    record = {
        "sample": name,
        "firstMatchYuan": float(decimal_amount(first[1])) if first else None,
        "rules": [f["rule_id"] for f in result["findings"]],
        "depositFen": state.get("depositFen"),
        "reason": state["reason"],
        "todos": [t["kind"] for t in state.get("todos", [])],
        "steps": state.get("steps", []),
    }
    if "resolve_deposit" in record["todos"]:
        task = next(t for t in state["todos"] if t["kind"] == "resolve_deposit")
        record["candidatesFen"] = [o["amountFen"] for o in task["options"]]
        # Scripted tenant choice, never an automatic preference for the second amount.
        action = ResolveDeposit(
            action="resolve_deposit",
            requestId="poc-1",
            runId=state["runId"],
            inputRev=state["inputRev"],
            expectedProgressRev=state["progressRev"],
            todoId=task["id"],
            optionId=task["options"][1]["id"],
        )
        resolve(review, action)
        selected = public_plan(review)
        record["afterChoiceFen"] = selected["depositFen"]
        record["remaining"] = [t["kind"] for t in selected["todos"]]
        record["duplicateChangedState"] = resolve(review, action)
    return record


def run():
    demo = (DEMO / "演示上传文件/01_合同审查/主流程合同-3500元.txt").read_text(encoding="utf-8")
    inputs = {
        "original": demo,
        "negation": demo.replace("自然损耗可从", "自然损耗不得从"),
        "supplement": (DEMO / "演示上传文件/01_合同审查/Agent双押金合同-6200与6500元.txt").read_text(encoding="utf-8"),
        "repeat": "押金为2,500.50元。保证金为2500.50元。",
        "missing": "月租5000元，押金金额另议。",
        "over-limit": "甲" * 12001 + "押金为3500元。",
    }
    rows = [
        replay(name, extract_pages(text.encode(), "text/plain", "case.txt"))
        for name, text in inputs.items()
    ]
    pdf = (DEMO / "演示上传文件/01_合同审查/主流程合同-3500元.pdf").read_bytes()
    rows.append(replay("pdf", extract_pages(pdf, "application/pdf", "演示上传文件/01_合同审查/主流程合同-3500元.pdf")))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
