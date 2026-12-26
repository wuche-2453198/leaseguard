from concurrent.futures import ThreadPoolExecutor

import pytest

from leaseguard.samples import fixture


@pytest.fixture
def client(client_for):
    with client_for("b") as c:
        yield c


def create(client, key="base"):
    case = client.post("/api/v1/samples/" + key).json()
    assert case["source"] == "fixture"
    return "/api/v1/cases/" + case["snapshot"]["caseId"]


def check(response, name):
    assert response.status_code == 200
    snapshot = response.json()["snapshot"]
    assert snapshot == {
        **fixture("snapshots.json")["cases"][name],
        "caseId": snapshot["caseId"],
        "progressRev": 1,
        "facts": None,
        "agent": None,
        "handoff": None,
    }


def test_lifecycle(client):
    url = create(client)
    assert (
        client.post(url + "/calculate", json={"inputRev": 1}).json()["snapshot"]["nextAction"]
        == "confirm"
    )
    check(client.post(url + "/confirm", json={"inputRev": 1, "reconVersion": 1}), "v1")
    check(client.post(url + "/calculate", json={"inputRev": 1}), "v1")
    payload = {"inputRev": 1, "requestId": "photo", "sourceChecked": True}
    assert (
        client.post(url + "/evidence", json={**payload, "sourceChecked": False}).status_code == 409
    )
    check(client.post(url + "/evidence", json=payload), "pending")
    check(client.post(url + "/evidence", json=payload), "pending")
    assert (
        client.post(
            url + "/evidence", json={**payload, "inputRev": 2, "requestId": "repeat"}
        ).json()["code"]
        == "duplicate"
    )
    assert client.post(url + "/calculate", json={"inputRev": 1}).status_code == 409
    assert client.post(url + "/confirm", json={"inputRev": 2, "reconVersion": 1}).status_code == 409
    check(client.post(url + "/calculate", json={"inputRev": 2}), "v2_wait")
    check(client.post(url + "/confirm", json={"inputRev": 2, "reconVersion": 2}), "v2")
    check(client.get(url), "v2")


def test_amount_and_missing(client):
    url = create(client, "changed")
    assert client.post(url + "/calculate", json={"inputRev": 1}).json()["snapshot"]["rangeFen"] == [
        450000,
        530000,
    ]
    url = create(client, "missing")
    assert client.post(url + "/calculate", json={"inputRev": 1}).json()["code"] == "missing_deposit"
    assert client.get(url).json()["snapshot"]["rangeFen"] is None


def test_concurrent_archives(client):
    url = create(client)
    client.post(url + "/calculate", json={"inputRev": 1}).raise_for_status()

    def archive(key):
        return client.post(
            url + "/evidence", json={"inputRev": 1, "requestId": key, "sourceChecked": True}
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(archive, ["alpha", "beta"]))
    assert sorted(r.status_code for r in results) == [200, 409]
    check(client.get(url), "pending")
