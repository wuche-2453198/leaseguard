from fastapi.testclient import TestClient

from leaseguard.app import create_app
from leaseguard.samples import fixture


def test_backend_without_agent(tmp_path):
    with TestClient(create_app(db=tmp_path / "db", stub_review=True)) as client:
        data = client.post(
            "/api/v1/reviews", json={"text": fixture("agent-fixture.json")["text"]}
        ).json()
        s = data["snapshot"]
        url = "/api/v1/cases/" + s["caseId"] + "/agent/actions"
        command = dict(
            action="resolve_deposit",
            todoId="deposit-1",
            optionId="opt-2",
            requestId="test",
            runId=s["agent"]["runId"],
            inputRev=1,
            expectedProgressRev=1,
        )
        assert client.post(url, json={**command, "optionId": "bad"}).status_code == 409
        result = client.post(url, json=command).json()
        assert result["snapshot"]["rangeFen"] == [450000, 530000]
        assert result["snapshot"]["progressRev"] == 3
        assert client.post(url, json=command).json() == result


def test_action_examples(tmp_path):
    with TestClient(create_app(db=tmp_path / "stub.db", stub_review=True)) as client:
        data = client.post(
            "/api/v1/reviews", json={"text": fixture("agent-fixture.json")["text"]}
        ).json()
        s = data["snapshot"]
        url = "/api/v1/cases/" + s["caseId"] + "/agent/actions"
        for example, expected in zip(fixture("agent-actions.json"), (2, 3, 5), strict=True):
            example["runId"] = s["agent"]["runId"]
            response = client.post(url, json=example)
            assert response.status_code == 200
            s = response.json()["snapshot"]
            assert s["progressRev"] == expected
        assert s["handoff"]["status"] == "withdrawn" and s["agent"]["selectedOptionId"] == "opt-2"


def test_guidance_fixture_without_agent(tmp_path):
    with TestClient(create_app(db=tmp_path / "db", stub_review=True)) as client:
        data = client.post(
            "/api/v1/reviews",
            json={"text": fixture("agent-fixture.json")["text"], "goal": "核对实收押金"},
        ).json()
        s = data["snapshot"]
        path = "/api/v1/cases/" + s["caseId"] + "/agent/actions"
        assert s["agent"]["guidance"] == fixture("guidance.json")
        cmd = dict(
            action="answer_question",
            requestId="one",
            runId=s["agent"]["runId"],
            inputRev=1,
            expectedProgressRev=1,
            questionId="receipt",
            answer="missing",
        )
        assert client.post(path, json={**cmd, "questionId": "transfer"}).status_code == 409
        client.post(path, json=cmd).raise_for_status()
        new = client.post(
            path,
            json={
                **cmd,
                "requestId": "two",
                "expectedProgressRev": 2,
                "questionId": "transfer",
                "answer": "available",
            },
        ).json()
        assert new["snapshot"]["agent"]["guidance"]["status"] == "available"
        assert new["review"]["depositFen"] is None
