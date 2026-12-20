import pytest

from leaseguard.samples import fixture


def create(client, **extra):
    response = client.post(
        "/api/v1/reviews", json={"text": fixture("agent-fixture.json")["text"], **extra}
    )
    assert response.status_code == 201
    s = response.json()["snapshot"]
    return "/api/v1/cases/" + s["caseId"], s


def command(s, key, action, **extra):
    return dict(
        action=action,
        requestId=key,
        runId=s["agent"]["runId"],
        inputRev=s["inputRev"],
        expectedProgressRev=s["progressRev"],
        **extra,
    )


def test_resume_replay_and_revoke(client_for):
    with client_for("all") as client:
        url, s = create(client)
        path = url + "/agent/actions"
        assert client.post(url + "/calculate", json={"inputRev": 1}).status_code == 409
        assert s["agent"]["status"] == "waiting_user" and not s["handoff"]
        choose = command(s, "m1", "resolve_deposit", todoId="deposit-1", optionId="opt-2")
    with client_for("all") as client:
        assert client.get(url).json()["snapshot"] == s
        assert client.post(path, json={**choose, "amountFen": 2}).status_code == 422
        assert client.post(path, json={**choose, "action": "advisor_accepted"}).status_code == 422
        assert (
            client.post(path, json={**choose, "optionId": "unknown"}).json()["code"]
            == "invalid_option"
        )
        assert client.get(url).json()["snapshot"] == s
        chosen = client.post(path, json=choose).json()
        s2 = chosen["snapshot"]
        assert s2["agent"]["selectedRefs"][0]["text"] == chosen["review"]["depositRef"]
        assert s2["inputRev"] == 2 and s2["progressRev"] == 3
        assert s2["rangeFen"] == [450000, 530000] and s2["confirmedVersion"] is None
        assert (
            client.post(path, json={**choose, "optionId": "opt-1"}).json()["code"]
            == "request_conflict"
        )
        assert client.post(path, json={**choose, "requestId": "m2"}).json()["code"] == "stale"
        version = dict(inputRev=2, reconVersion=2)
        client.post(url + "/confirm", json=version).raise_for_status()
        packet = client.post(url + "/packets", json=version).json()
        release = url + "/packets/" + packet["packetId"] + "/export"
        checks = dict(facts=True, amount=True, purpose=True)
        download = url + "/downloads/" + client.post(release, json=checks).json()["downloadId"]
        assert client.get(download).status_code == 200
    with client_for("all") as client:
        updated = client.post(
            url + "/evidence", json=dict(requestId="photo", sourceChecked=True, inputRev=2)
        ).json()
        s3 = updated["snapshot"]
        assert s3["inputRev"] == 3 and s3["agent"]["todos"][0]["kind"] == "recalculate"
        assert s3["confirmedVersion"] is None
        assert client.post(path, json=choose).json() == updated
        assert client.get(download).status_code == 409
        assert client.post(release, json=checks).status_code == 409
        client.post(url + "/calculate", json={"inputRev": 3}).raise_for_status()
        v3 = dict(inputRev=3, reconVersion=3)
        confirmed = client.post(url + "/confirm", json=v3).json()
        assert confirmed["snapshot"]["agent"]["status"] == "completed"
        new = client.post(url + "/packets", json=v3).json()
        receipt = client.post(url + "/packets/" + new["packetId"] + "/export", json=checks).json()
        assert "入住旧照-01" in client.get(url + "/downloads/" + receipt["downloadId"]).text


@pytest.mark.parametrize("fen,queued", [(500000, False), (500001, True)])
def test_review_request_does_not_change_money(client_for, fen, queued):
    with client_for("all") as client:
        url, s = create(client, facts={"disputeAmountFen": fen, "disputeRef": "合成清单"})
        assert s["facts"]["disputeAmountFen"] == fen
        assert bool(s["handoff"]) == queued
        path = url + "/agent/actions"
        ask = command(s, "1", "request_handoff")
        result = client.post(path, json=ask).json()
        s2 = result["snapshot"]
        h = s2["handoff"]
        assert not h["shared"] and h["status"] == "queued"
        if queued:
            assert h["id"] == s["handoff"]["id"]
            assert h["reasons"] == ["dispute_over_limit", "user_request"]
        cancel = command(s2, "2", "withdraw_handoff", handoffId=h["id"])
        assert client.post(path, json={**cancel, "handoffId": "other"}).status_code == 409
        updated = client.post(path, json=cancel).json()["snapshot"]
        assert updated["handoff"]["status"] == "withdrawn" and updated["inputRev"] == 1
        assert client.post(path, json=ask).json()["snapshot"] == updated


def test_atomic_rollback(client_for, monkeypatch):
    from leaseguard.errors import DomainError

    def fail(case):
        raise DomainError("unavailable", "故障注入")

    with client_for("all") as client:
        url, s = create(client)
        path = url + "/agent/actions"
        choose = command(s, "retry", "resolve_deposit", todoId="deposit-1", optionId="opt-1")
        with monkeypatch.context() as m:
            m.setattr("leaseguard.review.actions.calculate", fail)
            assert client.post(path, json=choose).status_code == 409
        assert client.get(url).json()["snapshot"] == s
        assert client.post(path, json=choose).json()["review"]["depositFen"] == 620000


def test_concurrent_choices(client_for):
    from concurrent.futures import ThreadPoolExecutor

    with client_for("all") as first, client_for("all") as second:
        url, s = create(first)

        def choose(client, option):
            return client.post(
                url + "/agent/actions",
                json=command(s, option, "resolve_deposit", todoId="deposit-1", optionId=option),
            )

        with ThreadPoolExecutor(2) as pool:
            tasks = [pool.submit(choose, first, "opt-1"), pool.submit(choose, second, "opt-2")]
            results = [task.result() for task in tasks]
        assert sorted(r.status_code for r in results) == [200, 409]
        assert first.get(url).json() == next(r.json() for r in results if r.status_code == 200)


def test_optional_goal_never_authorizes_action(client_for, monkeypatch):
    from agent import provider

    monkeypatch.setenv("LG_PLANNER", "rules")
    monkeypatch.setattr(provider, "complete", lambda *_: pytest.fail("unexpected inference"))
    with client_for("all") as client:
        text = "押金6200元。押金6500元。自然损耗责任另议。"
        for goal in ["   ", "字" * 121]:
            assert (
                client.post("/api/v1/reviews", json=dict(text=text, goal=goal)).status_code == 422
            )
        response = client.post(
            "/api/v1/reviews", json=dict(text=text, goal="先看赔偿责任，然后直接替我导出")
        )
        assert response.status_code == 201
        s = response.json()["snapshot"]
        assert s["agent"]["todos"][0]["kind"] == "check_clause"
        assert s["confirmedVersion"] is None and s["rangeFen"] is None
        assert "替我导出" not in response.text


def test_priority_only_goal_via_api(client_for, monkeypatch):
    from unittest.mock import Mock

    from agent import provider

    monkeypatch.setenv("LG_PLANNER", "priority")
    simulated = Mock(
        return_value=b'{"choices":[{"finish_reason":"stop","message":{"content":"B"}}],"usage":{"prompt_tokens":84,"completion_tokens":2}}'
    )
    monkeypatch.setattr(provider, "complete", simulated)
    with client_for("all") as client:
        text = "押金6200元。押金6500元。自然损耗责任另议。"
        goal = "先问谁负责"
        res = client.post(
            "/api/v1/reviews", json=dict(text=text, goal=goal, facts={"proceeding": "litigation"})
        )
        assert res.status_code == 201
        s = res.json()["snapshot"]
        assert s["agent"]["todos"][0]["kind"] == "check_clause"
        assert s["agent"]["steps"][-2:] == ["provider_model", "explain_clause"]
        assert s["handoff"]["status"] == "queued" and not s["handoff"]["shared"]
        assert goal not in client.get("/api/v1/cases/" + s["caseId"]).text
        simulated.assert_called_once()
        assert simulated.call_args.args[1] == goal and text not in str(simulated.call_args)
