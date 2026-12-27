"""Bounded inference and response validation for authorized model requests."""

from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from time import perf_counter
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import provider


class Message(BaseModel):
    model_config = ConfigDict(strict=True)
    content: str = Field(max_length=1024)
    tool_calls: None = None
    function_call: None = None


class Completion(BaseModel):
    message: Message
    finish_reason: Literal["stop"]


class Usage(BaseModel):
    model_config = ConfigDict(strict=True)
    prompt_tokens: int = Field(ge=1, le=1024)
    completion_tokens: int = Field(ge=1, le=128)


class Response(BaseModel):
    choices: list[Completion] = Field(min_length=1, max_length=1)
    usage: Usage


@dataclass
class Metrics:
    outcome: str = "skipped"
    httpStatus: int | None = None
    elapsedMs: float = 0
    inputTokens: int | None = None
    outputTokens: int | None = None


class RiskMessage(Message):
    content: str = Field(max_length=12000)


class RiskCompletion(Completion):
    message: RiskMessage


class RiskUsage(Usage):
    prompt_tokens: int = Field(ge=1, le=24000)
    completion_tokens: int = Field(ge=1, le=3072)


class RiskResponse(Response):
    choices: list[RiskCompletion] = Field(min_length=1, max_length=1)
    usage: RiskUsage


T = TypeVar("T")


def infer(prompt: str, goal: str, limit: int, m: Metrics, decode: Callable[[str], T]) -> T:
    """One request, bounded output and sanitized telemetry for each call."""
    started = perf_counter()
    m.outcome = "invalid"
    try:
        raw = provider.complete(prompt, goal, max_tokens=limit)
        m.httpStatus = 200
        if len(raw) > (32768 if limit > 128 else 16384):
            raise ValueError("oversize")
        response = (RiskResponse if limit > 128 else Response).model_validate_json(raw)
        if response.usage.completion_tokens > limit:
            raise ValueError("output budget")
        m.inputTokens = response.usage.prompt_tokens
        m.outputTokens = response.usage.completion_tokens
        result = decode(response.choices[0].message.content.strip())
        m.outcome = "accepted"
        return result
    except provider.MissingConfiguration:
        m.outcome = "unconfigured"
    except provider.RequestFailed as exc:
        m.outcome = "unavailable"
        m.httpStatus = exc.status
    except TimeoutError:
        m.outcome = "timeout"
    except (OSError, HTTPException):
        m.outcome = "unavailable"
    except (ValidationError, ValueError):
        m.outcome = "invalid"
    finally:
        m.elapsedMs = round((perf_counter() - started) * 1000, 2)
    raise ValueError(m.outcome)
