from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from agent import provider
from scripts.item_poc import command, create, experiment, post, step, url


@pytest.mark.parametrize(
    "pair,expected,excluded,questions",
    [
        ("F1-F2", "换锁", "水管", ["breakdown", "invoice"]),
        ("A1-A2", "厨房修砖", "保洁", ["invoice", "breakdown"]),
        ("A3-A4", "厨房瓷砖", "窗帘", ["photo", "checklist"]),
    ],
)
def test_same_case_control(paired, pair, expected, excluded, questions):
    for mode, rows in paired.items():
        trial = rows[pair]
        log = trial["actions"]
        assert log["intake"]["status"] == "choose" and not log["intake"]["questions"]
        assert log["selected"]["source"] == ("provider" if mode == "replay" else "rules")
        assert log["selected"]["questions"] == questions
        assert expected in log["selected"]["finding"]
        assert all(excluded not in row["finding"] for row in log.values())
        assert log["available"]["inputRev"] == 1 and log["available"]["refs"] == 0
        assert log["archive1"]["questions"] == questions[1:]
        assert log["archive1"]["support"] == log["v1"]["support"]
        assert log["archive1"]["confirmed"] is None and log["archive1"]["rangeFen"] is None
        assert log["archive2"]["status"] == "pending" and not log["archive2"]["questions"]
        assert log["check2"]["status"] == "checked" and not log["check2"]["questions"]
        assert log["recalculated"]["confirmed"] is None and log["check2"]["inputRev"] == 5
        if pair != "A1-A2":
            assert any(excluded in gap for gap in trial["remaining"])
        if pair == "F1-F2":
            assert log["recalculated"]["rangeFen"] == [244000, 244000]
        assert trial["staleHttpStatus"] == 409


@pytest.fixture(scope="module")
def paired():
    return experiment()


def test_focus_restart_same_labels_stale_command_and_cross_case(client_for):
    with client_for("all") as api:
        c = create(api, "windows")
        one, two = [i["focus"] for i in c["inventory"]]
        other = create(api, "windows")["inventory"][0]["focus"]
        assert one != two
        assert post(api, c, command(c, "select_focus", focus=other)).status_code == 409
        c = step(api, c, "select_focus", focus=one)
        late = command(c, "answer_question", focus=one, questionId="photo", answer="missing")
        c = step(api, c, "select_focus", focus=two)
        assert post(api, c, late).status_code == 409
        assert (
            post(
                api,
                c,
                command(c, "answer_question", focus=one, questionId="photo", answer="missing"),
            ).status_code
            == 409
        )
        assert "次卧" in c["snapshot"]["agent"]["guidance"]["finding"]
        c = step(api, c, "answer_question", focus=two, questionId="photo", answer="missing")
    with client_for("all") as api:
        before = api.get(url(c)).json()
        assert before == c
        c = step(api, c, "select_focus", focus=one)
        assert all(q["answer"] is None for q in c["snapshot"]["agent"]["guidance"]["questions"])
        c = step(api, c, "select_focus", focus=two)
        assert c["snapshot"]["agent"]["guidance"]["questions"][0]["answer"] == "missing"


def test_revision_guard_archive_integrity_export(client_for):
    with client_for("all") as api:
        c = create(api, "lock")
        one, two = [i["focus"] for i in c["inventory"]]
        c = step(api, c, "select_focus", focus=one)
        path = url(c)
        checks = dict(facts=True, amount=True, purpose=True)

        def issue(rev):
            ver = dict(inputRev=rev, reconVersion=rev)
            api.post(path + "/calculate", json=dict(inputRev=rev)).raise_for_status()
            api.post(path + "/confirm", json=ver).raise_for_status()
            packet = api.post(path + "/packets", json=ver).raise_for_status().json()
            release = path + "/packets/" + packet["packetId"] + "/export"
            ticket = api.post(release, json=checks).raise_for_status().json()
            return release, path + "/downloads/" + ticket["downloadId"]

        release, link = issue(1)
        c = api.get(path).json()
        send = command(c, "archive_item", focus=one, sourceChecked=True, kind="invoice")
        for fields, status in [
            ({"sourceChecked": False}, 409),
            ({"focus": two}, 409),
            ({"kind": "photo"}, 409),
            ({"support": "full"}, 422),
            ({"amountFen": 1}, 422),
        ]:
            assert post(api, c, {**send, **fields}).status_code == status
        assert (
            api.post(
                path + "/evidence", json=dict(inputRev=1, requestId="old", sourceChecked=True)
            ).status_code
            == 409
        )
        c = post(api, c, send).raise_for_status().json()
        assert post(api, c, send).json() == c
        assert post(api, c, {**send, "kind": "breakdown"}).json()["code"] == "request_conflict"
        assert api.post(release, json=checks).status_code == api.get(link).status_code == 409
        ref = c["inventory"][0]["records"][0]["ref"]
        c = step(api, c, "select_focus", focus=two)
        assert (
            post(
                api, c, command(c, "check_item", focus=two, ref=ref, sourceChecked=True)
            ).status_code
            == 409
        )
        release, link = issue(2)
        body = api.get(link).text
        assert ref in body and "待核对" in body and "地板" not in body
        from leaseguard.store import item_evidence

        with api.app.state.store.transaction() as conn:
            conn.execute(
                item_evidence.update().where(item_evidence.c.ref == ref).values(body=b"broken")
            )
        assert api.get(link).json()["code"] == "integrity"
        assert api.post(release, json=checks).json()["code"] == "integrity"


def test_parallel_writers_rollback_and_no_inference_on_resume(client_for, monkeypatch):
    from leaseguard.errors import DomainError

    monkeypatch.setenv("LG_PLANNER", "provider")
    fake = Mock(side_effect=TimeoutError)
    monkeypatch.setattr(provider, "complete", fake)
    with client_for("all") as api:
        c = create(api, "tile")
        first, other, fee = [i["focus"] for i in c["inventory"]]
        assert first["itemId"] == fee["itemId"] and not first["claimId"]
        assert (
            post(
                api, c, command(c, "select_focus", focus={**other, "claimId": fee["claimId"]})
            ).status_code
            == 409
        )
        c = step(api, c, "select_focus", focus=first)
        assert c["snapshot"]["agent"]["guidance"]["source"] == "fallback"
        cmds = [
            command(c, "archive_item", focus=first, sourceChecked=True, kind=k)
            for k in ("photo", "checklist")
        ]
        with monkeypatch.context() as m:
            m.setattr(
                "leaseguard.ledger.api.observe", Mock(side_effect=DomainError("failed", "rollback"))
            )
            assert post(api, c, cmds[0]).status_code == 409
            assert api.get(url(c)).json() == c
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(lambda cmd: post(api, c, cmd).status_code, cmds))
        assert sorted(codes) == [200, 409]
        after = api.get(url(c)).json()
        assert len(after["snapshot"]["evidenceRefs"]) == 1
        assert (
            fake.call_count == 1
            and fake.call_args.args[1]
            == api.get("/api/v1/info").json()["inventories"]["tile"]["goal"]
        )


def test_custom_text_has_no_default_deductions(client_for):
    with client_for("all") as api:
        c = api.post(
            "/api/v1/reviews", json=dict(text="押金6200元。租期一年。", goal="查扣款费用")
        ).json()
        assert c["inventory"] == [] and not c["claims"]
        assert c["snapshot"]["agent"]["itemPlan"]["inventoryStatus"] == "uncollected"
        assert not c["snapshot"]["agent"]["guidance"]
        assert (
            api.post(url(c) + "/calculate", json=dict(inputRev=1)).json()["code"]
            == "missing_inventory"
        )
        assert (
            api.post(
                "/api/v1/reviews", json=dict(text="押金6200元。", inventory=[{"support": "full"}])
            ).status_code
            == 422
        )
