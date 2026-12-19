import pytest

from leaseguard.errors import DomainError
from leaseguard.guards import authorize
from leaseguard.samples import fixture
from leaseguard.schema import Reference, Snapshot
from leaseguard.store import cases


@pytest.mark.parametrize("test", fixture("requests.json"), ids=lambda r: r["id"])
def test_policy(test):
    state = Snapshot.model_validate(fixture("snapshots.json")["cases"][test["snapshot"]])
    ref = Reference(inputRev=test["inputRev"], reconVersion=test["reconVersion"])
    result = "ok"
    try:
        authorize(
            state,
            ref,
            test["operation"],
            checked=test["checksComplete"],
            intact=test["integrityOK"],
        )
    except DomainError as exc:
        result = exc.code
    assert {"allowed": result == "ok", "reason": result} == test["expected"]


def test_integrity_and_checks(client_for):
    with client_for("c") as client:
        cid = client.post("/api/v1/samples/v2").json()["review"]["caseId"]
        url = "/api/v1/cases/" + cid
        ref = {"inputRev": 2, "reconVersion": 2}
        packet = client.post(url + "/packets", json=ref).json()
        assert "入住旧照-01" in packet["body"]
        export = url + "/packets/" + packet["packetId"] + "/export"
        checks = {"facts": True, "amount": True, "purpose": True}
        for k in checks:
            assert client.post(export, json={**checks, k: False}).json()["code"] == "unchecked"
        assert client.post(export, json={**checks, "integrityOK": True}).status_code == 422
        ticket = client.post(export, json=checks).json()["downloadId"]
        assert client.post(export, json=checks).json()["downloadId"] == ticket
        link = url + "/downloads/" + ticket
        assert client.get(link).text == packet["body"]
        with client.app.state.store.transaction() as conn:
            conn.execute(cases.update().where(cases.c.id == cid).values(photo=b"changed"))
        for result in [
            client.post(url + "/packets", json=ref),
            client.post(export, json=checks),
            client.get(link),
        ]:
            assert result.status_code == 409 and result.json()["code"] == "integrity"


def test_unconfirmed(client_for):
    with client_for("c") as client:
        for name, code in [("pending", "stale"), ("v2_wait", "unconfirmed")]:
            cid = client.post("/api/v1/samples/" + name).json()["review"]["caseId"]
            response = client.post(
                "/api/v1/cases/" + cid + "/packets", json={"inputRev": 2, "reconVersion": 2}
            )
            assert response.json()["code"] == code
