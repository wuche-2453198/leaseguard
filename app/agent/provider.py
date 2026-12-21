"""Read the server's private configuration only on an explicitly enabled request."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

TONGJI_BASE = "https://agi.tongji.edu.cn/v1"
TONGJI_MODEL = "DeepSeek-V4.1-Flash"
CONFIG = Path(__file__).resolve().parents[1] / ".env"
KEYS = ("LG_BASE_URL", "LG_MODEL", "LG_API_KEY")


class RequestFailed(ConnectionError):
    def __init__(self, status: int):
        self.status = status
        super().__init__("provider request failed")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class MissingConfiguration(ValueError):
    pass


@dataclass(frozen=True)
class Settings:
    base: str
    model: str
    key: str = field(repr=False)


def settings() -> Settings:
    values = {k: os.getenv(k, "").strip() for k in KEYS}
    if not all(values.values()) and CONFIG.is_file():
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            name = name.strip()
            if name in values and not values[name]:
                values[name] = value.strip().strip("\"'")
    if not all(values.values()):
        raise MissingConfiguration("缺少服务配置")
    base, model, key = (values[k] for k in KEYS)
    if (
        base.rstrip("/") != TONGJI_BASE
        or model != TONGJI_MODEL
        or not key.isascii()
        or not key.isprintable()
        or " " in key
    ):
        raise MissingConfiguration("无效的服务配置")
    return Settings(base.rstrip("/"), model, key)


def complete(prompt: str, goal: str, *, max_tokens: int = 8) -> bytes:
    if not 1 <= max_tokens <= 128 and max_tokens not in (1024, 3072):
        raise ValueError("invalid output limit")
    config = settings()
    body = json.dumps(
        {
            "model": config.model,
            "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": goal}],
            "temperature": 0,
            "reasoning_effort": "none",
            "max_tokens": max_tokens,
            "stream": False,
        },
        ensure_ascii=False,
    ).encode()
    request = Request(
        config.base + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + config.key},
    )
    try:
        # Only this allowlisted endpoint goes direct. Leave the process proxy settings intact.
        opener = build_opener(ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=45 if max_tokens > 128 else 12) as response:
            if response.status != 200:
                raise ConnectionError("provider request failed")
            return response.read(32769 if max_tokens > 128 else 16385)
    except HTTPError as error:
        error.close()
        raise RequestFailed(error.code) from None
