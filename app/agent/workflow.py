"""Deterministic local orchestration. Tools receive no storage or network capabilities."""

from collections.abc import Callable
from dataclasses import dataclass

from contracts.review import Risk

from .engine import advance
from .tools import classify, extract

__all__ = ["Tools", "advance", "start"]


@dataclass(frozen=True)
class Tools:
    extract: Callable[[str], tuple[int | None, str | None, str | None]] = extract
    classify: Callable[[str | None], Risk] = classify


def start(text, case_id, run_id, event, *, tools=Tools(), **kwargs):
    """Start a review with the local extraction and classification tools."""
    from .engine import start as begin

    return begin(text, case_id, run_id, event, tools, **kwargs)
