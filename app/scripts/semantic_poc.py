"""Run only the fixed synthetic sample set. No raw replies, tenant files or secrets in output."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from agent import provider
from agent.priority import Metrics
from agent.semantic import prepare, step
from backend.documents import extract_fields, extract_pages, split_clauses
from backend.rules import DEMO_RULES, parse_rule_document, review_contract

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {
    "allow": ("第一条 退租时自然损耗可从押金中扣除。", ["deduct"], []),
    "negate": ("第一条 退租时自然损耗不得从押金中扣除。", ["exempt"], []),
    "opposite": (
        "第一条 自然损耗允许扣款。第二条 自然损耗不得扣款。",
        ["deduct", "exempt"],
        [[1, 2]],
    ),
    "repair": (
        "第一条 固定设施维修费由出租方承担。第二条 同一固定设施维修费由乙方承担。",
        ["owner", "tenant"],
        [[1, 2]],
    ),
    "separate": (
        "第一条 结构维修费由甲方承担。第二条 租客人为损坏的维修费由乙方承担。",
        ["owner", "tenant"],
        [],
    ),
    "dual": (
        (ROOT / "demo/演示上传文件/01_合同审查/模型建议合同-语义冲突.txt").read_text(encoding="utf-8"),
        ["amount", "deduct", "amount", "exempt"],
        [[1, 3], [2, 4]],
    ),
}


# Frozen after the prompt revision. Labels are only used in the comparison below.
HOLDOUT = {
    "waiver": ("因正常使用造成的自然磨损，承租人无须支付赔偿。", ["exempt"], []),
    "undecided": ("退租时正常损耗的费用承担方式由双方另行协商。", ["unclear"], []),
    "same_amount": ("合同押金为1800元。附件约定保证金为1,800元。", ["amount", "amount"], []),
    "reversed": (
        "退房时正常磨损不得向租客收费。补充约定退房时正常磨损由承租人赔偿。",
        ["exempt", "deduct"],
        [[1, 2]],
    ),
    "conditional": (
        "非人为损坏的水管维修由房东承担。租客人为损坏的水管维修由租客承担。",
        ["owner", "tenant"],
        [],
    ),
}


def record(name, sample):
    text, labels, pairs = sample
    pages = extract_pages(text.encode(), "text/plain", "synthetic.txt")
    baseline = review_contract(
        pages, split_clauses(pages), extract_fields(pages), parse_rule_document(DEMO_RULES)
    )
    view = prepare(pages)
    metric = Metrics()
    result = step(view, None, metric)
    observed = [r.label for r in result.readings]
    conflicts = sorted([c.first, c.second] for c in result.conflicts)
    row = {
        "sample": name,
        "rules": [r["rule_id"] for r in baseline["findings"]],
        "expected": [labels, pairs],
        "observed": [observed, conflicts],
        "match": labels == observed and pairs == conflicts,
        "metrics": asdict(metric),
        "question": result.question.id if result.question else None,
        "branches": [],
    }
    if name == "dual" and result.question:
        for answer in ["yes", "no"]:
            m = Metrics()
            follow = step(result, answer, m)
            row["branches"].append(
                {
                    "answer": answer,
                    "metrics": asdict(m),
                    "next": follow.question.id if follow.question else None,
                }
            )
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        required=True,
        help="Use Tongji quota for the selected synthetic set",
    )
    parser.add_argument("--holdout", action="store_true")
    args = parser.parse_args()
    selected = HOLDOUT if args.holdout else SAMPLES
    print(
        json.dumps(
            {"model": provider.TONGJI_MODEL, "cases": [record(n, s) for n, s in selected.items()]},
            indent=2,
            ensure_ascii=False,
        )
    )
