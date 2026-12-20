from fastapi.testclient import TestClient

from leaseguard.app import create_app


def test_isolated_focus_and_archive(tmp_path):
    with TestClient(create_app(db=tmp_path / "standalone", stub_review=True)) as api:
        text = api.get("/api/v1/info").json()["inventories"]["lock"]["text"]
        case = (
            api.post("/api/v1/reviews", json=dict(text=text, inventory="lock"))
            .raise_for_status()
            .json()
        )
        s = case["snapshot"]
        focus = case["inventory"][0]["focus"]
        path = "/api/v1/cases/" + s["caseId"]
        select = dict(
            runId=s["agent"]["runId"],
            requestId="one",
            inputRev=1,
            expectedProgressRev=1,
            action="select_focus",
            focus=focus,
        )
        selected = api.post(path + "/agent/actions", json=select).raise_for_status().json()
        assert "换锁" in selected["snapshot"]["agent"]["guidance"]["finding"]
        data = {
            **select,
            "action": "archive_item",
            "sourceChecked": True,
            "kind": "invoice",
            "requestId": "two",
            "expectedProgressRev": 2,
        }
        assert api.post(path + "/evidence", json={**data, "claimId": "bad"}).status_code == 422
        update = api.post(path + "/evidence", json=data).raise_for_status().json()
        guide = update["snapshot"]["agent"]["guidance"]
        assert [q["id"] for q in guide["questions"]] == ["breakdown"]
        assert guide["sourceInputRev"] == 2
