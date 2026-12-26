from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import Field

from contracts.orchestration import Facts

from ..errors import DomainError
from ..samples import new_case
from ..schema import Case, Model
from .bridge import create

router = APIRouter(tags=["A · 合同审查"])


class ReviewInput(Model):
    facts: Facts | None = None
    text: str = Field(min_length=1, max_length=12000)


@router.post("/reviews", status_code=201)
def review(payload: ReviewInput, request: Request) -> Case:
    """解析一份合成文本并创建独立案件。"""
    if not payload.text.strip():
        raise DomainError("invalid_text", "请输入合成条款。", 422)
    state = request.app.state
    case_id = uuid4().hex
    if state.with_agent:
        return state.store.add(create(payload.text, case_id, payload.facts, state.stub_review))
    result = state.reviewer(payload.text, case_id)
    if result.caseId != case_id:
        raise DomainError("invalid_case", "审查结果与当前案件不匹配。")
    return state.store.add(new_case(result, sample=state.stub_review))
