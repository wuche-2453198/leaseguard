"""Server-side model provider configuration and bounded OpenAI-compatible calls."""

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ProviderName = Literal["tongji", "deepseek"]
DisclosureName = Literal["tongji", "deepseek", "none"]

TONGJI_BASE = "https://agi.tongji.edu.cn/v1"
TONGJI_MODEL = "DeepSeek-V4.1-Flash"
DEEPSEEK_BASE = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-flash"
DEEPSEEK_BASES = frozenset({DEEPSEEK_BASE, DEEPSEEK_BASE + "/v1"})
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")

CONFIG = Path(__file__).resolve().parents[1] / ".env"
KEYS = ("LG_PROVIDER", "LG_BASE_URL", "LG_MODEL", "LG_API_KEY")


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
class Profile:
    name: ProviderName
    label: str
    base: str
    model: str
    small_timeout: int
    large_timeout: int


PROFILES: dict[ProviderName, Profile] = {
    "tongji": Profile(
        name="tongji",
        label="同济大学模型服务",
        base=TONGJI_BASE,
        model=TONGJI_MODEL,
        small_timeout=12,
        large_timeout=45,
    ),
    "deepseek": Profile(
        name="deepseek",
        label="DeepSeek 开放平台",
        base=DEEPSEEK_BASE,
        model=DEEPSEEK_MODEL,
        small_timeout=30,
        large_timeout=90,
    ),
}


@dataclass(frozen=True)
class Target:
    """Public recipient disclosure; never contains the credential."""

    name: DisclosureName
    label: str
    base: str
    model: str


@dataclass(frozen=True)
class Settings:
    name: ProviderName
    base: str
    model: str
    key: str = field(repr=False)

    @property
    def timeout(self) -> tuple[int, int]:
        profile = PROFILES[self.name]
        return profile.small_timeout, profile.large_timeout


def _values() -> dict[str, str]:
    values = {key: os.getenv(key, "").strip() for key in KEYS}
    if CONFIG.is_file():
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            name = name.strip()
            if name in values and not values[name]:
                values[name] = value.strip().strip("\"'")
    return values


def _resolve(values: dict[str, str]) -> tuple[ProviderName, str, str]:
    requested = values["LG_PROVIDER"].strip().lower()
    raw_base = values["LG_BASE_URL"].strip().rstrip("/")
    raw_model = values["LG_MODEL"].strip()

    if requested:
        if requested not in PROFILES:
            raise MissingConfiguration("invalid provider")
        name = cast(ProviderName, requested)
    elif raw_base == TONGJI_BASE:
        # Preserve existing deployments that predate LG_PROVIDER.
        name = "tongji"
    elif raw_base in DEEPSEEK_BASES or not raw_base:
        name = "deepseek"
    else:
        raise MissingConfiguration("invalid provider endpoint")

    profile = PROFILES[name]
    base = (raw_base or profile.base).rstrip("/")
    model = raw_model or profile.model
    if name == "tongji":
        valid = base == TONGJI_BASE and model == TONGJI_MODEL
    else:
        valid = base in DEEPSEEK_BASES and MODEL_RE.fullmatch(model) is not None
    if not valid:
        raise MissingConfiguration("invalid provider settings")
    return name, base, model


def target() -> Target:
    """Return the configured public recipient without requiring a credential."""
    try:
        name, base, model = _resolve(_values())
    except MissingConfiguration:
        return Target(name="none", label="模型服务", base="", model="")
    return Target(name=name, label=PROFILES[name].label, base=base, model=model)


def settings() -> Settings:
    values = _values()
    key = values["LG_API_KEY"]
    if not key:
        raise MissingConfiguration("缺少服务配置")
    name, base, model = _resolve(values)
    if not key.isascii() or not key.isprintable() or any(ch.isspace() for ch in key):
        raise MissingConfiguration("无效的服务配置")
    return Settings(name=name, base=base, model=model, key=key)


def complete(prompt: str, goal: str, *, max_tokens: int = 8) -> bytes:
    if not 1 <= max_tokens <= 128 and max_tokens not in (1024, 3072):
        raise ValueError("invalid output limit")
    config = settings()
    payload = {
        "model": config.model,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": goal}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "stream": False,
        # DeepSeek defaults Flash to thinking mode. The bounded JSON protocol
        # needs final content within the small output budget, so disable it.
        "reasoning_effort": "none",
    }
    body = json.dumps(payload, ensure_ascii=False).encode()
    request = Request(
        config.base + "/chat/completions",
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": "Bearer " + config.key,
        },
    )
    small_timeout, large_timeout = config.timeout
    timeout = large_timeout if max_tokens > 128 else small_timeout
    try:
        # Only allowlisted official endpoints go direct. Leave process proxy settings intact.
        opener = build_opener(ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200:
                raise ConnectionError("provider request failed")
            return response.read(32769 if max_tokens > 128 else 16385)
    except HTTPError as error:
        error.close()
        raise RequestFailed(error.code) from None
