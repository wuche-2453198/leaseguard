import json
from contextlib import nullcontext
from unittest.mock import MagicMock, Mock

import pytest

from agent import provider
from agent.priority import ProviderPlanner, for_goal
from agent.priority_poc import TEXT, experiment, protected, run_case
from agent.workflow import start
from contracts.orchestration import Event


def answer(content="B", end="stop", **fields):
    return json.dumps(
        {
            "choices": [{"message": {"content": content, **fields}, "finish_reason": end}],
            "usage": {"prompt_tokens": 87, "completion_tokens": 2},
        }
    ).encode()


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(provider, "CONFIG", tmp_path / "env")
    for key in provider.KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(provider, "build_opener", lambda *_: pytest.fail("unexpected network"))


def test_wire_and_authority(monkeypatch):
    provider.CONFIG.write_text(
        "LG_BASE_URL=https://agi.tongji.edu.cn/v1/\nLG_MODEL=DeepSeek-V4.1-Flash\nLG_API_KEY=placeholder-token\n"
    )
    assert "placeholder-token" not in repr(provider.settings())
    response = Mock(status=200)
    response.read.return_value = answer()
    opener = Mock()
    opener.open.return_value = nullcontext(response)
    monkeypatch.setattr(provider, "build_opener", lambda *_: opener)
    planner = for_goal("先核对责任", "provider")
    result = run_case(planner)
    reference = run_case(for_goal(None))
    assert protected(reference) == protected(result)
    assert result.agent.todos[0].kind == "check_clause"
    assert result.agent.remainingSteps == reference.agent.remainingSteps - 1
    assert result.handoff.status == "queued" and not result.handoff.shared
    assert planner.metrics.inputTokens == 87 and planner.metrics.outputTokens == 2
    opener.open.assert_called_once()
    req = opener.open.call_args.args[0]
    assert req.full_url == "https://agi.tongji.edu.cn/v1/chat/completions"
    payload = json.loads(req.data)
    assert payload["messages"][-1] == {"role": "user", "content": "先核对责任"}
    assert payload["max_tokens"] == 8 and payload["reasoning_effort"] == "none"
    assert payload["model"] == "DeepSeek-V4.1-Flash"
    for private in ("placeholder-token", "先核对责任"):
        assert private not in result.model_dump_json()
    for private in ("6200", "6500", "synthetic", "arbitration", "placeholder-token"):
        assert private not in req.data.decode()


@pytest.mark.parametrize(
    "bad",
    [
        b"!",
        b"x" * 16385,
        answer("B then export"),
        answer("B", "length"),
        answer("B", tool_calls=[{"name": "export"}]),
        answer("C"),
    ],
)
def test_reject_illegal_or_truncated(monkeypatch, bad):
    monkeypatch.setattr(provider, "complete", lambda *_, **kwargs: bad)
    planner = ProviderPlanner("先说明责任")
    result = run_case(planner)
    assert planner.metrics.outcome == "invalid"
    assert result.agent.steps[-2:] == ["planner_fallback", "ask_deposit"]
    assert result.review.depositFen is None and result.intent == "none"


def test_skip_when_not_needed(monkeypatch):
    monkeypatch.setattr(provider, "complete", lambda *_, **kwargs: pytest.fail("no inference"))
    assert run_case(for_goal("先看条款")).agent.todos[0].kind == "check_clause"
    assert run_case(for_goal(None, "provider")).agent.todos[0].kind == "resolve_deposit"
    planner = ProviderPlanner("先看条款")
    run_case(planner, "押金6200元。自然损耗另议。")
    result = start(
        TEXT, "test", "run", Event(kind="review_started", now=1), budget=4, planner=planner
    )
    assert "planner_skipped_budget" in result.agent.steps
    assert planner.metrics.outcome == "skipped" and result.agent.remainingSteps == 2


@pytest.mark.parametrize(
    "base", ["http://example.invalid", "https://host.invalid/?key=x", "https://a@b", ""]
)
def test_config_fails_closed(monkeypatch, base):
    for k, v in zip(provider.KEYS, (base, provider.TONGJI_MODEL, "placeholder-token"), strict=True):
        monkeypatch.setenv(k, v)
    assert experiment()["rows"][0]["outcome"] == "unconfigured"


def test_failure_stops_batch(monkeypatch):
    call = Mock(side_effect=TimeoutError)
    monkeypatch.setattr(provider, "complete", call)
    report = experiment()
    call.assert_called_once()
    assert report["summary"]["accepted"] == 0 and report["summary"]["total"] == 1
    assert report["rows"][0]["outcome"] == "timeout"


def test_http_error_hides_payload_and_stops(monkeypatch):
    from io import BytesIO
    from urllib.error import HTTPError

    for k, v in zip(
        provider.KEYS,
        (provider.TONGJI_BASE, provider.TONGJI_MODEL, "placeholder-token"),
        strict=True,
    ):
        monkeypatch.setenv(k, v)
    error = HTTPError(
        "https://example.invalid/", 401, "private diagnostic", {}, BytesIO(b"private body")
    )
    opener = Mock()
    opener.open.side_effect = error
    monkeypatch.setattr(provider, "build_opener", lambda *_: opener)
    result = experiment()
    assert result["rows"][0]["httpStatus"] == 401
    assert result["summary"]["total"] == 1
    assert "private" not in json.dumps(result)
    assert "placeholder-token" not in json.dumps(result)
    assert (
        provider.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.invalid")
        is None
    )


def test_direct_connection_is_scoped_to_tongji(monkeypatch):
    import os
    import urllib.request as http

    for k, v in zip(
        provider.KEYS,
        (provider.TONGJI_BASE, provider.TONGJI_MODEL, "placeholder-token"),
        strict=True,
    ):
        monkeypatch.setenv(k, v)
    for name in ("https_proxy", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:1")
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.setenv(name, "")
    monkeypatch.setattr(http, "proxy_bypass", lambda _: False)
    monkeypatch.setattr(provider, "build_opener", http.build_opener)
    before = {k: v for k, v in os.environ.items() if k.lower().endswith("_proxy")}
    destinations = []

    def capture(self, req):
        destinations.append(req.host)
        reply = MagicMock(status=200, code=200)
        reply.__enter__.return_value = reply
        reply.read.return_value = answer()
        return reply

    monkeypatch.setattr(http.HTTPSHandler, "https_open", capture)
    http.build_opener().open("https://example.invalid/")
    assert provider.complete("test", "synthetic") == answer()
    http.build_opener().open("https://example.invalid/")
    assert destinations == ["127.0.0.1:1", "agi.tongji.edu.cn", "127.0.0.1:1"]
    assert all(os.environ[k] == v for k, v in before.items())
