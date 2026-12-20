from __future__ import annotations

import hashlib
import uuid

from fastapi.testclient import TestClient

from backend.db import SessionLocal
from backend.main import app, issue_staff_account
from backend.models import Case, DisputeMaterial, Notification, Reconciliation, RuleVersion, StoredFile, User
from backend.mvp_service import process_one
from backend.rules import ensure_demo_rule


def _register(client: TestClient, phone: str = "13800138000") -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "phone": phone,
            "display_name": "测试租客",
            "password": "tenant-pass-123",
            "consent_version": "2026-01",
        },
    )
    assert response.status_code == 201, response.text
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _create_case(client: TestClient, csrf: dict[str, str]) -> str:
    response = client.post(
        "/api/cases",
        headers=csrf,
        json={"title": "上海租房原型", "state": {"schemaVersion": 1}},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _drain_jobs() -> None:
    with SessionLocal() as db:
        while process_one(db):
            pass


def test_contract_evidence_reconciliation_and_material_flow():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        contract = (
            "第一条 月租金为3500元，押金为3500元。\n"
            "第二条 租赁期限一年，押金在退租后七日内返还。\n"
            "第三条 房屋的一切维修费用均由乙方承担。\n"
            "第四条 退租时自然损耗可从押金中扣除。"
        ).encode()
        upload = client.post(
            f"/api/v1/cases/{case_id}/files",
            headers=csrf,
            data={"kind": "contract"},
            files={"file": ("contract.txt", contract, "text/plain")},
        )
        assert upload.status_code == 201, upload.text
        contract_file = upload.json()
        same_upload = client.post(
            f"/api/v1/cases/{case_id}/files",
            headers=csrf,
            data={"kind": "contract"},
            files={"file": ("contract-copy.txt", contract, "text/plain")},
        )
        assert same_upload.json()["id"] == contract_file["id"]

        started = client.post(
            f"/api/v1/cases/{case_id}/contract-reviews",
            headers={**csrf, "Idempotency-Key": "review-one"},
            json={"file_id": contract_file["id"]},
        )
        assert started.status_code == 202, started.text
        review_id = started.json()["review"]["id"]
        _drain_jobs()
        review = client.get(f"/api/v1/contract-reviews/{review_id}").json()
        assert review["status"] == "completed"
        assert {item["rule_id"] for item in review["findings"]} == {"R-LEASE-01", "R-LEASE-02"}
        assert review["fields"]["deposit"]["value"] == 3500

        corrected = client.post(
            f"/api/v1/contract-reviews/{review_id}/pages/1/correct",
            headers=csrf,
            json={"text": contract.decode()},
        )
        assert corrected.status_code == 200
        assert corrected.json()["revision"] == 2
        confirm = client.post(f"/api/v1/contract-reviews/{review_id}/confirm", headers=csrf)
        assert confirm.status_code == 200
        letter = client.post(f"/api/v1/contract-reviews/{review_id}/revision-letter", headers=csrf)
        assert letter.status_code == 200
        pdf_response = client.get(letter.json()["download_url"])
        assert pdf_response.status_code == 200
        assert pdf_response.content.startswith(b"%PDF")

        evidence_upload = client.post(
            f"/api/v1/cases/{case_id}/files",
            headers=csrf,
            data={"kind": "evidence"},
            files={"file": ("living-room.txt", "客厅墙面已有划痕。".encode(), "text/plain")},
        )
        evidence_file = evidence_upload.json()
        added = client.post(
            f"/api/v1/cases/{case_id}/evidence",
            headers=csrf,
            json={
                "file_id": evidence_file["id"],
                "checklist_key": "living",
                "captured_at": "2026-03-01T08:00:00+08:00",
            },
        )
        assert added.status_code == 201, added.text
        evidence_id = added.json()["id"]
        attachment = client.get(evidence_file["download_url"])
        assert attachment.headers["content-disposition"].startswith("attachment;")
        inline_preview = client.get(f"{evidence_file['download_url']}?inline=1")
        assert inline_preview.headers["content-disposition"].startswith("inline;")
        archive = client.post(f"/api/v1/evidence/{evidence_id}/archive", headers=csrf)
        assert archive.status_code == 202
        _drain_jobs()
        evidence_list = client.get(f"/api/v1/cases/{case_id}/evidence").json()["items"]
        assert evidence_list[0]["status"] == "archived"
        assert len(evidence_list[0]["chain_hash"]) == 64
        export = client.post(f"/api/v1/cases/{case_id}/evidence/export", headers=csrf)
        assert export.status_code == 200, export.text
        assert len(export.json()["files"]) == 3

        claim = client.post(
            f"/api/v1/cases/{case_id}/claims",
            headers=csrf,
            json={
                "title": "墙面划痕扣款",
                "amount": 800,
                "category": "damage",
                "description": "房东提出整面墙重刷",
                "contract_basis": "第四条：自然损耗可扣除",
                "evidence_item_id": evidence_id,
            },
        )
        assert claim.status_code == 201, claim.text
        reconciliation = client.post(
            f"/api/v1/cases/{case_id}/reconciliations",
            headers=csrf,
            json={"deposit_amount": 3500, "disputed_amount": 6000, "litigation": False},
        )
        assert reconciliation.status_code == 201, reconciliation.text
        reconciliation_id = reconciliation.json()["id"]
        assert reconciliation.json()["result"]["refund_low"] == 2700
        assert client.post(f"/api/v1/reconciliations/{reconciliation_id}/confirm", headers=csrf).status_code == 200
        handoffs = client.get("/api/v1/handoffs").json()
        assert len(handoffs) == 1
        assert handoffs[0]["trigger"] == "amount_over_5000"

        material = client.post(
            f"/api/v1/cases/{case_id}/materials",
            headers=csrf,
            json={"channel": "mediation"},
        )
        assert material.status_code == 201, material.text
        material_id = material.json()["id"]
        assert client.post(f"/api/v1/materials/{material_id}/confirm", headers=csrf).status_code == 200
        material_pdf = client.post(f"/api/v1/materials/{material_id}/export", headers=csrf)
        assert material_pdf.status_code == 200
        assert client.get(material_pdf.json()["download_url"]).content.startswith(b"%PDF")

        second_claim = client.post(
            f"/api/v1/cases/{case_id}/claims",
            headers=csrf,
            json={"title": "清洁费", "amount": 300, "category": "cleaning"},
        )
        assert second_claim.status_code == 201
        with SessionLocal() as db:
            old_reconciliation = db.get(Reconciliation, uuid.UUID(reconciliation_id))
            old_material = db.get(DisputeMaterial, uuid.UUID(material_id))
            assert old_reconciliation.status == "superseded"
            assert old_material.status == "invalidated"
            evidence_file_row = db.get(StoredFile, uuid.UUID(evidence_file["id"]))
            evidence_file_row.sha256 = "0" * 64
            db.commit()
        blocked = client.post(f"/api/v1/cases/{case_id}/evidence/export", headers=csrf)
        assert blocked.status_code == 409


def test_rule_regression_release_and_rollback():
    with TestClient(app) as client:
        with SessionLocal() as db:
            issue_staff_account(db, "operator.one", "运营一号", "operator", "operator-pass-123", None)
            issue_staff_account(db, "admin.one", "管理员一号", "admin", "admin-pass-1234", None)
            ensure_demo_rule(db)
            db.commit()
        operator_login = client.post(
            "/api/auth/login",
            json={"account": "operator.one", "password": "operator-pass-123"},
        )
        assert operator_login.status_code == 200
        operator_csrf = {"X-CSRF-Token": operator_login.json()["csrf_token"]}
        yaml_text = """version: v0.2-test
city: 上海
effective_date: "2026-04-01"
required_fields: []
rules:
  - id: R-TEST-01
    title: 测试条款
    risk_level: high
    match:
      any_keywords: ["禁止养宠物"]
    why: 这是回归测试规则。
    suggestion: 补充例外情形。
    evidence: ["沟通记录"]
    basis: 仅用于测试。
"""
        created = client.post(
            "/api/v1/rule-versions",
            headers=operator_csrf,
            json={
                "yaml_text": yaml_text,
                "city": "上海",
                "effective_date": "2026-04-01",
                "change_note": "增加测试规则",
                "legal_basis": "测试数据",
                "regression_set": [
                    {"text": "房屋内禁止养宠物。", "expected_rule_ids": ["R-TEST-01"]},
                    {"text": "租客应当按时支付租金。", "expected_rule_ids": []},
                ],
            },
        )
        assert created.status_code == 201, created.text
        rule_id = created.json()["id"]
        assert client.post(f"/api/v1/rule-versions/{rule_id}/validate", headers=operator_csrf).status_code == 200
        regressed = client.post(f"/api/v1/rule-versions/{rule_id}/regression", headers=operator_csrf)
        assert regressed.status_code == 200
        assert regressed.json()["status"] == "regression_passed"
        assert regressed.json()["metrics"]["f1"] == 1.0
        assert client.post(f"/api/v1/rule-versions/{rule_id}/gray", headers=operator_csrf).status_code == 403

        admin_login = client.post(
            "/api/auth/login",
            json={"account": "admin.one", "password": "admin-pass-1234"},
        )
        admin_csrf = {"X-CSRF-Token": admin_login.json()["csrf_token"]}
        assert client.post(f"/api/v1/rule-versions/{rule_id}/gray", headers=admin_csrf).json()["status"] == "gray"
        assert client.post(f"/api/v1/rule-versions/{rule_id}/release", headers=admin_csrf).json()["status"] == "released"
        rolled = client.post(f"/api/v1/rule-versions/{rule_id}/rollback", headers=admin_csrf)
        assert rolled.json()["status"] == "rolled_back"
        with SessionLocal() as db:
            demo = db.query(RuleVersion).filter(RuleVersion.version == "v0.1-demo").one()
            assert demo.status == "released"
            demo_id = str(demo.id)
        assert client.post(f"/api/v1/rule-versions/{demo_id}/rollback", headers=admin_csrf).status_code == 409


def test_personal_data_export_and_deletion_remove_case_files():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        uploaded = client.post(
            f"/api/v1/cases/{case_id}/files",
            headers=csrf,
            data={"kind": "attachment"},
            files={"file": ("note.txt", b"private note", "text/plain")},
        )
        assert uploaded.status_code == 201
        other = TestClient(client.app)
        other_csrf = _register(other, "13900139000")
        other_case_id = _create_case(other, other_csrf)
        other_upload = other.post(
            f"/api/v1/cases/{other_case_id}/files",
            headers=other_csrf,
            data={"kind": "attachment"},
            files={"file": ("other-note.txt", b"private note", "text/plain")},
        )
        assert other_upload.status_code == 201
        other_download_url = other_upload.json()["download_url"]
        exported = client.post("/api/v1/me/export", headers=csrf)
        assert exported.status_code == 200
        assert client.get(exported.json()["file"]["download_url"]).status_code == 200
        deleted = client.post("/api/v1/me/deletion", headers=csrf)
        assert deleted.status_code == 202
        assert deleted.json()["deleted_cases"] == 1
        with SessionLocal() as db:
            user = db.query(User).filter(User.display_name == "已删除用户").one()
            assert user.phone is None and user.username is None
            assert db.get(Case, uuid.UUID(case_id)) is None
        shared_file = other.get(other_download_url)
        assert shared_file.status_code == 200
        assert shared_file.content == b"private note"
        relogin = client.post(
            "/api/auth/login",
            json={"account": "13800138000", "password": "tenant-pass-123"},
        )
        assert relogin.status_code == 401


def test_archiving_evidence_invalidates_confirmed_reconciliation_and_materials():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        claim = client.post(
            f"/api/v1/cases/{case_id}/claims",
            headers=csrf,
            json={
                "title": "墙面清洁费",
                "amount": 800,
                "category": "cleaning",
                "description": "房东提出清洁费",
                "contract_basis": "合同第三条",
            },
        )
        assert claim.status_code == 201
        reconciliation = client.post(
            f"/api/v1/cases/{case_id}/reconciliations",
            headers=csrf,
            json={"deposit_amount": 3500, "disputed_amount": 0},
        )
        assert reconciliation.status_code == 201
        reconciliation_id = reconciliation.json()["id"]
        assert client.post(
            f"/api/v1/reconciliations/{reconciliation_id}/confirm",
            headers=csrf,
        ).status_code == 200
        material = client.post(
            f"/api/v1/cases/{case_id}/materials",
            headers=csrf,
            json={"channel": "12315"},
        )
        assert material.status_code == 201
        material_id = material.json()["id"]
        assert client.post(f"/api/v1/materials/{material_id}/confirm", headers=csrf).status_code == 200

        uploaded = client.post(
            f"/api/v1/cases/{case_id}/files",
            headers=csrf,
            data={"kind": "evidence"},
            files={"file": ("entry.txt", b"entry condition", "text/plain")},
        )
        assert uploaded.status_code == 201
        added = client.post(
            f"/api/v1/cases/{case_id}/evidence",
            headers=csrf,
            json={
                "file_id": uploaded.json()["id"],
                "checklist_key": "entry",
                "captured_at": "2026-03-01T08:00:00+08:00",
            },
        )
        assert added.status_code == 201
        assert client.post(f"/api/v1/evidence/{added.json()['id']}/archive", headers=csrf).status_code == 202
        _drain_jobs()

        with SessionLocal() as db:
            old_reconciliation = db.get(Reconciliation, uuid.UUID(reconciliation_id))
            old_material = db.get(DisputeMaterial, uuid.UUID(material_id))
            assert old_reconciliation.status == "superseded"
            assert old_material.status == "invalidated"


def test_multiple_evidence_photos_archive_and_batch_delete_rebuilds_chain():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        uploads = []
        evidence_ids = []
        for index in range(3):
            uploaded = client.post(
                f"/api/v1/cases/{case_id}/files",
                headers=csrf,
                data={"kind": "evidence"},
                files={"file": (f"entry-{index}.png", f"photo-{index}".encode(), "image/png")},
            )
            assert uploaded.status_code == 201
            uploads.append(uploaded.json())
            added = client.post(
                f"/api/v1/cases/{case_id}/evidence",
                headers=csrf,
                json={
                    "file_id": uploaded.json()["id"],
                    "checklist_key": "entry",
                    "captured_at": f"2026-03-01T08:0{index}:00+08:00",
                },
            )
            assert added.status_code == 201
            evidence_ids.append(added.json()["id"])

        for evidence_id in evidence_ids:
            archived = client.post(f"/api/v1/evidence/{evidence_id}/archive", headers=csrf)
            assert archived.status_code == 202
        _drain_jobs()
        listed = client.get(f"/api/v1/cases/{case_id}/evidence").json()["items"]
        assert len(listed) == 3
        assert all(item["status"] == "archived" for item in listed)
        assert len({item["chain_hash"] for item in listed}) == 3

        reconciliation = client.post(
            f"/api/v1/cases/{case_id}/reconciliations",
            headers=csrf,
            json={"deposit_amount": 3500, "disputed_amount": 0},
        )
        assert reconciliation.status_code == 201
        reconciliation_id = reconciliation.json()["id"]

        deleted = client.request(
            "DELETE",
            f"/api/v1/cases/{case_id}/evidence",
            headers=csrf,
            json={"evidence_ids": evidence_ids[:2]},
        )
        assert deleted.status_code == 200, deleted.text
        assert deleted.json()["invalidated"] is True
        assert set(deleted.json()["deleted_ids"]) == set(evidence_ids[:2])

        remaining = client.get(f"/api/v1/cases/{case_id}/evidence").json()["items"]
        assert [item["id"] for item in remaining] == [evidence_ids[2]]
        expected_chain = hashlib.sha256(
            f"GENESIS:{evidence_ids[2]}:{uploads[2]['sha256']}".encode()
        ).hexdigest()
        assert remaining[0]["chain_hash"] == expected_chain
        assert client.get(uploads[0]["download_url"]).status_code == 404
        with SessionLocal() as db:
            assert db.get(Reconciliation, uuid.UUID(reconciliation_id)).status == "superseded"


def test_delete_case_removes_owned_files_and_keeps_shared_content():
    with TestClient(app) as client:
        csrf = _register(client)
        first_case_id = _create_case(client, csrf)
        second_case_id = _create_case(client, csrf)
        first_upload = client.post(
            f"/api/v1/cases/{first_case_id}/files",
            headers=csrf,
            data={"kind": "attachment"},
            files={"file": ("note.txt", b"shared note", "text/plain")},
        )
        second_upload = client.post(
            f"/api/v1/cases/{second_case_id}/files",
            headers=csrf,
            data={"kind": "attachment"},
            files={"file": ("note-copy.txt", b"shared note", "text/plain")},
        )
        assert first_upload.status_code == 201
        assert second_upload.status_code == 201

        other = TestClient(client.app)
        other_csrf = _register(other, "13900139000")
        assert other.delete(f"/api/cases/{first_case_id}", headers=other_csrf).status_code == 404

        deleted = client.delete(f"/api/cases/{first_case_id}", headers=csrf)
        assert deleted.status_code == 200, deleted.text
        assert deleted.json() == {"deleted": True, "case_id": first_case_id}
        assert [item["id"] for item in client.get("/api/cases").json()] == [second_case_id]
        assert client.get(first_upload.json()["download_url"]).status_code == 404
        shared_file = client.get(second_upload.json()["download_url"])
        assert shared_file.status_code == 200
        assert shared_file.content == b"shared note"


def test_tenant_renames_case_with_revision_check():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        renamed = client.put(
            f"/api/cases/{case_id}",
            headers=csrf,
            json={"title": "浦东新名称", "state": {"schemaVersion": 2}, "revision": 1},
        )
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["title"] == "浦东新名称"
        assert renamed.json()["revision"] == 2
        stale = client.put(
            f"/api/cases/{case_id}",
            headers=csrf,
            json={"title": "过期修改", "state": {"schemaVersion": 2}, "revision": 1},
        )
        assert stale.status_code == 409

        other = TestClient(client.app)
        other_csrf = _register(other, "13900139000")
        forbidden = other.put(
            f"/api/cases/{case_id}",
            headers=other_csrf,
            json={"title": "他人修改", "state": {"schemaVersion": 2}, "revision": 2},
        )
        assert forbidden.status_code == 403


def test_notifications_no_longer_have_read_state():
    with TestClient(app) as client:
        csrf = _register(client)
        with SessionLocal() as db:
            user = db.query(User).filter(User.phone == "13800138000").one()
            notification = Notification(user_id=user.id, kind="test", message="测试通知")
            db.add(notification)
            db.commit()
            notification_id = notification.id
        listed = client.get("/api/v1/notifications")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert "read_at" not in listed.json()[0]
        removed = client.post(
            f"/api/v1/notifications/{notification_id}/read",
            headers=csrf,
        )
        assert removed.status_code in (404, 405)


def test_repeated_wrong_passwords_temporarily_lock_account():
    with TestClient(app) as client:
        _register(client)
        client.post("/api/auth/logout", headers={"X-CSRF-Token": client.get("/api/auth/me").json()["csrf_token"]})
        for _ in range(5):
            wrong = client.post(
                "/api/auth/login",
                json={"account": "13800138000", "password": "wrong-password"},
            )
            assert wrong.status_code == 401
        locked = client.post(
            "/api/auth/login",
            json={"account": "13800138000", "password": "tenant-pass-123"},
        )
        assert locked.status_code == 429


def test_handoff_accept_opinion_and_tenant_adoption():
    with TestClient(app) as client:
        csrf = _register(client)
        case_id = _create_case(client, csrf)
        with SessionLocal() as db:
            counsel = issue_staff_account(
                db,
                "counsel.one",
                "顾问一号",
                "counsel",
                "counsel-pass-123",
                None,
            )
            counsel_id = str(counsel.id)
            db.commit()
        granted = client.post(
            f"/api/v1/cases/{case_id}/access",
            headers=csrf,
            json={"user_id": counsel_id},
        )
        assert granted.status_code == 201
        available = client.get("/api/v1/counselors")
        assert available.status_code == 200
        assert any(item["id"] == counsel_id for item in available.json())
        access_list = client.get(f"/api/v1/cases/{case_id}/access")
        assert access_list.status_code == 200
        assert access_list.json()[0]["display_name"] == "顾问一号"
        created = client.post(
            f"/api/v1/cases/{case_id}/handoffs",
            headers=csrf,
            json={"trigger": "tenant_request"},
        )
        assert created.status_code == 201, created.text
        handoff_id = created.json()["id"]

        counsel_login = client.post(
            "/api/auth/login",
            json={"account": "counsel.one", "password": "counsel-pass-123"},
        )
        counsel_csrf = {"X-CSRF-Token": counsel_login.json()["csrf_token"]}
        assert len(client.get("/api/v1/handoffs").json()) == 1
        accepted = client.post(f"/api/v1/handoffs/{handoff_id}/accept", headers=counsel_csrf)
        assert accepted.status_code == 200
        assert accepted.json()["status"] == "accepted"
        opinion = client.post(
            f"/api/v1/handoffs/{handoff_id}/opinion",
            headers=counsel_csrf,
            json={
                "opinion": "请补充退租交接时的房屋照片。",
                "basis": "当前证据只覆盖入住日。",
                "next_action": "补充退租当日照片后再核对扣款。",
            },
        )
        assert opinion.status_code == 200
        assert opinion.json()["status"] == "opinion_returned"

        tenant_login = client.post(
            "/api/auth/login",
            json={"account": "13800138000", "password": "tenant-pass-123"},
        )
        tenant_csrf = {"X-CSRF-Token": tenant_login.json()["csrf_token"]}
        adopted = client.post(
            f"/api/v1/handoffs/{handoff_id}/decision",
            headers=tenant_csrf,
            json={"decision": "adopted"},
        )
        assert adopted.status_code == 200
        assert adopted.json()["status"] == "adopted"
