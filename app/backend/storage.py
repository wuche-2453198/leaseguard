from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .config import settings

STORAGE_ROOT = Path(settings.storage_root).resolve()


def _safe_key(storage_key: str) -> Path:
    root = STORAGE_ROOT.resolve()
    target = (root / storage_key).resolve()
    if root not in target.parents:
        raise ValueError("Invalid storage key")
    return target


def write_bytes(data: bytes) -> tuple[str, str]:
    digest = hashlib.sha256(data).hexdigest()
    storage_key = f"sha256/{digest[:2]}/{digest}"
    target = _safe_key(storage_key)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return storage_key, digest
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        handle.write(data)
        temp_path = Path(handle.name)
    os.replace(temp_path, target)
    return storage_key, digest


def read_bytes(storage_key: str) -> bytes:
    return _safe_key(storage_key).read_bytes()


def verify_file(storage_key: str, expected_sha256: str) -> bool:
    try:
        digest = hashlib.sha256()
        with _safe_key(storage_key).open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
    except OSError:
        return False
    return hmac.compare_digest(digest.hexdigest(), expected_sha256)


def delete_file(storage_key: str) -> None:
    target = _safe_key(storage_key)
    if target.exists():
        target.unlink()


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def make_download_token(file_id: str, ttl_seconds: int = 600) -> str:
    expires = int(datetime.now(timezone.utc).timestamp()) + ttl_seconds
    nonce = _b64(secrets.token_bytes(12))
    payload = f"{file_id}.{expires}.{nonce}".encode()
    signature = hmac.new(settings.app_secret.encode(), payload, hashlib.sha256).digest()
    return f"{_b64(payload)}.{_b64(signature)}"


def verify_download_token(token: str) -> str:
    try:
        payload_part, signature_part = token.split(".", 1)
        payload = _unb64(payload_part)
        signature = _unb64(signature_part)
        expected = hmac.new(settings.app_secret.encode(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Bad signature")
        file_id, expires_raw, _ = payload.decode().split(".", 2)
        if int(expires_raw) < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("Expired token")
        return file_id
    except Exception as exc:
        raise ValueError("Invalid download token") from exc
