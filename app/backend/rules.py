from __future__ import annotations

from datetime import date
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import RuleVersion


DEMO_RULES = """version: v0.1-demo
city: 上海
effective_date: "2026-01-01"
required_fields:
  - key: deposit
    label: 押金金额
  - key: deposit_return_time
    label: 押金返还时间
  - key: repair
    label: 维修责任
rules:
  - id: R-DEMO-01
    title: 维修责任全部由承租方承担
    risk_level: high
    match:
      any_keywords: ["一切维修费用", "所有维修费用", "维修费用均由乙方"]
    why: 该表述可能把房屋主体和固定设施的自然损坏也交给租客承担。
    suggestion: 区分租客使用不当造成的损坏与房屋主体、固定设施原有故障。
    evidence: ["入住时设施状态记录", "故障发生时的照片或报修记录"]
    basis: 演示规则，仅用于原型流程，不构成法律意见。
  - id: R-DEMO-02
    title: 押金与自然损耗一并扣除
    risk_level: high
    match:
      any_keywords: ["自然损耗", "正常磨损"]
      require_keywords: ["扣除", "押金"]
    why: 条款未区分人为损坏和正常使用产生的磨损。
    suggestion: 明确正常使用磨损不属于押金扣除范围。
    evidence: ["交房清单", "入住时各区域照片或视频", "退租时对照记录"]
    basis: 演示规则，仅用于原型流程，不构成法律意见。
  - id: R-DEMO-03
    title: 提前解约同时没收押金并收取违约金
    risk_level: medium
    match:
      any_keywords: ["押金不予退还", "押金不退"]
      require_keywords: ["违约金", "提前解除"]
    why: 两项责任叠加后，租客需要核对总金额是否明显高于可能损失。
    suggestion: 约定提前通知期限，并明确押金抵扣实际损失后的结算方法。
    evidence: ["提前通知记录", "实际损失凭证", "同类房源租金记录"]
    basis: 演示规则，仅用于原型流程，不构成法律意见。
"""


class RuleDocumentError(ValueError):
    pass


def parse_rule_document(yaml_text: str) -> dict[str, Any]:
    try:
        document = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        raise RuleDocumentError(f"YAML 无法解析：{exc}") from exc
    if not isinstance(document, dict):
        raise RuleDocumentError("规则文档顶层必须是对象")
    if not document.get("version") or not isinstance(document.get("version"), str):
        raise RuleDocumentError("缺少版本号")
    rules = document.get("rules")
    if not isinstance(rules, list) or not rules:
        raise RuleDocumentError("至少需要一条规则")
    seen: set[str] = set()
    required = {"id", "title", "risk_level", "match", "why", "suggestion", "basis"}
    for index, rule in enumerate(rules, start=1):
        if not isinstance(rule, dict):
            raise RuleDocumentError(f"第 {index} 条规则必须是对象")
        missing = sorted(required - set(rule))
        if missing:
            raise RuleDocumentError(f"第 {index} 条规则缺少字段：{', '.join(missing)}")
        rule_id = str(rule["id"])
        if rule_id in seen:
            raise RuleDocumentError(f"规则编号重复：{rule_id}")
        seen.add(rule_id)
        if rule["risk_level"] not in {"high", "medium", "low"}:
            raise RuleDocumentError(f"规则 {rule_id} 的风险等级无效")
        if not isinstance(rule["match"], dict):
            raise RuleDocumentError(f"规则 {rule_id} 的 match 必须是对象")
        if not any(key in rule["match"] for key in ("any_keywords", "all_keywords")):
            raise RuleDocumentError(f"规则 {rule_id} 需要 any_keywords 或 all_keywords")
        for key in ("any_keywords", "all_keywords", "require_keywords"):
            if key in rule["match"] and not isinstance(rule["match"][key], list):
                raise RuleDocumentError(f"规则 {rule_id} 的 {key} 必须是列表")
    return document


def _matches(text: str, match: dict[str, Any]) -> bool:
    lowered = text.lower()
    any_words = [str(item).lower() for item in match.get("any_keywords", [])]
    all_words = [str(item).lower() for item in match.get("all_keywords", [])]
    required_words = [str(item).lower() for item in match.get("require_keywords", [])]
    if any_words and not any(word in lowered for word in any_words):
        return False
    if all_words and not all(word in lowered for word in all_words):
        return False
    if required_words and not all(word in lowered for word in required_words):
        return False
    return True


def review_contract(
    pages: list[dict[str, Any]],
    clauses: list[dict[str, Any]],
    fields: dict[str, Any],
    rule_document: dict[str, Any],
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    for clause in clauses:
        for rule in rule_document["rules"]:
            if _matches(clause["quote"], rule["match"]):
                confidence = round(min(0.99, max(0.0, clause.get("confidence", 0.0) * 0.98)), 4)
                findings.append(
                    {
                        "rule_id": rule["id"],
                        "title": rule["title"],
                        "risk_level": rule["risk_level"],
                        "locator": clause["locator"],
                        "page": clause["page"],
                        "quote": clause["quote"],
                        "confidence": confidence,
                        "why": rule["why"],
                        "suggestion": rule["suggestion"],
                        "evidence": rule.get("evidence", []),
                        "basis": rule["basis"],
                        "rule_version": rule_document["version"],
                        "explanation_kind": "rule_template",
                    }
                )
    missing_terms = []
    for required in rule_document.get("required_fields", []):
        if required["key"] not in fields:
            missing_terms.append(
                {
                    "key": required["key"],
                    "label": required["label"],
                    "suggestion": f"请与出租方补充确认{required['label']}，以书面形式写入合同。",
                }
            )
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda item: (order[item["risk_level"]], -item["confidence"]))
    revision_lines = ["请补充或修改以下条款："]
    for index, finding in enumerate(findings, start=1):
        revision_lines.append(
            f"{index}. {finding['locator']}：{finding['title']}。建议修改为：{finding['suggestion']}"
        )
    for item in missing_terms:
        revision_lines.append(f"- 补充{item['label']}。{item['suggestion']}")
    if len(revision_lines) == 1:
        revision_lines.append("当前演示规则未发现需要修改的条款，请继续人工核对完整合同。")
    return {
        "findings": findings,
        "missing_terms": missing_terms,
        "revision_letter": "\n".join(revision_lines),
        "rule_version": rule_document["version"],
        "disclaimer": "结果为规则整理与提示，不构成法律意见。",
    }


def regression_metrics(yaml_text: str, samples: list[dict[str, Any]]) -> tuple[dict[str, float], dict[str, Any]]:
    document = parse_rule_document(yaml_text)
    true_positive = false_positive = false_negative = 0
    failures: list[dict[str, Any]] = []
    for index, sample in enumerate(samples, start=1):
        text = str(sample.get("text", ""))
        expected = {str(item) for item in sample.get("expected_rule_ids", [])}
        actual = {
            str(rule["id"])
            for rule in document["rules"]
            if _matches(text, rule["match"])
        }
        tp = len(expected & actual)
        fp = len(actual - expected)
        fn = len(expected - actual)
        true_positive += tp
        false_positive += fp
        false_negative += fn
        if fp or fn:
            failures.append(
                {
                    "sample": index,
                    "expected": sorted(expected),
                    "actual": sorted(actual),
                    "false_positive": sorted(actual - expected),
                    "false_negative": sorted(expected - actual),
                }
            )
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return (
        {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)},
        {"samples": len(samples), "failures": failures},
    )


def evaluate_regression(version: RuleVersion, db: Session) -> None:
    metrics, detail = regression_metrics(version.yaml_text, version.regression_set)
    previous = db.scalar(
        select(RuleVersion)
        .where(
            RuleVersion.city == version.city,
            RuleVersion.status.in_(("released", "superseded")),
            RuleVersion.id != version.id,
        )
        .order_by(RuleVersion.activated_at.desc().nullslast())
        .limit(1)
    )
    regressions: list[str] = []
    if previous and previous.metrics:
        for metric in ("recall", "precision", "f1"):
            if metrics[metric] + 1e-9 < float(previous.metrics.get(metric, 0)):
                regressions.append(metric)
    passed = (
        detail["samples"] > 0
        and metrics["recall"] >= 0.90
        and metrics["precision"] >= 0.85
        and not regressions
    )
    version.metrics = metrics
    version.regression_detail = {**detail, "passed": passed, "regressed_metrics": regressions}
    version.status = "regression_passed" if passed else "rejected"


def applicable_rule(db: Session, city: str = "上海", effective_on: str | None = None) -> RuleVersion:
    ensure_demo_rule(db)
    day = effective_on or date.today().isoformat()

    def pick(status: str) -> RuleVersion | None:
        return db.scalar(
            select(RuleVersion)
            .where(
                RuleVersion.city == city,
                RuleVersion.status == status,
                RuleVersion.effective_date <= day,
            )
            .order_by(RuleVersion.effective_date.desc(), RuleVersion.activated_at.desc().nullslast())
            .limit(1)
        )

    # 优先使用已发布且已生效的版本。若新版本提前发布但尚未到生效日期（旧版本已被
    # 标记为 superseded），回退到最近一个已生效的旧版本，避免出现“空窗期”导致审查失败。
    rule = pick("released") or pick("superseded")
    if not rule:
        raise RuleDocumentError(f"{city} 在 {day} 没有可用规则版本")
    return rule


def ensure_demo_rule(db: Session) -> RuleVersion:
    existing = db.scalar(
        select(RuleVersion).where(RuleVersion.version == "v0.1-demo", RuleVersion.city == "上海")
    )
    if existing:
        return existing
    document = parse_rule_document(DEMO_RULES)
    version = RuleVersion(
        version=document["version"],
        city=document.get("city", "上海"),
        effective_date=str(document.get("effective_date", "2026-01-01")),
        status="released",
        yaml_text=DEMO_RULES,
        change_note="内置演示规则，用于验证审查流程。",
        legal_basis="仅用于原型演示，不构成正式法律依据。",
        regression_set=[
            {
                "text": "房屋的一切维修费用均由乙方承担。",
                "expected_rule_ids": ["R-DEMO-01"],
            },
            {
                "text": "退租时自然损耗可从押金中扣除。",
                "expected_rule_ids": ["R-DEMO-02"],
            },
        ],
        metrics={"precision": 1.0, "recall": 1.0, "f1": 1.0},
        activated_at=version_now(),
    )
    db.add(version)
    db.flush()
    return version


def version_now():
    from .security import utcnow

    return utcnow()
