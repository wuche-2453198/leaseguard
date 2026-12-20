"""Source-backed v0.2 rules: matching, regression, seeding and end-to-end review."""

import pytest
from sqlalchemy import select

from backend.db import SessionLocal
from backend.main import issue_staff_account
from backend.models import RuleVersion
from backend.rules import (
    CURRENT_VERSION,
    RuleDocumentError,
    LEASE_REGRESSION,
    LEASE_RULES,
    _matches,
    applicable_rule,
    ensure_current_rule,
    evaluate_regression,
    parse_rule_document,
    regression_metrics,
)
from backend.tests.test_review_agent import _create_case, _register, submit


CONTRACT = "\n".join(
    [
        "第一条 月租金为3500元；押金为3500元，押金在退租验收后七日内返还。",
        "第二条 租赁期限一年，房屋的一切维修费用均由乙方承担。",
        "第三条 退租时自然损耗可从押金中扣除。",
        "第四条 如乙方提前解除合同，押金不予退还，并另行支付一个月租金作为违约金。",
        "第五条 乙方逾期未搬离的，甲方有权断水断电。",
        "第六条 提前退租的，乙方应支付剩余租期全部租金。",
        "第七条 厨房单独出租给乙方居住。",
    ]
)


def test_v02_document_regression_and_required_fields():
    document = parse_rule_document(LEASE_RULES)
    assert document["version"] == CURRENT_VERSION == "v0.2"
    assert len(document["rules"]) == 12
    assert [item["key"] for item in document["required_fields"]] == [
        "deposit",
        "deposit_return_time",
        "monthly_rent",
        "lease_term",
        "repair",
    ]
    assert len(LEASE_REGRESSION) == 75
    metrics, detail = regression_metrics(LEASE_RULES, LEASE_REGRESSION)
    assert metrics == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    assert detail == {"samples": 75, "failures": []}


def test_v02_negation_exception_and_require_any_matching():
    document = parse_rule_document(LEASE_RULES)
    rules = {rule["id"]: rule["match"] for rule in document["rules"]}
    assert _matches("退租时自然损耗可从押金中扣除。", rules["R-LEASE-02"])
    assert not _matches("退租时自然损耗不得从押金中扣除。", rules["R-LEASE-02"])
    assert not _matches("除自然损耗外，押金可扣除人为损坏费用。", rules["R-LEASE-02"])
    assert _matches("自然损耗由乙方承担。", rules["R-LEASE-03"])
    assert not _matches("自然损耗不由乙方承担。", rules["R-LEASE-03"])
    assert _matches("甲方有权随时进入房屋检查。", rules["R-LEASE-12"])
    assert not _matches("甲方进入房屋应提前通知乙方，经乙方同意后方可进入。", rules["R-LEASE-12"])
    assert _matches("租赁期内，甲方可随时进入房屋检查，无需提前通知。", rules["R-LEASE-12"])
    assert _matches("退租时自然损耗可从押金中扣除。甲方不得扣除自然损耗以外的费用。", rules["R-LEASE-02"])
    assert not _matches("租赁期满乙方搬离并交还钥匙后，甲方可更换门锁。", rules["R-LEASE-05"])
    assert _matches("厨房不得住人，但阳台可住人。", rules["R-LEASE-11"])
    assert not _matches("提前解除合同，押金不予退还，但无需支付违约金。", rules["R-LEASE-04"])
    assert _matches("甲方可随时进入房屋检查，无需提前通知乙方。", rules["R-LEASE-12"])


@pytest.mark.parametrize(
    "match_block",
    [
        "any_keywords: []",
        'any_keywords: [""]',
        "any_keywords: [123]",
        "any_keywords: [禁止养宠物]\n      require_any_keywords: []",
        "any_keywords: [禁止养宠物]\n      exlude_keywords: [除外]",
    ],
)
def test_parser_rejects_empty_non_string_and_unknown_match_fields(match_block):
    yaml_text = f"""version: v0.2-test
city: 上海
effective_date: "2026-12-21"
required_fields: []
rules:
  - id: R-TEST-01
    title: 测试规则
    risk_level: medium
    match:
      {match_block}
    why: 测试。
    suggestion: 测试。
    basis: 测试。
"""
    with pytest.raises(RuleDocumentError):
        parse_rule_document(yaml_text)


def test_current_rule_seeded_and_effective_date_selection():
    with SessionLocal() as db:
        current = ensure_current_rule(db)
        db.commit()
        assert current.version == "v0.2" and current.status == "released"
        assert current.metrics == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
        assert current.regression_detail["failures"] == []
        demo = db.scalar(
            select(RuleVersion).where(RuleVersion.version == "v0.1-demo", RuleVersion.city == "上海")
        )
        assert demo is not None and demo.status == "superseded"
        assert demo.yaml_text != current.yaml_text
        assert ensure_current_rule(db).id == current.id
        assert db.scalar(
            select(RuleVersion).where(RuleVersion.version == "v0.2", RuleVersion.city == "上海")
        ).id == current.id
        assert applicable_rule(db, "上海", "2026-12-21").version == "v0.2"
        assert applicable_rule(db, "上海", "2026-12-20").version == "v0.1-demo"


def test_v02_regression_gate_passes():
    with SessionLocal() as db:
        row = RuleVersion(
            version="v0.2-check",
            city="上海",
            effective_date="2026-12-21",
            status="validated",
            yaml_text=LEASE_RULES,
            regression_set=LEASE_REGRESSION,
            created_by_id=None,
        )
        db.add(row)
        db.flush()
        evaluate_regression(row, db)
        db.commit()
        assert row.status == "regression_passed"
        assert row.metrics == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
        assert row.regression_detail["failures"] == []
        assert row.regression_detail["passed"] is True


def test_worker_review_uses_v02_rules_and_fields(client):
    headers = _register(client)
    case = _create_case(client, headers)
    _, review = submit(client, headers, case, CONTRACT)
    assert review["status"] == "completed"
    assert {item["rule_id"] for item in review["findings"]} == {
        "R-LEASE-01",
        "R-LEASE-02",
        "R-LEASE-04",
        "R-LEASE-05",
        "R-LEASE-10",
        "R-LEASE-11",
    }
    assert {item["rule_version"] for item in review["findings"]} == {"v0.2"}
    assert review["missing_terms"] == []
    assert review["fields"]["monthly_rent"]["value"] == 3500
    assert review["fields"]["lease_term"]["value"] == "租赁期限一年"


def test_builtin_v02_cannot_be_rolled_back(client):
    with SessionLocal() as db:
        issue_staff_account(db, "rules.admin", "规则管理员", "admin", "AdminRules!2026", None)
        current = ensure_current_rule(db)
        rule_id = str(current.id)
        db.commit()
    login = client.post(
        "/api/auth/login",
        json={"account": "rules.admin", "password": "AdminRules!2026"},
    ).raise_for_status()
    csrf = {"X-CSRF-Token": login.json()["csrf_token"]}
    response = client.post(f"/api/v1/rule-versions/{rule_id}/rollback", headers=csrf)
    assert response.status_code == 409
