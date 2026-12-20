from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import Field

from contracts.items import InventoryName
from contracts.orchestration import Facts

from ..errors import DomainError
from ..samples import new_case
from ..schema import Case, Model
from .bridge import create

router = APIRouter(tags=["A · 合同审查"])


class ReviewInput(Model):
    inventory: InventoryName | None = None
    goal: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
        pattern=r"\S",
        description="可选合成诉求，用于识别材料缺口和安排追问。启用外部模型时会发送此字段。",
    )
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
        return state.store.add(
            create(
                payload.text,
                case_id,
                payload.facts,
                state.stub_review,
                goal=payload.goal,
                inventory=payload.inventory,
            )
        )
    if payload.inventory is not None:
        raise DomainError("invalid_mode", "物件清单仅用于全流程模式。", 422)
    result = state.reviewer(payload.text, case_id)
    if result.caseId != case_id:
        raise DomainError("invalid_case", "审查结果与当前案件不匹配。")
    return state.store.add(new_case(result, sample=state.stub_review))
