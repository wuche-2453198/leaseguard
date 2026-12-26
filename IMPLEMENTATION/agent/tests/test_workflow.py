import json
from pathlib import Path

import pytest

from agent.workflow import Tools, run

fixtures = json.loads(
    (Path(__file__).resolve().parents[2] / "contracts/review.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize("key", fixtures)
def test_contract(key):
    item = fixtures[key]
    result = run(item["text"], "local")
    assert result.review.model_dump() == {**item["expected"], "caseId": "local"}


def test_unseen_and_trace():
    result = run("押金 1234.50 元。乙方无需赔偿自然损耗。", "new")
    assert result.review.depositFen == 123450
    assert result.review.risk == "clear"
    assert result.steps == ("extract", "classify", "completed")


@pytest.mark.parametrize("budget", [0, 1])
def test_limit(budget):
    result = run(fixtures["base"]["text"], "limit", budget=budget)
    assert result.review.risk == "review"
    assert "classify" not in result.steps
    assert result.steps[-2:] == ("budget_exhausted", "manual_review")


def test_no_fabricated_citations():
    result = run(
        "没有金额",
        "bad",
        tools=Tools(extract=lambda _: (620000, "押金6200元", "自然损耗由乙方承担赔偿")),
    )
    assert result.review.depositFen is None and result.review.clauseRef is None
    assert result.steps[-1] == "manual_review"


def test_timeout():
    def timeout(_):
        raise TimeoutError

    result = run(fixtures["base"]["text"], "slow", tools=Tools(classify=timeout))
    assert result.review.risk == "review"
    assert result.steps[-2:] == ("tool_timeout", "manual_review")
