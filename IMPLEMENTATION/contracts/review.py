"""Boundary shared by the orchestrator and API. No HTTP or storage dependencies."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

Risk = Literal["hit", "clear", "review"]
Fen = Annotated[int, Field(ge=0, le=999_999_999_999)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Review(Model):
    caseId: str
    contractVersion: PositiveInt
    depositFen: Fen | None
    depositRef: str | None
    clauseRef: str | None
    ruleVersion: str
    risk: Risk
    coverage: Literal["complete", "partial"]
