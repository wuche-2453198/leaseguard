import pytest

from leaseguard.samples import fixture


@pytest.mark.parametrize(
    "mode,operations",
    [
        ("a", {"reviews"}),
        ("b", {"samples/{name}", "sample-photo", "calculate", "confirm", "evidence"}),
        ("c", {"samples/{name}", "packets", "export", "downloads/{download_id}"}),
        (
            "all",
            {
                "reviews",
                "agent/actions",
                "advisor/handoffs",
                "advisor/accept",
                "advisor/answer",
                "sample-photo",
                "calculate",
                "confirm",
                "evidence",
                "packets",
                "export",
                "downloads/{download_id}",
            },
        ),
    ],
)
def test_modes(client_for, mode, operations):
    with client_for(mode) as client:
        paths = client.get("/openapi.json").json()["paths"]
        actual = {
            p.removeprefix("/api/v1/")
            .removeprefix("cases/{case_id}/")
            .removeprefix("packets/{packet_id}/")
            for p in paths
        }
        assert actual == operations | {"info", "cases/{case_id}"}
        assert client.get("/api/v1/info").json()["mode"] == mode


def test_two_sessions_and_restart(client_for):
    checks = {"facts": True, "amount": True, "purpose": True}
    old = {"inputRev": 1, "reconVersion": 1}
    new = {"inputRev": 2, "reconVersion": 2}

    def create(client):
        case = client.post(
            "/api/v1/reviews", json={"text": fixture("review.json")["base"]["text"]}
        ).json()
        assert case["source"] == "text"
        return "/api/v1/cases/" + case["review"]["caseId"]

    with client_for("all") as first, client_for("all") as second:
        assert first.post("/api/v1/samples/v1").status_code == 404
        url = create(first)
        other = create(first)
        result = first.post(url + "/calculate", json={"inputRev": 1}).json()
        assert result["snapshot"]["rangeFen"] == [420000, 500000]
        first.post(url + "/confirm", json=old).raise_for_status()
        packet = second.post(url + "/packets", json=old).json()
        release = "/packets/" + packet["packetId"] + "/export"
        download = "/downloads/" + second.post(url + release, json=checks).json()["downloadId"]
        assert second.get(url + download).text == packet["body"]
        assert second.post(other + release, json=checks).status_code == 404
        assert second.get(other + download).status_code == 404
        first.post(
            url + "/evidence", json={"inputRev": 1, "sourceChecked": True, "requestId": "img1"}
        ).raise_for_status()

        def assert_stale():
            for r in [
                second.post(url + "/packets", json=old),
                second.post(url + release, json=checks),
                second.get(url + download),
            ]:
                assert r.status_code == 409 and r.json()["code"] == "stale"

        assert_stale()
        first.post(url + "/calculate", json={"inputRev": 2}).raise_for_status()
        assert_stale()
        assert second.post(url + "/packets", json=new).json()["code"] == "unconfirmed"
        first.post(url + "/confirm", json=new).raise_for_status()
        assert_stale()
        assert first.get(other).json()["snapshot"]["inputRev"] == 1

    with client_for("all") as restarted:
        assert restarted.get(url + download).status_code == 409
        assert restarted.get(url).json()["snapshot"]["confirmedVersion"] == 2
        current = restarted.post(url + "/packets", json=new).json()
        path = url + "/packets/" + current["packetId"] + "/export"
        ticket = restarted.post(path, json=checks).json()["downloadId"]
        file = restarted.get(url + "/downloads/" + ticket)
        assert "入住旧照-01" in file.text and "v2" in file.text
        assert "4,200.00 至 5,000.00" in file.text
        assert file.headers["cache-control"] == "no-store"
