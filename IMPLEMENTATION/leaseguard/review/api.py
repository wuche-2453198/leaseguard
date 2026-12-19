from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import Field

from ..errors import DomainError
from ..samples import new_case
from ..schema import Case, Model
from .service import review_text

router = APIRouter(tags=["A · 合同审查"])


class ReviewInput(Model):
    text: str = Field(min_length=1, max_length=12000)


@router.post("/reviews", status_code=201)
def review(payload: ReviewInput, request: Request) -> Case:
    """解析一份合成文本并创建独立案件。"""
    if not payload.text.strip():
        raise DomainError("invalid_text", "请输入合成条款。", 422)
    return request.app.state.store.add(new_case(review_text(payload.text, uuid4().hex)))
