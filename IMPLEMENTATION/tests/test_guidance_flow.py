import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

from agent import provider
from leaseguard.samples import fixture


def send(s, request, question, answer="missing"):
    return dict(
        action="answer_question",
        requestId=request,
        runId=s["agent"]["runId"],
        inputRev=s["inputRev"],
        expectedProgressRev=s["progressRev"],
        questionId=question,
        answer=answer,
    )


def create(client, text=None):
    res = client.post(
        "/api/v1/reviews",
        json={
            "text": text or fixture("agent-fixture.json")["text"],
            "inventory": "demo",
            "goal": "先检查入住地板照片",
            "facts": {"proceeding": "arbitration"},
        },
    )
    assert res.status_code == 201
    s = res.json()["snapshot"]
    return "/api/v1/cases/" + s["caseId"], s


def test_provider_once_restart_old_tab_and_concurrent_answers(client_for, monkeypatch):
    monkeypatch.setenv("LG_PLANNER", "provider")
    plan = {"gap": "condition", "tool": "evidence_gaps", "ask": "photo", "ifMissing": "checklist"}
    simulated = Mock(
        return_value=json.dumps(
            {
                "choices": [{"message": {"content": json.dumps(plan)}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 380, "completion_tokens": 30},
            }
        ).encode()
    )
    monkeypatch.setattr(provider, "complete", simulated)
    with client_for("all") as client:
        url, s = create(client)
        path = url + "/agent/actions"
        assert s["agent"]["guidance"]["source"] == "provider"
        assert s["handoff"]["status"] == "queued" and not s["handoff"]["shared"]
        assert client.post(path, json=send(s, "bad", "checklist")).status_code == 409
        bad = send(s, "x", "photo")
        for extra in [
            {"tool": "export"},
            {"amountFen": 1},
            {"answer": "yes"},
            {"questionId": "unknown"},
        ]:
            assert client.post(path, json={**bad, **extra}).status_code == 422
        assert client.get(url).json()["snapshot"] == s
        command = send(s, "q1", "photo")
        s2 = client.post(path, json=command).json()["snapshot"]
        assert s2["inputRev"] == 1 and s2["progressRev"] == 2
        assert s2["agent"]["guidance"]["questions"][0]["answer"] == "missing"
        assert (
            client.post(path, json={**command, "answer": "available"}).json()["code"]
            == "request_conflict"
        )
        assert client.post(path, json=send(s, "old", "photo")).status_code == 409
    with client_for("all") as a, client_for("all") as b:
        assert a.get(url).json()["snapshot"] == s2
        with ThreadPoolExecutor(2) as pool:
            tasks = [
                pool.submit(c.post, path, json=send(s2, key, "checklist", key))
                for c, key in ((a, "missing"), (b, "available"))
            ]
            assert sorted(t.result().status_code for t in tasks) == [200, 409]
        s3 = a.get(url).json()["snapshot"]
        assert s3["progressRev"] == 3 and s3["agent"]["guidance"]["status"] in [
            "available",
            "unresolved",
        ]
        assert a.post(path, json=command).json()["snapshot"] == s3
        assert a.post(path, json=send(s3, "late", "checklist")).status_code == 409
        assert s3["handoff"] == s["handoff"] and s3["rangeFen"] is None
        assert not s3["evidenceRefs"] and s3["confirmedVersion"] is None
        assert "先检查入住地板照片" not in a.get(url).text
    simulated.assert_called_once()


def test_supplement_supersedes_old_questions(client_for, monkeypatch):
    monkeypatch.setenv("LG_PLANNER", "rules")
    with client_for("all") as client:
        url, s = create(client, "押金6500元。乙方无需赔偿自然损耗。")
        assert not s["agent"]["todos"] and s["agent"]["guidance"]["gap"] == "condition"
        client.post(url + "/calculate", json={"inputRev": 1}).raise_for_status()
        updated = client.post(
            url + "/evidence", json={"inputRev": 1, "sourceChecked": True, "requestId": "photo"}
        ).json()["snapshot"]
        assert updated["agent"]["guidance"]["status"] == "outdated"
        for old in [s, updated]:
            assert (
                client.post(url + "/agent/actions", json=send(old, "late", "photo")).status_code
                == 409
            )
        assert client.get(url).json()["snapshot"] == updated
