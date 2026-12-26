from fastapi.testclient import TestClient

from leaseguard.app import create_app


def test_complete_backend_without_agent(tmp_path):
    with TestClient(create_app(db=tmp_path / "backend.db", stub_review=True)) as api:
        samples = api.get("/api/v1/info").json()["examples"]
        review = api.post("/api/v1/reviews", json={"text": samples["base"]}).json()
        assert review["source"] == "fixture"
        url = "/api/v1/cases/" + review["review"]["caseId"]
        ref = {"inputRev": 1, "reconVersion": 1}
        assert api.post(url + "/calculate", json={"inputRev": 1}).json()["snapshot"][
            "rangeFen"
        ] == [420000, 500000]
        api.post(url + "/confirm", json=ref).raise_for_status()
        pid = api.post(url + "/packets", json=ref).json()["packetId"]
        export = url + "/packets/" + pid + "/export"
        ticket = api.post(export, json={"facts": True, "amount": True, "purpose": True}).json()[
            "downloadId"
        ]
        link = url + "/downloads/" + ticket
        assert "4,200.00" in api.get(link).text
        api.post(
            url + "/evidence", json={"inputRev": 1, "requestId": "demo", "sourceChecked": True}
        ).raise_for_status()
        assert api.get(link).status_code == 409
        assert api.post("/api/v1/reviews", json={"text": "非样例"}).status_code == 422
