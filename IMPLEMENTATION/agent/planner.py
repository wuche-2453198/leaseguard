"""Only rank allowed, read-only next steps. No model-supplied tool arguments."""

from collections.abc import Callable
from typing import Literal, Protocol

from pydantic import ValidationError

from contracts.review import Model


class Choice(Model):
    choiceId: Literal["ask_deposit", "explain_clause"]
    reasonCode: Literal["blocks_calculation", "unclear_clause"]
    refIds: list[str]


class Planner(Protocol):
    def choose(self, choices: tuple[Choice, ...]) -> Choice: ...


class RulePlanner:
    def choose(self, choices):
        return next((c for c in choices if c.choiceId == "ask_deposit"), choices[0])


class ModelPlanner:
    """Gateway adapter. The caller injects a bounded completion or recorded JSON."""

    def __init__(self, complete: Callable[[list[dict]], str]):
        self.complete = complete

    def choose(self, choices):
        raw = self.complete([c.model_dump() for c in choices])
        if not isinstance(raw, str) or len(raw) > 4096:
            raise ValueError("invalid response")
        return Choice.model_validate_json(raw)


def select(choices: tuple[Choice, ...], planner: Planner, steps: list[str]) -> Choice:
    if len(choices) == 1:
        return choices[0]
    try:
        proposal = planner.choose(tuple(c.model_copy(deep=True) for c in choices))
        if isinstance(proposal, Choice) and proposal in choices:
            return proposal
    except (TimeoutError, ValidationError, ValueError, TypeError, ConnectionError):
        pass
    steps.append("planner_fallback")
    return RulePlanner().choose(choices)
