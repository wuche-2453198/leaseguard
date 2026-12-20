from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.db import SessionLocal
from backend.main import issue_staff_account
from backend.models import User

from .conftest import csrf_headers


def register_tenant(client: TestClient, phone: str = "13800138000") -> dict:
    registered = client.post(
        "/api/auth/register",
        json={
            "phone": phone,
            "display_name": "测试租客",
            "password": "TenantPass!2026",
            "consent_version": "mvp-2026-12",
        },
    )
    assert registered.status_code == 201, registered.text
    return registered.json()


def create_staff(username: str, role: str, password: str = "StrongPass!2026") -> None:
    with SessionLocal() as db:
        issue_staff_account(db, username, f"{role} 测试员", role, password, None)
        db.commit()


def create_and_login_staff(client: TestClient, username: str, role: str) -> dict:
    create_staff(username, role)
    logged_in = client.post(
        "/api/auth/login",
        json={"account": username, "password": "StrongPass!2026"},
    )
    assert logged_in.status_code == 200, logged_in.text
    payload = logged_in.json()
    assert payload["authenticated"] is True
    assert payload["user"]["role"] == role
    return payload


def test_public_registration_only_creates_tenant_and_password_login_works(client: TestClient):
    rejected = client.post(
        "/api/auth/register",
        json={
            "phone": "13800138000",
            "display_name": "越权用户",
            "password": "TenantPass!2026",
            "consent_version": "mvp-2026-12",
            "role": "admin",
        },
    )
    assert rejected.status_code == 422

    verified = register_tenant(client)
    assert verified["user"]["role"] == "tenant"
    assert verified["authenticated"] is True
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["role"] == "tenant"

    duplicate = client.post(
        "/api/auth/register",
        json={
            "phone": "13800138000",
            "display_name": "重复用户",
            "password": "TenantPass!2026",
            "consent_version": "mvp-2026-12",
        },
    )
    assert duplicate.status_code == 409

    wrong = TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "13800138000", "password": "WrongPassword"},
    )
    assert wrong.status_code == 401
    correct = TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "13800138000", "password": "TenantPass!2026"},
    )
    assert correct.status_code == 200
    assert correct.json()["user"]["role"] == "tenant"
    unknown = TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "missing.user", "password": "TenantPass!2026"},
    )
    assert unknown.status_code == 401


def test_case_persistence_optimistic_lock_and_owner_isolation(client: TestClient):
    registered = register_tenant(client)
    csrf = csrf_headers(registered)
    created = client.post(
        "/api/cases",
        headers=csrf,
        json={"title": "沪租 2026-03-018", "state": {"schemaVersion": 1, "claims": []}},
    )
    assert created.status_code == 201, created.text
    case = created.json()
    assert case["revision"] == 1

    updated = client.put(
        f"/api/cases/{case['id']}",
        headers=csrf,
        json={"title": "沪租 2026-03-018", "state": {"schemaVersion": 1, "claims": [1]}, "revision": 1},
    )
    assert updated.status_code == 200
    assert updated.json()["revision"] == 2

    stale = client.put(
        f"/api/cases/{case['id']}",
        headers=csrf,
        json={"title": "沪租 2026-03-018", "state": {"schemaVersion": 1, "claims": [2]}, "revision": 1},
    )
    assert stale.status_code == 409
    assert len(client.get("/api/cases").json()) == 1

    other = TestClient(client.app)
    register_tenant(other, "13900139000")
    assert other.get("/api/cases").json() == []
    denied = other.get(f"/api/cases/{case['id']}")
    assert denied.status_code == 403


def test_csrf_and_logout_revoke_session(client: TestClient):
    registered = register_tenant(client)
    no_csrf = client.post("/api/cases", json={"title": "无令牌案件", "state": {}})
    assert no_csrf.status_code == 403
    logout = client.post("/api/auth/logout", headers=csrf_headers(registered))
    assert logout.status_code == 200
    anonymous = client.get("/api/auth/me")
    assert anonymous.status_code == 200
    assert anonymous.json()["authenticated"] is False


def test_admin_issues_staff_and_role_cannot_escalate_through_registration(client: TestClient):
    admin_login = create_and_login_staff(client, "admin.one", "admin")
    admin_headers = csrf_headers(admin_login)
    assert client.get("/api/admin/staff-accounts").status_code == 200
    short_password = client.post(
        "/api/admin/staff-accounts",
        headers=admin_headers,
        json={
            "username": "counsel.short",
            "display_name": "弱密码顾问",
            "role": "counsel",
            "password": "short",
        },
    )
    assert short_password.status_code == 422
    created = client.post(
        "/api/admin/staff-accounts",
        headers=admin_headers,
        json={
            "username": "counsel.one",
            "display_name": "陈顾问",
            "role": "counsel",
            "password": "AnotherPass!2026",
        },
    )
    assert created.status_code == 201, created.text
    assert "activation_code" not in created.json()
    assert created.json()["user"]["role"] == "counsel"
    assert created.json()["user"]["status"] == "active"

    counsel = TestClient(client.app)
    login = counsel.post(
        "/api/auth/login",
        json={"account": "  COUNSEL.ONE  ", "password": "AnotherPass!2026"},
    )
    assert login.status_code == 200, login.text
    assert login.json()["authenticated"] is True
    assert login.json()["user"]["role"] == "counsel"
    assert counsel.get("/api/auth/me").json()["user"]["role"] == "counsel"
    removed_activation = counsel.post(
        "/api/auth/staff/activate",
        json={
            "username": "counsel.one",
            "activation_code": "LGA-00000000-00000000",
            "password": "AnotherPass!2026",
        },
    )
    assert removed_activation.status_code == 404
    removed_reissue = client.post(
        f"/api/admin/staff-accounts/{created.json()['user']['id']}/reissue",
        headers=admin_headers,
    )
    assert removed_reissue.status_code == 404
    assert created.json()["user"]["role"] != "tenant"


def test_counsel_case_acl_limited_handoff_edit_and_admin_cannot_read(client: TestClient):
    tenant_login = register_tenant(client)
    tenant_headers = csrf_headers(tenant_login)
    created = client.post(
        "/api/cases",
        headers=tenant_headers,
        json={
            "title": "沪租 2026-03-018",
            "state": {
                "schemaVersion": 1,
                "claims": [],
                "handoff": {"status": "pending"},
                "audit": [],
                "review": {"selectedRiskIds": ["R-01"]},
            },
        },
    ).json()
    with SessionLocal() as db:
        counsel_user = db.scalar(select(User).where(User.username == "counsel.two"))
        assert counsel_user is None

    admin = TestClient(client.app)
    admin_login = create_and_login_staff(admin, "admin.two", "admin")
    admin_headers = csrf_headers(admin_login)
    issued = admin.post(
        "/api/admin/staff-accounts",
        headers=admin_headers,
        json={
            "username": "counsel.two",
            "display_name": "复核顾问",
            "role": "counsel",
            "password": "CounselPass!2026",
        },
    ).json()
    with SessionLocal() as db:
        counsel = db.scalar(select(User).where(User.username == "counsel.two"))
        assert counsel is not None
        counsel_id = str(counsel.id)

    counsel_client = TestClient(client.app)
    login = counsel_client.post(
        "/api/auth/login",
        json={"account": "counsel.two", "password": "CounselPass!2026"},
    ).json()
    assert login["authenticated"] is True
    granted = client.post(
        f"/api/v1/cases/{created['id']}/access",
        headers=tenant_headers,
        json={"user_id": counsel_id},
    )
    assert granted.status_code == 201, granted.text
    counsel_headers = csrf_headers(login)
    assert counsel_client.get("/api/cases").status_code == 200
    assert counsel_client.get(f"/api/cases/{created['id']}").status_code == 200

    denied_content = counsel_client.put(
        f"/api/cases/{created['id']}",
        headers=counsel_headers,
        json={
            "title": "沪租 2026-03-018",
            "state": {
                "schemaVersion": 1,
                "claims": ["tampered"],
                "handoff": {"status": "accepted"},
                "audit": [],
                "review": {"selectedRiskIds": ["R-01"]},
            },
            "revision": 1,
        },
    )
    assert denied_content.status_code == 403
    allowed_handoff = counsel_client.put(
        f"/api/cases/{created['id']}",
        headers=counsel_headers,
        json={
            "title": "沪租 2026-03-018",
            "state": {
                "schemaVersion": 1,
                "claims": [],
                "handoff": {"status": "accepted"},
                "audit": [],
                "review": {"selectedRiskIds": ["R-01"]},
            },
            "revision": 1,
        },
    )
    assert allowed_handoff.status_code == 200, allowed_handoff.text
    assert admin.get(f"/api/cases/{created['id']}").status_code == 403


def test_admin_can_disable_staff_and_revoke_existing_session(client: TestClient):
    admin = TestClient(client.app)
    admin_login = create_and_login_staff(admin, "admin.three", "admin")
    admin_headers = csrf_headers(admin_login)
    issued = admin.post(
        "/api/admin/staff-accounts",
        headers=admin_headers,
        json={
            "username": "operator.one",
            "display_name": "标注员",
            "role": "operator",
            "password": "OperatorPass!2026",
        },
    ).json()
    worker = TestClient(client.app)
    login = worker.post(
        "/api/auth/login",
        json={"account": "operator.one", "password": "OperatorPass!2026"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "operator"
    assert worker.get("/api/auth/me").status_code == 200
    disabled = admin.patch(
        f"/api/admin/staff-accounts/{issued['user']['id']}",
        headers=admin_headers,
        json={"status": "disabled"},
    )
    assert disabled.status_code == 200
    assert worker.get("/api/auth/me").json()["authenticated"] is False
    blocked_login = TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "operator.one", "password": "OperatorPass!2026"},
    )
    assert blocked_login.status_code == 403


def test_admin_api_and_cli_can_reset_staff_password(client: TestClient):
    admin_login = create_and_login_staff(client, "admin.reset", "admin")
    admin_headers = csrf_headers(admin_login)
    created = client.post(
        "/api/admin/staff-accounts",
        headers=admin_headers,
        json={
            "username": "counsel.reset",
            "display_name": "重置顾问",
            "role": "counsel",
            "password": "OriginalPass!2026",
        },
    )
    assert created.status_code == 201, created.text
    target_id = created.json()["user"]["id"]
    endpoint = f"/api/admin/staff-accounts/{target_id}/reset-password"

    staff = TestClient(client.app)
    assert staff.post(
        "/api/auth/login",
        json={"account": "counsel.reset", "password": "OriginalPass!2026"},
    ).status_code == 200
    assert staff.get("/api/auth/me").json()["authenticated"] is True

    assert client.post(endpoint, json={"password": "ApiReset!2026"}).status_code == 403
    assert client.post(endpoint, headers=admin_headers, json={"password": "short"}).status_code == 422
    reset = client.post(endpoint, headers=admin_headers, json={"password": "ApiReset!2026"})
    assert reset.status_code == 200, reset.text
    assert reset.json()["reset"] is True
    assert reset.json()["user"]["username"] == "counsel.reset"
    assert "password" not in reset.json()
    assert staff.get("/api/auth/me").json()["authenticated"] is False
    assert TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "counsel.reset", "password": "OriginalPass!2026"},
    ).status_code == 401

    staff_after_api = TestClient(client.app)
    assert staff_after_api.post(
        "/api/auth/login",
        json={"account": "counsel.reset", "password": "ApiReset!2026"},
    ).status_code == 200
    assert staff_after_api.get("/api/auth/me").json()["authenticated"] is True

    cli_result = subprocess.run(
        [
            sys.executable,
            "-m",
            "backend.cli",
            "reset-password",
            "--username",
            "counsel.reset",
            "--password-stdin",
        ],
        input="CliReset!2026\n",
        text=True,
        capture_output=True,
        cwd=Path(__file__).resolve().parents[2],
        env=os.environ.copy(),
    )
    assert cli_result.returncode == 0, cli_result.stderr
    assert "Password reset for counsel.reset" in cli_result.stdout
    assert "Revoked 1 active session" in cli_result.stdout
    assert staff_after_api.get("/api/auth/me").json()["authenticated"] is False
    assert TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "counsel.reset", "password": "ApiReset!2026"},
    ).status_code == 401
    assert TestClient(client.app).post(
        "/api/auth/login",
        json={"account": "counsel.reset", "password": "CliReset!2026"},
    ).status_code == 200

    tenant = TestClient(client.app)
    tenant_login = register_tenant(tenant, "13700137000")
    denied = tenant.post(
        endpoint,
        headers=csrf_headers(tenant_login),
        json={"password": "TenantReset!2026"},
    )
    assert denied.status_code == 403
