"""Round 9. All fixtures are synthetic. No public image, network or model needed."""

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from agent.tools import extract_candidates
from backend.amount_ocr import consensus
from backend.db import SessionLocal
from backend.documents import extract_fields, ocr_needs_review
from backend.main import app
from backend.models import EvidenceItem, StoredFile
from backend.tests.test_evidence_plan import _command, _plan, _post, _upload_evidence
from backend.tests.test_mvp_domain import _create_case, _drain_jobs, _register
from backend.tests.test_review_agent import submit


@pytest.mark.parametrize(
    "text, rent, deposit",
    [
        (
            "房屋租金每月人民币￥：4,800元整，乙方预付押金￥：9,600.50元整。",
            4800,
            9600.50,
        ),
        ("月租金额为２，５００元，保证金为３０００．２５元。", 2500, 3000.25),
        ("月租金为36x）元，押金（待补）。租金为12个月付一次。", None, None),
        ("一年租金为48000元。押金为5,00元。", None, None),
        (
            "月租为2000元。补充约定月租为2600元。押金为2000元。另有押金500元。",
            None,
            None,
        ),
        ("月租金为2800元。押金为12.345元。", 2800, None),
        ("租金押金共计五万元。", None, None),
        ("全年租金及押金为60000元。", None, None),
        ("一年租金加两个月押金共计42000元。", None, None),
    ],
)
def test_money(text, rent, deposit):
    fields = extract_fields([{"text": text}])
    assert fields.get("monthly_rent", {}).get("value") == rent
    assert fields.get("deposit", {}).get("value") == deposit
    if "租金及押金" in text or "共计" in text:
        assert extract_candidates(text) == []
    if deposit:
        assert extract_candidates(text)[0].amountFen == round(deposit * 100)
    else:
        assert ocr_needs_review(text, 0.99)


def test_vote_requires_strict_majority_and_preserves_disagreement():
    assert (
        consensus([("1234", 0.99)] * 2 + [("123", 0.95)] * 2 + [("", 0.9)])[0] is None
    )
    assert consensus([("1234", 0.4)] * 5)[0] is None
    assert consensus([("23x", 0.99)] * 5)[0] is None
    assert consensus([("￥1234.50", 0.75)] * 4 + [("123", 0.97)]) == (
        123450,
        4,
        [{"fen": 123450, "votes": 4}, {"fen": 12300, "votes": 1}],
    )


def test_local_readings_need_explicit_review_and_cannot_replace_text(
    client, monkeypatch
):
    headers = _register(client)
    case = _create_case(client, headers)
    original = "押金￥：3x00元"
    hint = {
        "field": "deposit",
        "candidate_fen": 390000,
        "votes": 4,
        "attempts": 5,
        "variants": [],
        "box": [0, 0, 10, 10],
    }
    pages = [
        {
            "page": 1,
            "text": original,
            "needs_review": True,
            "confidence": 0.96,
            "amount_hints": [hint],
        }
    ]
    monkeypatch.setattr("backend.mvp_service.extract_pages", lambda *_: pages)
    path, review = submit(client, headers, case, "synthetic test only")
    assert review["agent"]["depositFen"] is None and "deposit" not in review["fields"]
    assert client.post(path + "/confirm", headers=headers).status_code == 409
    correct = path + "/pages/1/correct"
    version = {**headers, "X-Review-Version": "1.1"}
    payload = {"text": "押金为3800元。"}
    assert client.post(correct, headers=version, json=payload).status_code == 409
    payload["amounts_reviewed"] = True
    assert client.post(correct, headers=headers, json=payload).status_code == 409
    updated = (
        client.post(correct, headers=version, json=payload).raise_for_status().json()
    )
    assert updated["pages"][0]["ocr_text"] == original
    assert updated["agent"]["depositFen"] == 380000 and not updated["confirmed_at"]
    assert client.post(correct, headers=version, json=payload).status_code == 409
    with TestClient(app) as other:
        _register(other, "13900000001")
        assert other.get(path + "/pages/1/amounts/0").status_code == 403
    assert client.get(path + "/pages/1/amounts/-1").status_code == 404


@pytest.fixture
def dossier(client):
    headers = _register(client)
    case = _create_case(client, headers)
    url = f"/api/v1/cases/{case}"

    def claim(title):
        return (
            client.post(
                url + "/claims",
                headers=headers,
                json={
                    "title": title,
                    "amount": 100,
                    "contract_basis": "合成依据",
                },
            )
            .raise_for_status()
            .json()["id"]
        )

    one, two = claim("合成门锁"), claim("合成水管")
    target = _post(
        client,
        headers,
        case,
        _command("add", 0, "new", topic="deduction", label="门锁", claimId=one),
    )["focusId"]
    eid, fid = _upload_evidence(
        client, headers, case, "synthetic.txt", b"synthetic only", "item:invoice"
    )
    _post(
        client,
        headers,
        case,
        _command("bind", 1, "bind", itemId=target, kind="invoice", evidenceId=eid),
    )

    def decision():
        return client.get(url + "/evidence").json()["items"][0]["admission"]

    assert decision()["reason"] == "staging"
    client.post(f"/api/v1/evidence/{eid}/archive", headers=headers).raise_for_status()
    _drain_jobs()
    assert decision() == {"eligible": False, "reason": "pending", "claim_id": one}

    def choose(cid, previous=None, value=eid):
        return client.put(
            f"/api/v1/claims/{cid}/evidence",
            headers=headers,
            json={"evidence_item_id": value, "previous_evidence_item_id": previous},
        )

    def act(action, expected=200):
        rev = _plan(client, headers, case)["revision"]
        return _post(
            client,
            headers,
            case,
            _command(action, rev, action, itemId=target, evidenceId=eid),
            expected,
        )

    return headers, url, one, two, eid, fid, decision, choose, act


def test_same_admission_for_claim_and_packet_and_detach(client, dossier):
    h, url, one, two, eid, fid, decision, choose, act = dossier
    before = {
        "title": "另一主张",
        "amount": 100,
        "contract_basis": "合成依据",
        "evidence_item_id": eid,
    }
    assert client.post(url + "/claims", headers=h, json=before).status_code == 422
    assert choose(one).status_code == 422
    assert (
        client.post(
            url + "/evidence",
            headers=h,
            json={
                "file_id": fid,
                "checklist_key": "entry",
                "captured_at": "2026-01-01T00:00:00Z",
            },
        ).status_code
        == 409
    )
    act("check")
    assert decision()["eligible"] and decision()["reason"] == "checked"
    assert choose(two).status_code == 422
    assert client.post(url + "/claims", headers=h, json=before).status_code == 422
    assert choose(one).status_code == 200 and choose(one).status_code == 409
    calc = (
        client.post(url + "/reconciliations", headers=h, json={"deposit_amount": 1000})
        .raise_for_status()
        .json()
    )
    assert {c["claim_id"]: c["support"] for c in calc["result"]["claims"]} == {
        one: "supported",
        two: "partial",
    }
    client.post(
        "/api/v1/reconciliations/" + calc["id"] + "/confirm", headers=h
    ).raise_for_status()
    packet = (
        client.post(url + "/materials", headers=h, json={"channel": "12315"})
        .raise_for_status()
        .json()
    )
    manifest = packet["content"]["evidence_manifest"]
    assert [(row["id"], row["claim_id"]) for row in manifest] == [(eid, one)]
    path = "/api/v1/materials/" + packet["id"]
    client.post(path + "/confirm", headers=h).raise_for_status()
    act("detach")
    assert decision()["reason"] == "unlinked"
    assert all(
        c["evidence_item_id"] is None for c in client.get(url + "/claims").json()
    )
    assert client.get(url + "/reconciliations").json()[0]["status"] == "superseded"
    assert client.get(url + "/materials").json()[0]["status"] == "invalidated"
    assert client.post(path + "/export", headers=h).status_code == 409
    assert (
        client.post(
            url + "/materials", headers=h, json={"channel": "12315"}
        ).status_code
        == 409
    )
    fresh = client.post(
        url + "/reconciliations", headers=h, json={"deposit_amount": 1000}
    ).json()
    assert all(c["support"] == "partial" for c in fresh["result"]["claims"])


def test_broken_chain_blocks_check_in_plan_and_claim(client, dossier):
    _, _, one, _, eid, _, decision, choose, act = dossier
    with SessionLocal() as db:
        db.get(EvidenceItem, UUID(eid)).chain_hash = "a" * 64
        db.commit()
    assert decision()["reason"] == "invalid"
    assert choose(one).status_code == 422
    assert act("check", expected=409).status_code == 409


@pytest.mark.parametrize("stage", ["draft", "confirmed", "packet", "export"])
def test_file_integrity_is_rechecked_at_every_transition(client, dossier, stage):
    h, url, one, _, eid, fid, decision, choose, act = dossier
    act("check")
    choose(one).raise_for_status()
    rid = client.post(
        url + "/reconciliations", headers=h, json={"deposit_amount": 1000}
    ).json()["id"]
    confirm = f"/api/v1/reconciliations/{rid}/confirm"
    if stage != "draft":
        client.post(confirm, headers=h).raise_for_status()
    if stage in ("packet", "export"):
        mid = client.post(
            url + "/materials", headers=h, json={"channel": "12315"}
        ).json()["id"]
        packet = f"/api/v1/materials/{mid}"
        if stage == "export":
            client.post(packet + "/confirm", headers=h).raise_for_status()
    with SessionLocal() as db:
        db.get(StoredFile, UUID(fid)).sha256 = "f" * 64
        db.commit()
    assert decision()["reason"] == "invalid"
    if stage == "draft":
        assert client.post(confirm, headers=h).status_code == 409
    if stage in ("packet", "export"):
        assert (
            client.post(
                packet + ("/export" if stage == "export" else "/confirm"), headers=h
            ).status_code
            == 409
        )
    assert (
        client.post(
            url + "/materials", headers=h, json={"channel": "12315"}
        ).status_code
        == 409
    )
    assert (
        client.post(
            url + "/reconciliations", headers=h, json={"deposit_amount": 1000}
        ).status_code
        == 422
    )
    assert client.get(url + "/reconciliations").json()[0]["status"] == "superseded"
    assert choose(one, previous=eid, value=None).status_code == 200


def _legacy_photo(client, headers, case):
    eid, fid = _upload_evidence(
        client, headers, case, "entry.png", b"synthetic entry photo", "entry"
    )
    client.post(f"/api/v1/evidence/{eid}/archive", headers=headers).raise_for_status()
    _drain_jobs()
    return eid, fid


def test_checklist_photo_cannot_revert_to_legacy_by_detaching(client):
    h = _register(client)
    case = _create_case(client, h)
    url = f"/api/v1/cases/{case}"
    eid, _ = _legacy_photo(client, h, case)

    def reason():
        return client.get(url + "/evidence").json()["items"][0]["admission"]["reason"]

    assert reason() == "legacy"
    target = _post(
        client, h, case, _command("add", 0, "new", topic="deduction", label="合成门锁")
    )["focusId"]
    _post(
        client,
        h,
        case,
        _command("bind", 1, "bind", itemId=target, kind="invoice", evidenceId=eid),
    )
    assert reason() == "pending"
    _post(client, h, case, _command("check", 2, "check", itemId=target, evidenceId=eid))
    assert reason() == "checked"
    _post(
        client, h, case, _command("detach", 3, "detach", itemId=target, evidenceId=eid)
    )
    assert reason() == "unlinked"
    assert (
        client.post(
            url + "/claims",
            headers=h,
            json={"title": "合成扣款", "amount": 1, "evidence_item_id": eid},
        ).status_code
        == 422
    )


def test_actual_file_change_invalidates_packet_even_without_deduction(
    client, tmp_path, monkeypatch
):
    from backend import storage

    monkeypatch.setattr(storage, "STORAGE_ROOT", tmp_path)
    h = _register(client)
    case = _create_case(client, h)
    url = f"/api/v1/cases/{case}"
    eid, fid = _legacy_photo(client, h, case)
    rid = (
        client.post(url + "/reconciliations", headers=h, json={"deposit_amount": 900})
        .raise_for_status()
        .json()["id"]
    )
    client.post(
        "/api/v1/reconciliations/" + rid + "/confirm", headers=h
    ).raise_for_status()
    packet = (
        client.post(url + "/materials", headers=h, json={"channel": "12315"})
        .raise_for_status()
        .json()
    )
    assert packet["content"]["evidence_manifest"][0]["id"] == eid
    path = "/api/v1/materials/" + packet["id"]
    client.post(path + "/confirm", headers=h).raise_for_status()
    with SessionLocal() as db:
        key = db.get(StoredFile, UUID(fid)).storage_key
    (tmp_path / key).write_bytes(b"damaged fixture")
    assert (
        client.get(url + "/evidence").json()["items"][0]["admission"]["reason"]
        == "invalid"
    )
    assert client.get(url + "/reconciliations").json()[0]["status"] == "confirmed"
    assert client.get(url + "/materials").json()[0]["status"] == "invalidated"
    assert client.post(path + "/export", headers=h).status_code == 409
    fresh = (
        client.post(url + "/materials", headers=h, json={"channel": "12315"})
        .raise_for_status()
        .json()
    )
    assert fresh["content"]["evidence_manifest"] == []
    assert fresh["content"]["timeline"] == []
