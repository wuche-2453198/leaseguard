from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import RuleVersion


RULES_DIR = Path(__file__).resolve().parents[1] / "rules"
CURRENT_VERSION = "v0.2"
LEASE_RULES = (RULES_DIR / "lease-v0.2.yaml").read_text(encoding="utf-8")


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
    basis: 演示规则，仅用于原型流程。
  - id: R-DEMO-02
    title: 押金与自然损耗一并扣除
    risk_level: high
    match:
      any_keywords: ["自然损耗", "正常磨损"]
      require_keywords: ["扣除", "押金"]
    why: 条款未区分人为损坏和正常使用产生的磨损。
    suggestion: 明确正常使用磨损不属于押金扣除范围。
    evidence: ["交房清单", "入住时各区域照片或视频", "退租时对照记录"]
    basis: 演示规则，仅用于原型流程。
  - id: R-DEMO-03
    title: 提前解约同时没收押金并收取违约金
    risk_level: medium
    match:
      any_keywords: ["押金不予退还", "押金不退"]
      require_keywords: ["违约金", "提前解除"]
    why: 两项责任叠加后，租客需要核对总金额是否明显高于可能损失。
    suggestion: 约定提前通知期限，并明确押金抵扣实际损失后的结算方法。
    evidence: ["提前通知记录", "实际损失凭证", "同类房源租金记录"]
    basis: 演示规则，仅用于原型流程。
"""


class RuleDocumentError(ValueError):
    pass


_MATCH_KEYS = {
    "any_keywords",
    "all_keywords",
    "require_keywords",
    "require_any_keywords",
    "exclude_keywords",
}
_SENTENCE_SPLIT = re.compile(r"[。；;！!？?\n]+")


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
        unknown = sorted(set(rule["match"]) - _MATCH_KEYS)
        if unknown:
            raise RuleDocumentError(f"规则 {rule_id} 的 match 含未知字段：{', '.join(unknown)}")
        if not any(key in rule["match"] for key in ("any_keywords", "all_keywords")):
            raise RuleDocumentError(f"规则 {rule_id} 需要 any_keywords 或 all_keywords")
        for key in (
            "any_keywords",
            "all_keywords",
            "require_keywords",
            "require_any_keywords",
            "exclude_keywords",
        ):
            if key in rule["match"] and not isinstance(rule["match"][key], list):
                raise RuleDocumentError(f"规则 {rule_id} 的 {key} 必须是列表")
        for key in _MATCH_KEYS & set(rule["match"]):
            values = rule["match"][key]
            if not values:
                raise RuleDocumentError(f"规则 {rule_id} 的 {key} 不能为空")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise RuleDocumentError(f"规则 {rule_id} 的 {key} 必须是非空字符串列表")
    return document


def _matches_sentence(text: str, match: dict[str, Any]) -> bool:
    lowered = text.lower()
    any_words = [str(item).lower() for item in match.get("any_keywords", [])]
    all_words = [str(item).lower() for item in match.get("all_keywords", [])]
    required_words = [str(item).lower() for item in match.get("require_keywords", [])]
    required_any_words = [str(item).lower() for item in match.get("require_any_keywords", [])]
    excluded_words = [str(item).lower() for item in match.get("exclude_keywords", [])]
    if excluded_words and any(word in lowered for word in excluded_words):
        return False
    if any_words and not any(word in lowered for word in any_words):
        return False
    if all_words and not all(word in lowered for word in all_words):
        return False
    if required_words and not all(word in lowered for word in required_words):
        return False
    if required_any_words and not any(word in lowered for word in required_any_words):
        return False
    return True


def _matches(text: str, match: dict[str, Any]) -> bool:
    """Apply exclusions to the same sentence that contains a positive match.

    A clause can contain several numbered or punctuated sentences. Applying an
    exclusion from an unrelated sentence would hide a real risk, so each
    sentence is evaluated independently and any matching sentence fires.
    """
    sentences = [part.strip() for part in _SENTENCE_SPLIT.split(text) if part.strip()]
    return any(_matches_sentence(sentence, match) for sentence in (sentences or [text]))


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
                    "suggestion": f"系统未自动识别到{required['label']}，请核对合同原文；如确实没有约定，再与出租方协商补充并写入合同。",
                }
            )
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda item: (order[item["risk_level"]], -item["confidence"]))
    return {
        "findings": findings,
        "missing_terms": missing_terms,
        "revision_letter": revision_letter(findings, missing_terms),
        "rule_version": rule_document["version"],
        "disclaimer": "结果为规则整理与提示。",
    }


_CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _clause_rank(locator: str) -> int:
    """Sort revision items in contract-clause order, not rule-id order."""
    match = re.search(r"第([一二三四五六七八九十百零〇0-9]+)条", locator or "")
    if not match:
        return 10**6
    value = match.group(1)
    if value.isdigit():
        return int(value)
    total = 0
    current = 0
    for char in value:
        if char in _CN_DIGITS:
            current = _CN_DIGITS[char]
        elif char == "十":
            total += (current or 1) * 10
            current = 0
        elif char == "百":
            total += (current or 1) * 100
            current = 0
    return total + current


def revision_letter(findings: list[dict], missing_terms: list[dict]) -> str:
    revision_lines = ["请重点核对并修改以下条款："]
    ordered = sorted(
        findings,
        key=lambda item: (item.get("page", 0), _clause_rank(item.get("locator", "")), item.get("rule_id", "")),
    )
    for index, finding in enumerate(ordered, start=1):
        locator = finding["locator"]
        if finding["explanation_kind"] == "model_verified":
            locator = "、".join(
                c["locator"] if "段落" in c["locator"] else f"第{c['page']}页 {c['locator']}"
                for c in [finding, *finding["related"]]
            )
        revision_lines.append(
            f"{index}. {locator}：{finding['title']}。建议修改为：{finding['suggestion']}"
        )
    if missing_terms:
        revision_lines.append("")
        revision_lines.append("以下必备条款系统未能自动识别，请核对合同原文后确认是否需要补充（不是直接要求补充）：")
        for item in missing_terms:
            revision_lines.append(f"- {item['label']}（待核对）：{item['suggestion']}")
    if len(revision_lines) == 1:
        revision_lines.append("本次审查未发现需要修改的条款，请继续人工核对完整合同。")
    return "\n".join(revision_lines)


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
    # 旧库的内置版本可能带有演示指标，不用它们衡量运营人员提交的样例。
    if previous and previous.created_by_id is not None and previous.metrics:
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
    ensure_current_rule(db)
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
        legal_basis="用于原型演示。",
        regression_set=[],
        activated_at=version_now(),
    )
    db.add(version)
    db.flush()
    return version


def ensure_current_rule(db: Session) -> RuleVersion:
    """Seed the source-backed built-in version once; keep the old demo row intact."""
    existing = db.scalar(
        select(RuleVersion).where(RuleVersion.version == CURRENT_VERSION, RuleVersion.city == "上海")
    )
    if existing:
        if existing.created_by_id is not None or existing.yaml_text != LEASE_RULES:
            raise RuleDocumentError(
                f"内置规则版本 {CURRENT_VERSION} 已被其他内容占用，请使用新的版本号"
            )
        return existing
    ensure_demo_rule(db)
    document = parse_rule_document(LEASE_RULES)
    day = str(document.get("effective_date", date.today().isoformat()))
    older = db.scalars(
        select(RuleVersion).where(
            RuleVersion.city == "上海",
            RuleVersion.status == "released",
            RuleVersion.effective_date <= day,
        )
    ).all()
    for row in older:
        row.status = "superseded"
    version = RuleVersion(
        version=document["version"],
        city=document.get("city", "上海"),
        effective_date=day,
        status="released",
        yaml_text=LEASE_RULES,
        change_note="补充有法规依据的正式内置规则：维修、押金、正常损耗、提前解约、腾退、单方调整、催告、转租、非居住空间和进入房屋，并支持否定/例外排除。",
        legal_basis=(
            "《住房租赁条例》（国务院令第812号）第7、9、10、12条；"
            "《中华人民共和国民法典》第543、584、585、591、710、711、712、713、714、716、722条。"
        ),
        regression_set=[],
        activated_at=version_now(),
    )
    db.add(version)
    db.flush()
    return version


def version_now():
    from .security import utcnow

    return utcnow()
