"""Round 8: item-level evidence planning against the real archive worker."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from backend.db import SessionLocal
from backend.main import app
from backend.models import StoredFile
from backend.tests.test_mvp_domain import _create_case, _drain_jobs, _register


def _command(action: str, expected_rev: int, request_id: str, **fields):
    return {
        "action": action,
        "expectedRev": expected_rev,
        "requestId": request_id,
        **fields,
    }


def _plan(client: TestClient, headers: dict[str, str], case: str) -> dict:
    response = client.get(f"/api/v1/cases/{case}/agent/items", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _post(
    client: TestClient,
    headers: dict[str, str],
    case: str,
    payload: dict,
    status: int = 200,
):
    response = client.post(
        f"/api/v1/cases/{case}/agent/items", headers=headers, json=payload
    )
    assert response.status_code == status, response.text
    return response.json() if status == 200 else response


def _upload_evidence(
    client: TestClient,
    headers: dict[str, str],
    case: str,
    name: str,
    content: bytes,
    checklist_key: str = "entry",
) -> tuple[str, str]:
    uploaded = client.post(
        f"/api/v1/cases/{case}/files",
        headers=headers,
        data={"kind": "evidence"},
        files={"file": (name, content, "text/plain")},
    )
    assert uploaded.status_code == 201, uploaded.text
    added = client.post(
        f"/api/v1/cases/{case}/evidence",
        headers=headers,
        json={
            "file_id": uploaded.json()["id"],
            "checklist_key": checklist_key,
            "captured_at": "2026-12-20T10:00:00+08:00",
        },
    )
    assert added.status_code == 201, added.text
    return added.json()["id"], uploaded.json()["id"]


def _item(plan: dict, item_id: str) -> dict:
    return next(item for item in plan["items"] if item["focus"]["itemId"] == item_id)


def test_statement_separates_authority_and_relocation_and_replays():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        empty = _plan(client, headers, case)
        assert empty["revision"] == 0 and empty["items"] == []

        statement = _command(
            "statement",
            0,
            "s-1",
            text="房子是转租的，需要核对原房东授权；后来换房，也要核对新房产权和换房交接记录。",
        )
        plan = _post(client, headers, case, statement)
        assert plan["revision"] == 1
        by_topic = {item["topic"]: item for item in plan["items"]}
        assert set(by_topic) == {"authority", "relocation"}
        authority = by_topic["authority"]
        relocation = by_topic["relocation"]
        assert authority["required"] == ["upstream", "authorization", "ownership"]
        assert relocation["required"] == ["rider", "handover", "ownership"]
        assert authority["focus"]["itemId"] != relocation["focus"]["itemId"]
        assert (
            "ownership" in authority["missing"] and "ownership" in relocation["missing"]
        )
        assert plan["focusId"] == relocation["focus"]["itemId"]

        # A network retry with the same requestId and body is idempotent.
        replay = _post(client, headers, case, statement)
        assert replay["revision"] == 1
        assert len(replay["items"]) == 2

        # Reusing a requestId for a different command is a conflict, not a new write.
        conflict = _post(
            client,
            headers,
            case,
            _command("statement", 1, "s-1", text="另一条合成陈述"),
            status=409,
        )
        assert "请求号" in conflict.json()["detail"]

        plan = _post(
            client,
            headers,
            case,
            _command("focus", 1, "s-2", itemId=authority["focus"]["itemId"]),
        )
        assert plan["focusId"] == authority["focus"]["itemId"]
        assert plan["nextKind"] == "upstream"
        plan = _post(
            client,
            headers,
            case,
            _command(
                "answer",
                2,
                "s-3",
                itemId=authority["focus"]["itemId"],
                kind="upstream",
                answer="missing",
            ),
        )
        assert plan["nextKind"] == "authorization"
        assert _item(plan, authority["focus"]["itemId"])["answers"] == {
            "upstream": "missing"
        }
        assert _item(plan, relocation["focus"]["itemId"])["answers"] == {}


def test_two_deduction_items_keep_gaps_separate_and_reject_shared_file():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        claim_lock = client.post(
            f"/api/v1/cases/{case}/claims",
            headers=headers,
            json={
                "title": "换锁费",
                "amount": 360,
                "category": "repair",
                "description": "合成主张",
            },
        )
        claim_pipe = client.post(
            f"/api/v1/cases/{case}/claims",
            headers=headers,
            json={
                "title": "水管维修费",
                "amount": 720,
                "category": "repair",
                "description": "合成主张",
            },
        )
        assert claim_lock.status_code == 201 and claim_pipe.status_code == 201
        plan = _post(
            client,
            headers,
            case,
            _command(
                "add",
                0,
                "add-1",
                label="换锁",
                topic="deduction",
                claimId=claim_lock.json()["id"],
            ),
        )
        lock_item = plan["items"][0]
        assert lock_item["focus"]["claimId"] == claim_lock.json()["id"]
        assert lock_item["missing"] == ["invoice", "breakdown"]
        assert plan["nextKind"] == "invoice"

        plan = _post(
            client,
            headers,
            case,
            _command(
                "add",
                1,
                "add-2",
                label="水管维修",
                topic="deduction",
                claimId=claim_pipe.json()["id"],
            ),
        )
        pipe_item = _item(plan, plan["focusId"])
        assert pipe_item["label"] == "水管维修"
        assert pipe_item["missing"] == ["invoice", "breakdown"]

        lock_id = lock_item["focus"]["itemId"]
        pipe_id = pipe_item["focus"]["itemId"]
        plan = _post(
            client,
            headers,
            case,
            _command("focus", 2, "focus-1", itemId=lock_id),
        )
        assert plan["focusId"] == lock_id
        plan = _post(
            client,
            headers,
            case,
            _command(
                "answer", 3, "ans-1", itemId=lock_id, kind="invoice", answer="available"
            ),
        )
        assert _item(plan, lock_id)["answers"] == {"invoice": "available"}
        assert plan["nextKind"] == "breakdown"

        evidence_id, file_id = _upload_evidence(
            client, headers, case, "breakdown.txt", b"lock breakdown", "item:breakdown"
        )
        plan = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                4,
                "bind-1",
                itemId=lock_id,
                kind="breakdown",
                evidenceId=evidence_id,
            ),
        )
        lock_view = _item(plan, lock_id)
        # A staged file is linked but not yet an archived fact; it remains a gap.
        assert lock_view["missing"] == ["invoice", "breakdown"]
        assert lock_view["refs"][0]["status"] == "staging"
        assert plan["nextKind"] is None
        assert "上传已找到的材料" in plan["question"]
        pipe_view = _item(plan, pipe_id)
        assert pipe_view["missing"] == ["invoice", "breakdown"]
        assert pipe_view["refs"] == []
        assert pipe_view["answers"] == {}

        plan = _post(
            client, headers, case, _command("focus", 5, "focus-2", itemId=pipe_id)
        )
        blocked = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                6,
                "bind-2",
                itemId=pipe_id,
                kind="breakdown",
                evidenceId=evidence_id,
            ),
            status=409,
        )
        assert "已关联" in blocked.json()["detail"]

        # The same bytes uploaded again still deduplicate to one content hash and
        # cannot fill the second item's gap.
        uploaded_again = client.post(
            f"/api/v1/cases/{case}/files",
            headers=headers,
            data={"kind": "evidence"},
            files={"file": ("breakdown-copy.txt", b"lock breakdown", "text/plain")},
        )
        assert uploaded_again.status_code == 201
        assert uploaded_again.json()["id"] == file_id
        added_again = client.post(
            f"/api/v1/cases/{case}/evidence",
            headers=headers,
            json={
                "file_id": file_id,
                "checklist_key": "item:breakdown",
                "captured_at": "2026-12-20T10:00:00+08:00",
            },
        )
        assert added_again.status_code == 201
        blocked_again = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                plan["revision"],
                "bind-3",
                itemId=pipe_id,
                kind="breakdown",
                evidenceId=added_again.json()["id"],
            ),
            status=409,
        )
        assert "已关联" in blocked_again.json()["detail"]

        wrong_kind = _post(
            client,
            headers,
            case,
            _command(
                "answer",
                plan["revision"],
                "ans-bad",
                itemId=pipe_id,
                kind="photo",
                answer="missing",
            ),
            status=422,
        )
        assert "不匹配" in wrong_kind.json()["detail"]
        still = _plan(client, headers, case)
        assert _item(still, lock_id)["answers"] == {"invoice": "available"}
        assert _item(still, lock_id)["refs"][0]["status"] == "staging"


def test_archive_worker_updates_plan_and_checks_require_current_version():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        plan = _post(
            client,
            headers,
            case,
            _command("add", 0, "add-1", label="换锁", topic="deduction"),
        )
        item_id = plan["focusId"]
        invoice_id, invoice_file = _upload_evidence(
            client, headers, case, "invoice.txt", b"invoice for lock", "item:invoice"
        )
        plan = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                1,
                "bind-1",
                itemId=item_id,
                kind="invoice",
                evidenceId=invoice_id,
            ),
        )
        assert plan["revision"] == 2
        assert plan["nextKind"] == "breakdown"
        assert _item(plan, item_id)["refs"][0]["status"] == "staging"

        queued = client.post(f"/api/v1/evidence/{invoice_id}/archive", headers=headers)
        assert queued.status_code == 202, queued.text
        before_worker = _plan(client, headers, case)
        assert before_worker["revision"] == 2
        assert _item(before_worker, item_id)["refs"][0]["status"] == "staging"
        _drain_jobs()
        after_worker = _plan(client, headers, case)
        assert after_worker["revision"] == 3
        assert after_worker["lastEvent"] == "archive"
        assert _item(after_worker, item_id)["refs"][0]["status"] == "pending"
        assert after_worker["nextKind"] == "breakdown"

        stale = _post(
            client,
            headers,
            case,
            _command(
                "answer", 2, "stale", itemId=item_id, kind="breakdown", answer="missing"
            ),
            status=409,
        )
        assert "刷新" in stale.json()["detail"]
        checked = _post(
            client,
            headers,
            case,
            _command("check", 3, "check-1", itemId=item_id, evidenceId=invoice_id),
        )
        assert checked["revision"] == 4
        assert _item(checked, item_id)["refs"][0]["status"] == "checked"
        assert _item(checked, item_id)["missing"] == ["breakdown"]
        assert checked["nextKind"] == "breakdown"
        again = _post(
            client,
            headers,
            case,
            _command("check", 4, "check-again", itemId=item_id, evidenceId=invoice_id),
            status=409,
        )
        assert "仅可核对" in again.json()["detail"]

        breakdown_id, breakdown_file = _upload_evidence(
            client,
            headers,
            case,
            "breakdown.txt",
            b"breakdown for lock",
            "item:breakdown",
        )
        plan = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                4,
                "bind-2",
                itemId=item_id,
                kind="breakdown",
                evidenceId=breakdown_id,
            ),
        )
        assert plan["revision"] == 5
        assert plan["nextKind"] is None
        assert "待归档" in plan["question"]
        assert (
            client.post(
                f"/api/v1/evidence/{breakdown_id}/archive", headers=headers
            ).status_code
            == 202
        )
        _drain_jobs()
        plan = _plan(client, headers, case)
        assert plan["revision"] == 6
        view = _item(plan, item_id)
        assert view["status"] == "pending"
        assert view["pending"] == ["breakdown"]
        assert "对照原件" in plan["question"]
        plan = _post(
            client,
            headers,
            case,
            _command("check", 6, "check-2", itemId=item_id, evidenceId=breakdown_id),
        )
        assert plan["revision"] == 7
        view = _item(plan, item_id)
        assert view["status"] == "checked"
        assert view["missing"] == [] and view["pending"] == []
        assert plan["question"] is None

        # An integrity failure becomes an invalid reference and cannot be checked.
        with SessionLocal() as db:
            file = db.get(StoredFile, uuid.UUID(breakdown_file))
            file.sha256 = "0" * 64
            db.commit()
        tampered = _plan(client, headers, case)
        refs = {ref["evidenceId"]: ref for ref in _item(tampered, item_id)["refs"]}
        assert refs[breakdown_id]["status"] == "invalid"
        assert refs[invoice_id]["status"] == "checked"
        assert _item(tampered, item_id)["missing"] == ["breakdown"]
        refused = _post(
            client,
            headers,
            case,
            _command(
                "check", 7, "check-tampered", itemId=item_id, evidenceId=breakdown_id
            ),
            status=409,
        )
        assert "仅可核对" in refused.json()["detail"]
        assert invoice_file


def test_item_plan_ownership_csrf_and_cross_case_evidence():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        plan = _post(
            client,
            headers,
            case,
            _command("add", 0, "add-1", label="换锁", topic="deduction"),
        )
        item_id = plan["focusId"]
        url = f"/api/v1/cases/{case}/agent/items"
        assert (
            client.post(
                url, json=_command("focus", 1, "no-csrf", itemId=None)
            ).status_code
            == 403
        )
        with TestClient(app) as other:
            other_headers = _register(other, "13800138004")
            assert other.get(url).status_code == 403
            assert (
                other.post(
                    url,
                    headers=other_headers,
                    json=_command("focus", 1, "other", itemId=None),
                ).status_code
                == 403
            )
            other_case = _create_case(other, other_headers)
            other_evidence, _ = _upload_evidence(
                other,
                other_headers,
                other_case,
                "other.txt",
                b"other case evidence",
                "item:invoice",
            )
        cross = _post(
            client,
            headers,
            case,
            _command(
                "bind",
                1,
                "cross",
                itemId=item_id,
                kind="invoice",
                evidenceId=other_evidence,
            ),
            status=422,
        )
        assert "本案存证" in cross.json()["detail"]
        unknown = _post(
            client,
            headers,
            case,
            _command("focus", 1, "unknown", itemId=str(uuid.uuid4())),
            status=422,
        )
        assert "没有该物件" in unknown.json()["detail"]
        invalid_action = _post(
            client,
            headers,
            case,
            {"action": "delete", "expectedRev": 1, "requestId": "bad"},
            status=422,
        )
        assert invalid_action.status_code == 422


def test_deleting_claim_removes_linked_item_and_advances_revision():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        claim = (
            client.post(
                f"/api/v1/cases/{case}/claims",
                headers=headers,
                json={
                    "title": "换锁费",
                    "amount": 360,
                    "category": "repair",
                    "description": "合成主张",
                },
            )
            .raise_for_status()
            .json()
        )
        plan = _post(
            client,
            headers,
            case,
            _command(
                "add",
                0,
                "add-claim",
                label="换锁",
                topic="deduction",
                claimId=claim["id"],
            ),
        )
        assert plan["focusId"] == plan["items"][0]["focus"]["itemId"]
        deleted = client.delete(f"/api/v1/claims/{claim['id']}", headers=headers)
        assert deleted.status_code == 204, deleted.text
        plan = _plan(client, headers, case)
        assert plan["revision"] == 2
        assert plan["items"] == []
        assert plan["focusId"] is None
        assert plan["lastEvent"] == "claim_removed"


def test_simulated_evidence_cannot_be_checked_or_used_in_claims_and_exports():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        plan = _post(
            client,
            headers,
            case,
            _command("add", 0, "add-1", label="换锁", topic="deduction"),
        )
        item_id = plan["focusId"]
        evidence_id, _ = _upload_evidence(
            client, headers, case, "simulation.txt", b"simulation only", "simulation"
        )
        plan = _post(
            client,
            headers,
            case,
            _command("bind", 1, "bind-1", itemId=item_id, kind="invoice", evidenceId=evidence_id),
        )
        assert _item(plan, item_id)["refs"][0]["simulated"] is True
        assert client.post(f"/api/v1/evidence/{evidence_id}/archive", headers=headers).status_code == 202
        _drain_jobs()
        plan = _plan(client, headers, case)
        assert _item(plan, item_id)["refs"][0]["status"] == "pending"
        refused = _post(
            client,
            headers,
            case,
            _command("check", plan["revision"], "check-sim", itemId=item_id, evidenceId=evidence_id),
            status=409,
        )
        assert "仅可核对" in refused.json()["detail"]
        claim = client.post(
            f"/api/v1/cases/{case}/claims",
            headers=headers,
            json={
                "title": "模拟主张",
                "amount": 100,
                "category": "repair",
                "description": "不应使用模拟材料",
                "evidence_item_id": evidence_id,
            },
        )
        assert claim.status_code == 422
        assert client.post(f"/api/v1/cases/{case}/evidence/export", headers=headers).status_code == 409


def test_unchecked_or_detached_item_evidence_is_not_listed_in_material():
    """An archived but unchecked item file must not silently enter a packet."""
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        claim = client.post(
            f"/api/v1/cases/{case}/claims",
            headers=headers,
            json={"title": "换锁", "amount": 360, "category": "repair", "description": "合成主张"},
        ).raise_for_status().json()
        plan = _post(
            client,
            headers,
            case,
            _command(
                "add",
                0,
                "add-1",
                label="换锁",
                topic="deduction",
                claimId=claim["id"],
            ),
        )
        item_id = plan["focusId"]
        evidence_id, _ = _upload_evidence(
            client,
            headers,
            case,
            "evidence-01-entry.png",
            b"synthetic entry photo placeholder",
            "item:invoice",
        )
        _post(
            client,
            headers,
            case,
            _command("bind", 1, "bind-1", itemId=item_id, kind="invoice", evidenceId=evidence_id),
        )
        assert client.post(f"/api/v1/evidence/{evidence_id}/archive", headers=headers).status_code == 202
        _drain_jobs()
        # Archived, linked, but deliberately not checked yet.
        plan = _plan(client, headers, case)
        assert _item(plan, item_id)["refs"][0]["status"] == "pending"
        reconciliation = client.post(
            f"/api/v1/cases/{case}/reconciliations",
            headers=headers,
            json={"deposit_amount": 2800, "disputed_amount": 0},
        ).raise_for_status().json()
        client.post(
            f"/api/v1/reconciliations/{reconciliation['id']}/confirm", headers=headers
        ).raise_for_status()
        material = client.post(
            f"/api/v1/cases/{case}/materials", headers=headers, json={"channel": "12315"}
        ).raise_for_status().json()
        assert "evidence-01-entry.png" not in material["content"]["evidence_directory"]
        assert all("item:invoice" not in row["event"] for row in material["content"]["timeline"])

        detached = _post(
            client,
            headers,
            case,
            _command("detach", plan["revision"], "detach-1", itemId=item_id, evidenceId=evidence_id),
        )
        assert detached["revision"] == plan["revision"] + 1
        materials = client.get(f"/api/v1/cases/{case}/materials", headers=headers).json()
        assert next(row for row in materials if row["id"] == material["id"])["status"] == "invalidated"
        reassembled = client.post(
            f"/api/v1/cases/{case}/materials", headers=headers, json={"channel": "12315"}
        ).raise_for_status().json()
        assert "evidence-01-entry.png" not in reassembled["content"]["evidence_directory"]


def test_checked_item_evidence_and_legacy_archive_are_listed_in_material():
    with TestClient(app) as client:
        headers = _register(client)
        case = _create_case(client, headers)
        claim = client.post(
            f"/api/v1/cases/{case}/claims",
            headers=headers,
            json={"title": "换锁", "amount": 360, "category": "repair", "description": "合成主张"},
        ).raise_for_status().json()
        plan = _post(
            client,
            headers,
            case,
            _command(
                "add",
                0,
                "add-1",
                label="换锁",
                topic="deduction",
                claimId=claim["id"],
            ),
        )
        item_id = plan["focusId"]
        item_evidence, _ = _upload_evidence(
            client, headers, case, "receipt.txt", b"synthetic repair receipt", "item:invoice"
        )
        _post(
            client,
            headers,
            case,
            _command("bind", 1, "bind-1", itemId=item_id, kind="invoice", evidenceId=item_evidence),
        )
        assert client.post(f"/api/v1/evidence/{item_evidence}/archive", headers=headers).status_code == 202
        _drain_jobs()
        plan = _plan(client, headers, case)
        _post(
            client,
            headers,
            case,
            _command("check", plan["revision"], "check-1", itemId=item_id, evidenceId=item_evidence),
        )

        legacy_evidence, _ = _upload_evidence(
            client, headers, case, "legacy-entry.txt", b"synthetic legacy entry photo", "entry"
        )
        assert client.post(f"/api/v1/evidence/{legacy_evidence}/archive", headers=headers).status_code == 202
        _drain_jobs()
        reconciliation = client.post(
            f"/api/v1/cases/{case}/reconciliations",
            headers=headers,
            json={"deposit_amount": 2800, "disputed_amount": 0},
        ).raise_for_status().json()
        client.post(
            f"/api/v1/reconciliations/{reconciliation['id']}/confirm", headers=headers
        ).raise_for_status()
        material = client.post(
            f"/api/v1/cases/{case}/materials", headers=headers, json={"channel": "12315"}
        ).raise_for_status().json()
        assert "receipt.txt" in material["content"]["evidence_directory"]
        assert "legacy-entry.txt" in material["content"]["evidence_directory"]


def test_batch_deletion_reopens_only_linked_gaps_and_invalidates_old_commands(client):
    headers = _register(client)
    case = _create_case(client, headers)
    url = f"/api/v1/cases/{case}"
    item = _post(client, headers, case, _command(
        "add", 0, "create", label="门锁", topic="condition"
    ))["focusId"]
    photo, _ = _upload_evidence(client, headers, case, "door.txt", b"synthetic photo")
    staged, _ = _upload_evidence(client, headers, case, "list.txt", b"synthetic list", "item:checklist")
    for revision, kind, eid in [(1, "photo", photo), (2, "checklist", staged)]:
        _post(client, headers, case, _command(
            "bind", revision, kind, itemId=item, kind=kind, evidenceId=eid
        ))
    client.post(f"/api/v1/evidence/{photo}/archive", headers=headers).raise_for_status()
    _drain_jobs()
    _post(client, headers, case, _command("check", 4, "checked", itemId=item, evidenceId=photo))
    result = client.request("DELETE", url + "/evidence", headers=headers,
                            json={"evidence_ids": [photo, staged]}).raise_for_status()
    assert result.json()["invalidated"]
    plan = _plan(client, headers, case)
    assert plan["revision"] == 6 and plan["lastEvent"] == "delete_evidence"
    assert plan["focusId"] == item and plan["nextKind"] == "photo"
    assert _item(plan, item)["missing"] == ["photo", "checklist"]
    assert not _item(plan, item)["refs"]
    _post(client, headers, case, _command("focus", 5, "stale", itemId=None), status=409)
    # Re-adding the same content must no longer hit the old digest binding.
    new, _ = _upload_evidence(client, headers, case, "again.txt", b"synthetic photo")
    _post(client, headers, case, _command(
        "bind", 6, "again", itemId=item, kind="photo", evidenceId=new
    ))
