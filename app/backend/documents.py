from __future__ import annotations

import io
import re
from typing import Any
from xml.sax.saxutils import escape

from agent.tools import AMOUNT, MONTHLY, decimal_amount

ARTICLE_RE = re.compile(r"第[一二三四五六七八九十百零〇0-9]+条[^\n]{0,60}")


def _ocr_bytes(image_bytes: bytes) -> tuple[str, float]:
    try:
        engine = _ocr_engine()
        result, _ = engine(image_bytes)
        if not result:
            return "", 0.0
        texts = [str(item[1]) for item in result if len(item) >= 3]
        scores = [float(item[2]) for item in result if len(item) >= 3]
        return "\n".join(texts), sum(scores) / len(scores) if scores else 0.0
    except Exception:
        return "", 0.0


_OCR = None


def _ocr_engine():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR = RapidOCR()
    return _OCR


def ocr_needs_review(text: str, confidence: float) -> bool:
    """A high page mean cannot clear a missing deposit or a damaged currency span."""
    if confidence < 0.75:
        return True
    fields = extract_fields([{"text": text}])
    if re.search(r"押金|保证金", text) and "deposit" not in fields:
        return True
    if re.search(r"每月租金|租金每月|月租", text) and "monthly_rent" not in fields:
        return True
    rest = AMOUNT.sub("", MONTHLY.sub("", text))
    return bool(re.search(r"(?:人民币|[¥￥]|押金为)[^。\n元]{1,18}元", rest))


def _image_page(data, number, *, retry=True):
    text, confidence = _ocr_bytes(data)
    page = {
        "page": number,
        "text": text,
        "confidence": round(confidence, 4),
        "needs_review": ocr_needs_review(text, confidence),
    }
    if retry and page["needs_review"]:
        try:
            from .amount_ocr import proposals

            page["amount_hints"] = proposals(data, _ocr_engine())
        except Exception:
            # Missing OCR support must never clear a warning or lose first-pass text.
            page["amount_hints"] = []
            page["amount_retry_failed"] = True
    return page


def render_page(data: bytes, index: int) -> bytes:
    import fitz

    with fitz.open(stream=data, filetype="pdf") as document:
        page = document.load_page(index)
        if page.rect.width * page.rect.height * 1.7**2 > 24_000_000:
            raise ValueError("页面过大，请拆分后上传")
        return page.get_pixmap(matrix=fitz.Matrix(1.7, 1.7)).tobytes("png")


def extract_pages(data: bytes, media_type: str, filename: str) -> list[dict[str, Any]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if media_type == "application/pdf" or suffix == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages: list[dict[str, Any]] = []
        if len(reader.pages) > 20:
            raise ValueError("合同超过 20 页，请拆分后重新上传")
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if len(text) < 20:
                try:
                    scanned = _image_page(
                        render_page(data, index - 1), index, retry=index <= 5
                    )
                    if scanned["text"] or scanned.get("amount_hints"):
                        pages.append(scanned)
                        continue
                except Exception:
                    pass
            pages.append(
                {
                    "page": index,
                    "text": text,
                    "confidence": 0.99 if text else 0.0,
                    "needs_review": len(text) < 20,
                }
            )
        return pages
    if media_type.startswith("image/") or suffix in {
        "png",
        "jpg",
        "jpeg",
        "webp",
        "bmp",
    }:
        return [_image_page(data, 1)]
    if media_type.startswith("text/") or suffix in {"txt", "md"}:
        text = data.decode("utf-8", errors="replace")
        return [
            {
                "page": 1,
                "text": text,
                "confidence": 1.0,
                "needs_review": False,
            }
        ]
    raise ValueError("仅支持 PDF、文本和常见图片格式")


def extract_fields(pages: list[dict[str, Any]]) -> dict[str, Any]:
    text = "\n".join(page.get("text", "") for page in pages)
    fields: dict[str, Any] = {}

    for key, pattern in (("monthly_rent", MONTHLY), ("deposit", AMOUNT)):
        matches = [m for m in pattern.finditer(text) if len(m[1]) < 20]
        values = {decimal_amount(m[1]) for m in matches}
        if len(values) == 1 and 0 < (value := values.pop()) < 10_000_000_000:
            fields[key] = {"value": float(value), "raw": matches[0].group(0)}

    term = re.search(
        r"(?:租期|租赁期限)[^。\n]{0,20}?([0-9一二三四五六七八九十]+)\s*(个月|年)", text
    )
    if term:
        fields["lease_term"] = {"value": term.group(0), "raw": term.group(0)}
    return_at = re.search(r"(?:[0-9一二三四五六七八九十]+(?:个工作日|日|天)内)[^。\n]{0,30}?返还[^。\n]{0,20}", text)
    if return_at:
        fields["deposit_return_time"] = {"value": return_at.group(0), "raw": return_at.group(0)}
    if re.search(r"维修|修缮|修复", text):
        fields["repair"] = {"value": True, "raw": "发现维修条款"}
    if re.search(r"违约金|赔偿", text):
        fields["penalty"] = {"value": True, "raw": "发现违约金或赔偿条款"}
    return fields


def split_clauses(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    clauses: list[dict[str, Any]] = []
    for page in pages:
        current_title = ""
        current_lines: list[str] = []
        # Some PDF text layers place consecutive numbered clauses on one line.
        lines = re.split(r"[\r\n]+|(?<=。)(?=\s*第[一二三四五六七八九十百零〇0-9]+条)", page.get("text", ""))
        for line in lines:
            cleaned = line.strip()
            if not cleaned:
                continue
            if ARTICLE_RE.search(cleaned):
                if current_lines:
                    clauses.append(
                        {
                            "locator": current_title or f"第 {page['page']} 页段落 {len(clauses) + 1}",
                            "page": page["page"],
                            "quote": "\n".join(current_lines),
                            "confidence": page.get("confidence", 0.0),
                        }
                    )
                current_title = ARTICLE_RE.search(cleaned).group(0)
                current_lines = [cleaned]
            else:
                current_lines.append(cleaned)
        if current_lines:
            clauses.append(
                {
                    "locator": current_title or f"第 {page['page']} 页段落 {len(clauses) + 1}",
                    "page": page["page"],
                    "quote": "\n".join(current_lines),
                    "confidence": page.get("confidence", 0.0),
                }
            )
    return clauses


def render_pdf(title: str, sections: list[tuple[str, str]], footer: str) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    try:
        pdfmetrics.getFont("STSong-Light")
    except KeyError:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ChineseBody",
        parent=styles["BodyText"],
        fontName="STSong-Light",
        fontSize=10.5,
        leading=17,
        wordWrap="CJK",
    )
    heading = ParagraphStyle(
        "ChineseHeading",
        parent=body,
        fontSize=16,
        leading=22,
        spaceAfter=12,
    )
    subheading = ParagraphStyle(
        "ChineseSubheading",
        parent=body,
        fontSize=12,
        leading=18,
        spaceBefore=10,
        spaceAfter=5,
    )
    target = io.BytesIO()

    def add_footer(canvas, document):
        canvas.saveState()
        canvas.setFont("STSong-Light", 8)
        canvas.drawString(18 * mm, 12 * mm, footer[:100])
        canvas.restoreState()

    document = SimpleDocTemplate(
        target,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=title,
    )
    story = [Paragraph(escape(title), heading), Spacer(1, 3 * mm)]
    for section_title, content in sections:
        story.append(Paragraph(escape(section_title), subheading))
        paragraphs = content.splitlines() or [""]
        for paragraph in paragraphs:
            story.append(Paragraph(escape(paragraph).replace(" ", "&nbsp;"), body))
            story.append(Spacer(1, 1.5 * mm))
    document.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    return target.getvalue()
