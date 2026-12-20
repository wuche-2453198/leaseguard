from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values

BACKEND_DIR = Path(__file__).resolve().parents[1]
local_env = dotenv_values(BACKEND_DIR / ".env.local")
os.environ["DATABASE_URL"] = local_env["TEST_DATABASE_URL"]
os.environ["ENVIRONMENT"] = "test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.db import engine
from backend.main import app
from backend.models import Base


@pytest.fixture(scope="session", autouse=True)
def ensure_test_schema():
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def clean_database():
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE audit_events, case_access, cases, user_sessions, "
                "consent_records, users RESTART IDENTITY CASCADE"
            )
        )
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def csrf_headers(response) -> dict[str, str]:
    payload = response if isinstance(response, dict) else response.json()
    return {"X-CSRF-Token": payload["csrf_token"]}
