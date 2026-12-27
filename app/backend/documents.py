from __future__ import annotations

import io
import re
from typing import Any
from xml.sax.saxutils import escape

from agent.tools import AMOUNT, MONTHLY, decimal_amount
from .config import settings

ARTICLE_RE = re.compile(r"第[一二三四五六七八九十百零〇0-9]+条[^\n]{0,60}")
# PostgreSQL text/JSONB cannot store NUL. Broken PDF text layers also leak other
# control characters, which make JSONB writes fail and corrupt the preview.
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(text: str) -> str:
    """Normalize line endings and strip characters the database cannot store."""
    cleaned = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    cleaned = cleaned.replace("\ufeff", "").replace("\ufffd", "")
    return _CONTROL_RE.sub("", cleaned)


def _text_is_usable(text: str) -> bool:
    """Reject empty or obviously garbled text layers so OCR can take over."""
    stripped = text.strip()
    if len(stripped) < 20:
        return False
    bad = sum(1 for ch in stripped if 0xE000 <= ord(ch) <= 0xF8FF)
    if bad / len(stripped) > 0.02:
        return False
    return True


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
        import cv2
        from rapidocr_onnxruntime import RapidOCR

        cv2.setNumThreads(settings.ocr_threads)
        # Keep OCR within the worker's memory budget. RapidOCR's defaults run
        # detection at the full input resolution unless the detector is set to
        # cap the long edge; a 2 MP scan could otherwise exhaust a small host.
        _OCR = RapidOCR(
            max_side_len=settings.ocr_max_side_len,
            det_limit_type="max",
            det_limit_side_len=settings.ocr_det_limit_side_len,
            intra_op_num_threads=settings.ocr_threads,
            inter_op_num_threads=1,
            cls_batch_num=1,
            rec_batch_num=1,
        )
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


def _extract_pdf_pages(data: bytes) -> list[str]:
    """Read a PDF text layer, preferring PyMuPDF which handles built-in CJK fonts.

    pypdf can emit mojibake plus NUL characters for embedded Chinese fonts.  If
    PyMuPDF is unavailable we still fall back to pypdf, but every result is
    sanitized before it can reach JSONB.
    """
    try:
        import fitz

        with fitz.open(stream=data, filetype="pdf") as document:
            if document.page_count > 20:
                raise ValueError("合同超过 20 页，请拆分后重新上传")
            return [sanitize_text(page.get_text("text") or "").strip() for page in document]
    except ValueError:
        raise
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > 20:
            raise ValueError("合同超过 20 页，请拆分后重新上传")
        return [sanitize_text(page.extract_text() or "").strip() for page in reader.pages]


def extract_pages(data: bytes, media_type: str, filename: str) -> list[dict[str, Any]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if media_type == "application/pdf" or suffix == "pdf":
        texts = _extract_pdf_pages(data)
        pages: list[dict[str, Any]] = []
        for index, raw_text in enumerate(texts, start=1):
            text = sanitize_text(raw_text).strip()
            if not _text_is_usable(text):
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
                    "confidence": 0.99 if _text_is_usable(text) else 0.0,
                    "needs_review": not _text_is_usable(text),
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
        text = sanitize_text(data.decode("utf-8", errors="replace"))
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
    # PDF text layers often break a clause across lines ("7\n个工作日").  Match on
    # a flattened copy so amounts and return deadlines are not missed.
    flat = re.sub(r"[ \t]*\n[ \t]*", "", text)
    fields: dict[str, Any] = {}

    for key, pattern in (("monthly_rent", MONTHLY), ("deposit", AMOUNT)):
        matches = [m for m in pattern.finditer(flat) if len(m[1]) < 20]
        values = {decimal_amount(m[1]) for m in matches}
        if len(values) == 1 and 0 < (value := values.pop()) < 10_000_000_000:
            fields[key] = {"value": float(value), "raw": matches[0].group(0)}

    term = re.search(
        r"(?:租期|租赁期限)[^。\n]{0,20}?([0-9一二三四五六七八九十]+)\s*(个月|年)", flat
    )
    if term:
        fields["lease_term"] = {"value": term.group(0), "raw": term.group(0)}
    # Text layers can keep spaces around the unit ("7 个工作日内", "七 个工作日 内").
    return_at = re.search(
        r"(?:[0-9一二三四五六七八九十]+\s*(?:个\s*工作日|日|天)\s*内)"
        r"[^。\n]{0,30}?返还[^。\n]{0,20}",
        flat,
    )
    if return_at:
        fields["deposit_return_time"] = {"value": return_at.group(0), "raw": return_at.group(0)}
    if re.search(r"维修|修缮|修复", flat):
        fields["repair"] = {"value": True, "raw": "发现维修条款"}
    if re.search(r"违约金|赔偿", flat):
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


def _wrap_cjk(text: str, font: str, size: float, max_width: float) -> list[str]:
    from reportlab.pdfbase.pdfmetrics import stringWidth

    lines: list[str] = []
    current = ""
    for char in text:
        if char == "\n":
            lines.append(current)
            current = ""
            continue
        if current and stringWidth(current + char, font, size) > max_width:
            lines.append(current)
            current = char
        else:
            current += char
    if current:
        lines.append(current)
    return lines


def _draw_logo(canvas, x: float, y: float, size: float) -> None:
    """Draw the selected "安印" seal logo on PDF covers (128-unit artwork)."""
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase.pdfmetrics import stringWidth

    scale = size / 128.0
    cx = x + 64 * scale
    cy = y + 64 * scale
    canvas.saveState()
    canvas.setFillColor(HexColor("#f7eedc"))
    canvas.roundRect(x, y, size, size, 30 * scale, fill=1, stroke=0)
    canvas.setStrokeColor(HexColor("#b5382e"))
    canvas.setStrokeAlpha(0.14)
    canvas.setLineWidth(2 * scale)
    canvas.roundRect(x + 1.5 * scale, y + 1.5 * scale, 125 * scale, 125 * scale, 28.5 * scale, fill=0, stroke=1)
    canvas.setStrokeAlpha(1)
    canvas.setLineWidth(4.6 * scale)
    canvas.circle(cx, cy, 43 * scale, fill=0, stroke=1)
    canvas.setLineWidth(1.5 * scale)
    canvas.setStrokeAlpha(0.6)
    canvas.circle(cx, cy, 37 * scale, fill=0, stroke=1)
    canvas.setStrokeAlpha(1)

    font_size = size * 0.5
    text = canvas.beginText()
    text.setFont("STSong-Light", font_size)
    text.setFillColor(HexColor("#b5382e"))
    text.setStrokeColor(HexColor("#b5382e"))
    text.setTextRenderMode(2)
    canvas.setLineWidth(size * 0.012)
    width = stringWidth("安", "STSong-Light", font_size)
    text.setTextOrigin(cx - width / 2, cy - font_size * 0.38)
    text.textOut("安")
    canvas.drawText(text)

    canvas.setFillColor(HexColor("#d9a441"))
    canvas.circle(cx, y + 23 * scale, 2.1 * scale, fill=1, stroke=0)
    canvas.restoreState()


def render_pdf(
    title: str,
    sections: list[tuple[str, str]],
    footer: str,
    cover: dict[str, str] | None = None,
) -> bytes:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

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
        canvas.setFillColor(HexColor("#6b6b66"))
        canvas.drawString(18 * mm, 12 * mm, footer[:100])
        if cover is not None:
            canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, f"第 {canvas.getPageNumber() - 1} 页")
        canvas.restoreState()

    def draw_cover(canvas, document):
        width, height = A4
        canvas.saveState()
        canvas.setFillColor(HexColor("#0f1b33"))
        canvas.rect(0, 0, width, height, fill=1, stroke=0)
        # Restrained architectural circles on the right, echoing the app cover.
        canvas.setStrokeColor(HexColor("#233b66"))
        canvas.setLineWidth(1)
        canvas.circle(width * 0.88, height * 0.87, 95 * mm, stroke=1, fill=0)
        canvas.circle(width * 0.88, height * 0.87, 68 * mm, stroke=1, fill=0)
        canvas.circle(width * 0.88, height * 0.87, 42 * mm, stroke=1, fill=0)
        left = 20 * mm
        top = height - 30 * mm
        _draw_logo(canvas, left, top - 4 * mm, 17 * mm)
        canvas.setFillColor(HexColor("#f8f2e6"))
        canvas.setFont("STSong-Light", 18)
        canvas.drawString(left + 22 * mm, top, "租安  LeaseGuard")
        canvas.setStrokeColor(HexColor("#d59616"))
        canvas.setLineWidth(2)
        canvas.line(left + 22 * mm, top - 7 * mm, left + 56 * mm, top - 7 * mm)

        canvas.setFillColor(HexColor("#9db2dc"))
        canvas.setFont("STSong-Light", 12)
        canvas.drawString(left, height * 0.63, cover.get("eyebrow", ""))

        title_lines = _wrap_cjk(cover.get("title") or title, "STSong-Light", 27, width - 40 * mm)
        canvas.setFillColor(HexColor("#ffffff"))
        canvas.setFont("STSong-Light", 27)
        y = height * 0.58
        for line in title_lines[:4]:
            canvas.drawString(left, y, line)
            y -= 15 * mm

        canvas.setStrokeColor(HexColor("#d59616"))
        canvas.setLineWidth(1.5)
        canvas.line(left, y - 1 * mm, left + 28 * mm, y - 1 * mm)
        y -= 14 * mm
        canvas.setFillColor(HexColor("#c7d4ec"))
        canvas.setFont("STSong-Light", 13)
        for key in ("case", "date", "meta"):
            value = cover.get(key)
            if value:
                canvas.drawString(left, y, value)
                y -= 8 * mm

        canvas.setFillColor(HexColor("#7f93b8"))
        canvas.setFont("STSong-Light", 10)
        note = cover.get("note") or "本文件由租安 LeaseGuard 生成。"
        for line in _wrap_cjk(note, "STSong-Light", 10, width - 40 * mm)[:3]:
            canvas.drawString(left, 24 * mm, line)
            break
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
    if cover is not None:
        story.insert(0, PageBreak())
    for section_title, content in sections:
        if section_title:
            story.append(Paragraph(escape(section_title), subheading))
        paragraphs = content.splitlines() or [""]
        for paragraph in paragraphs:
            story.append(Paragraph(escape(paragraph).replace(" ", "&nbsp;"), body))
            story.append(Spacer(1, 1.5 * mm))
    if cover is not None:
        document.build(story, onFirstPage=draw_cover, onLaterPages=add_footer)
    else:
        document.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    return target.getvalue()
