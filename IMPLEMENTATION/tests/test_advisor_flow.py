"""人工复核闭环：租客申请 → 顾问接单 → 回填 → 租客采纳（A1）/ 内容变更后失效。"""

from leaseguard.samples import fixture

TEXT = fixture("agent-fixture.json")["text"]


def create(client):
    response = client.post("/api/v1/reviews", json={"text": TEXT})
    assert response.status_code == 201
    s = response.json()["snapshot"]
    return "/api/v1/cases/" + s["caseId"], s


def tenant(s, request_id, action, **extra):
    return {
        "action": action,
        "requestId": request_id,
        "runId": s["agent"]["runId"],
        "inputRev": s["inputRev"],
        "expectedProgressRev": s["progressRev"],
        **extra,
    }


def ask(client, url, s, request_id="ask"):
    request = tenant(s, request_id, "request_handoff")
    response = client.post(url + "/agent/actions", json=request)
    assert response.status_code == 200
    return response.json(), request


def test_advisor_handoff_closed_loop(client_for):
    with client_for("all") as client:
        url, s = create(client)
        # 未申请前不在队列里
        assert client.get("/api/v1/advisor/handoffs").json() == []

        s2, request = ask(client, url, s)
        h = s2["snapshot"]["handoff"]
        assert h["status"] == "queued" and h["answer"] is None and h["adoption"] is None
        listed = client.get("/api/v1/advisor/handoffs").json()
        assert [c["snapshot"]["caseId"] for c in listed] == [s["caseId"]]

        # 未接单不能回填
        answer = {"requestId": "a-answer", "handoffId": h["id"], "answer": "建议先核对押金原句。"}
        assert client.post(url + "/advisor/answer", json=answer).status_code == 409

        # 接单（同一请求重放返回同一结果；换参数复用请求号冲突）
        accept = {"requestId": "a-accept", "handoffId": h["id"]}
        accepted = client.post(url + "/advisor/accept", json=accept)
        assert accepted.status_code == 200
        sa = accepted.json()["snapshot"]
        assert sa["handoff"]["status"] == "accepted" and sa["progressRev"] == 3
        assert client.post(url + "/advisor/accept", json=accept).json()["snapshot"] == sa
        conflict = client.post(url + "/advisor/accept", json={**accept, "handoffId": "other"})
        assert conflict.status_code == 409 and conflict.json()["code"] == "request_conflict"

        # 空白意见被字段校验拒绝
        assert (
            client.post(url + "/advisor/answer", json={**answer, "answer": "   "}).status_code
            == 422
        )
        answered = client.post(url + "/advisor/answer", json=answer)
        assert answered.status_code == 200
        sh = answered.json()["snapshot"]
        assert sh["handoff"]["status"] == "answered"
        assert sh["handoff"]["answer"] == "建议先核对押金原句。"
        assert sh["handoff"]["answeredAt"] is not None
        assert client.post(url + "/advisor/answer", json=answer).json()["snapshot"] == sh

        # 租客未核对内容时 adopt 非法；错 handoffId 也不可采纳
        before = tenant(sh, "m-wrong", "adopt_handoff", handoffId="other", decision="adopted")
        assert client.post(url + "/agent/actions", json=before).status_code == 409
        # 采纳 / 不采纳（A1 逐项确认），只能决定一次
        adopt = tenant(sh, "m-adopt", "adopt_handoff", handoffId=h["id"], decision="adopted")
        adopted = client.post(url + "/agent/actions", json=adopt)
        assert adopted.status_code == 200
        final = adopted.json()["snapshot"]
        assert final["handoff"]["adoption"] == "adopted"
        assert final["handoff"]["adoptedAt"] is not None
        again = tenant(final, "m-again", "adopt_handoff", handoffId=h["id"], decision="declined")
        assert client.post(url + "/agent/actions", json=again).status_code == 409
        # 顾问工作台看到该案件已完成采纳
        listed = client.get("/api/v1/advisor/handoffs").json()
        assert listed[0]["snapshot"]["handoff"]["adoption"] == "adopted"
        # 重复重放旧申请仍只返回最新快照（幂等）
        assert client.post(url + "/agent/actions", json=request).json()["snapshot"] == final


def test_advisor_answer_invalidated_by_new_input(client_for):
    with client_for("all") as client:
        url, s = create(client)
        s2, _ = ask(client, url, s)
        h = s2["snapshot"]["handoff"]
        assert (
            client.post(
                url + "/advisor/accept", json={"requestId": "a1", "handoffId": h["id"]}
            ).status_code
            == 200
        )
        answered = client.post(
            url + "/advisor/answer",
            json={"requestId": "a2", "handoffId": h["id"], "answer": "先核对押金。"},
        ).json()
        sh = answered["snapshot"]

        # 租客选定押金 → inputRev 前进 → 旧意见 outdated、旧采纳失效
        choose = tenant(sh, "m1", "resolve_deposit", todoId="deposit-1", optionId="opt-2")
        changed = client.post(url + "/agent/actions", json=choose).json()["snapshot"]
        assert changed["inputRev"] == 2
        assert changed["handoff"]["outdated"] is True
        assert changed["handoff"]["adoption"] is None

        # 旧意见不能再采纳；顾问也不能在旧依据上接单/回填
        stale_adopt = tenant(changed, "m2", "adopt_handoff", handoffId=h["id"], decision="adopted")
        assert client.post(url + "/agent/actions", json=stale_adopt).status_code == 409
        stale_answer = {"requestId": "a3", "handoffId": h["id"], "answer": "旧版意见"}
        assert client.post(url + "/advisor/answer", json=stale_answer).status_code == 409

        # 重新申请会创建新的 handoff，而不是复用过期的一条
        fresh = client.post(
            url + "/agent/actions",
            json=tenant(changed, "m3", "request_handoff"),
        ).json()["snapshot"]["handoff"]
        assert fresh["id"] != h["id"] and not fresh["outdated"]
