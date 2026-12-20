from __future__ import annotations

import io
import re
from typing import Any
from xml.sax.saxutils import escape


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
    if re.search(r"押金|保证金", text) and "deposit" not in extract_fields([{"text": text}]):
        return True
    amounts = re.findall(
        r"(?:人民币|[¥￥]|月租金|租金|押金|保证金)[ \t:：为￥¥]*([^。\n元]{1,18})元", text
    )
    return any(not re.fullmatch(r"\d+(?:,\d{3})*(?:\.\d{1,2})?", value.strip()) for value in amounts)


def extract_pages(data: bytes, media_type: str, filename: str) -> list[dict[str, Any]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if media_type == "application/pdf" or suffix == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages: list[dict[str, Any]] = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            confidence = 0.99 if text else 0.0
            used_ocr = False
            if len(text) < 20:
                try:
                    import fitz

                    document = fitz.open(stream=data, filetype="pdf")
                    pixmap = document.load_page(index - 1).get_pixmap(matrix=fitz.Matrix(1.7, 1.7))
                    ocr_text, confidence = _ocr_bytes(pixmap.tobytes("png"))
                    document.close()
                    if ocr_text:
                        used_ocr = True
                        text = ocr_text
                except Exception:
                    pass
            pages.append(
                {
                    "page": index,
                    "text": text,
                    "confidence": round(confidence, 4),
                    "needs_review": ocr_needs_review(text, confidence) if used_ocr else confidence < 0.75,
                }
            )
        return pages
    if media_type.startswith("image/") or suffix in {"png", "jpg", "jpeg", "webp", "bmp"}:
        text, confidence = _ocr_bytes(data)
        return [
            {
                "page": 1,
                "text": text,
                "confidence": round(confidence, 4),
                "needs_review": ocr_needs_review(text, confidence),
            }
        ]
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

    def money(pattern: str, key: str) -> None:
        match = re.search(pattern, text)
        if match:
            fields[key] = {"value": float(match.group(1).replace(",", "")), "raw": match.group(0)}

    money(r"(?:月租金|租金(?:为|是)?)\s*[:：]?\s*(?:人民币|¥|￥)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", "monthly_rent")
    money(r"(?:押金|保证金)(?:为|是|共计)?\s*[:：]?\s*(?:人民币|¥|￥)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", "deposit")
    term = re.search(r"(?:租期|租赁期限)[^。\n]{0,20}?([0-9一二三四五六七八九十]+)\s*(个月|年)", text)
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
