"""The backend can exercise its entire HTTP surface with a known synthetic review."""

from contracts.review import Review

from ..errors import DomainError
from ..samples import fixture


def fixture_review(text: str, case_id: str) -> Review:
    for sample in fixture("review.json").values():
        if text.strip() == sample["text"].strip():
            return Review.model_validate({**sample["expected"], "caseId": case_id})
    for sample in fixture("item-samples.json").values():
        if text == sample["text"]:
            from re import search

            source = text.split("。")[0] + "。"
            return Review(
                caseId=case_id,
                contractVersion=1,
                depositRef=source,
                depositFen=int(search(r"押金为(\d+)元", source)[1]) * 100,
                clauseRef=text.split("。")[-2] + "。",
                risk="clear",
                coverage="complete",
                ruleVersion="fixture",
            )
    raise DomainError("unknown_text", "后端独立模式只接受 /api/v1/info 返回的合成文本。", 422)


def review_text(text: str, case_id: str) -> Review:
    # Deferred so backend-only work never imports the Agent package.
    from agent.workflow import review_text as run_review

    return run_review(text, case_id)
