"""Only rank allowed, read-only next steps. No model-supplied tool arguments."""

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
