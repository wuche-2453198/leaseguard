import pytest

from leaseguard.samples import fixture


@pytest.mark.parametrize("sample", fixture("review.json"))
def test_contract(client_for, sample):
    record = fixture("review.json")[sample]
    with client_for("a") as client:
        result = client.post("/api/v1/reviews", json={"text": record["text"]})
        assert result.status_code == 201
        case = result.json()
        assert case["source"] == "text"
        assert case["review"] == {**record["expected"], "caseId": case["snapshot"]["caseId"]}
        assert case["review"]["caseId"] != record["expected"]["caseId"]


@pytest.mark.parametrize(
    "text,fen",
    [
        ("每月租金 7000 元。押金 1,234.50 元。", 123450),
        ("押金为2000元。押金为3000元。", None),
        ("月租金为6,200元。", None),
        ("押金为0元。", 0),
    ],
)
def test_fresh_text(client_for, text, fen):
    with client_for("a") as client:
        result = client.post("/api/v1/reviews", json={"text": text}).json()["review"]
        assert result["depositFen"] == fen
        assert result["risk"] == "review"


def test_invalid_review(client_for):
    with client_for("a") as client:
        for payload in [
            {"text": "  "},
            {"text": 42},
            {"text": "押金1元", "risk": "clear"},
            {"text": "长" * 12001},
        ]:
            assert client.post("/api/v1/reviews", json=payload).status_code == 422
        assert client.post("/api/v1/samples/base").status_code == 404


@pytest.mark.parametrize(
    "text,expected",
    [
        ("乙方不应赔偿自然损耗。", "clear"),
        ("乙方不承担清洁费用，但自然损耗应赔偿。", "review"),
        ("乙方需核实，房屋自然损耗由甲方承担赔偿。", "review"),
        ("自然损耗由乙方承担赔偿责任。", "hit"),
    ],
)
def test_negation_scope(client_for, text, expected):
    with client_for("a") as client:
        r = client.post("/api/v1/reviews", json={"text": text}).json()["review"]
        assert r["risk"] == expected
