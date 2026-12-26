#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
md2docx.py —— 租安 LeaseGuard SRS 的 Markdown → Word(.docx) 构建器

设计目标（对应 SRS/_shared/brief.md §5「Markdown 构建约定」）：
  * A4，正文宋体 10.5pt / Latin Times New Roman，1.4 倍行距，首行缩进 2 字符，两端对齐
  * 标题 `#`~`####`：黑体 + Latin Arial，18/14/12/11pt；`#` 级另起一页
  * 无序 / 有序列表（字面量项目符号，跨 Word/WPS/LibreOffice 稳定）
  * 标准 Markdown 管道表：表头底纹 #F3F4F6、浅灰边框、9pt、表头跨页重复
  * 图片 `![图 X-Y 标题](path)`：路径相对 SRS/src 解析；居中、最大宽 16cm、等比缩放；
    alt 文本渲染为居中题注（宋体 9pt 灰）
  * 表格前紧邻、以「表 」开头的独立段落 → 居中题注（9pt 加粗灰）
  * `> ` 引用块 → 浅色底纹提示框（单格表格，左侧蓝色强调边）
  * `<!-- pagebreak -->` 分页；`<!-- coverend -->` 封面结束
  * 目录行（由 build_srs.py 生成）：`<!--TOC:1|标题|页码-->` → 点线 + 右对齐页码
  * 行内 `**粗体**`、`` `等宽` ``、`[文字](url)`、`*斜体*`
  * 页眉（左/右）、页脚「第 X 页 / 共 Y 页」（Word PAGE/NUMPAGES 域）
  * 封面页（`00-cover.md`，位于 `<!-- coverend -->` 之前）使用「不同首页」→ 无页眉页脚
  * 文档核心属性 title / author / subject

PDF 字体说明（macOS 版 LibreOffice 的坑）：
  交付的 .docx 严格使用「宋体 / 黑体」。但 macOS 上的 LibreOffice 没有这两款字体，
  转换 PDF 时会回退到 Arial Unicode MS（全篇无衬线，观感差）。因此本脚本支持
  `--pdf-font-map auto`：另存一份仅供 PDF 转换用的临时 docx，把 eastAsia 字体替换为
  系统实际可用的「思源宋体 / 思源黑体」（或 Noto Serif SC / Hiragino Sans GB）。
  PDF 是从这份临时 docx 转的；交付 docx 的字体声明不变。

用法示例：
  python3 tools/md2docx.py SRS/build/srs.md -o SRS/build/LeaseGuard-SRS-v1.0.docx \
      --src-root SRS/src \
      --pdf-out SRS/build/.pdfsrc.docx --pdf-font-map auto \
      --report-json SRS/build/md2docx-report.json \
      --title "租安 LeaseGuard SRS v2.0" --author "租安 LeaseGuard 团队" \
      --subject "System Analysis and Design · Assignment 1"
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

try:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import (
        WD_ALIGN_PARAGRAPH,
        WD_BREAK,
        WD_TAB_ALIGNMENT,
        WD_TAB_LEADER,
    )
    from docx.image.image import Image as DocxImage
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except Exception as exc:  # pragma: no cover - 依赖缺失时给出可操作提示
    sys.stderr.write(
        "[FATAL] 缺少 python-docx：%s\n"
        "        请运行：python3 -m pip install python-docx\n" % exc
    )
    raise SystemExit(2)


# --------------------------------------------------------------------------- #
# 常量
# --------------------------------------------------------------------------- #

BODY_EA = "宋体"
BODY_LATIN = "Times New Roman"
HEAD_EA = "黑体"
HEAD_LATIN = "Arial"
MONO_LATIN = "Consolas"

BODY_SIZE = 10.5          # 五号
HEAD_SIZES = {1: 18, 2: 14, 3: 12, 4: 11}
TABLE_SIZE = 9
CAPTION_SIZE = 9

TEXT_WIDTH_CM = 16.0          # A4 纵向 21cm - 左右各 2.5cm
LANDSCAPE_WIDTH_CM = 25.3     # A4 横向 29.7cm - 左右各 2.2cm
MAX_IMAGE_W_CM = 16.0
MAX_IMAGE_H_CM = 21.5         # 留出页眉页脚，避免整页图被拆页

GRAY_TEXT = "4B5563"
GRAY_LINE = "D1D5DB"
TABLE_HEAD_FILL = "F3F4F6"
QUOTE_FILL = "F1F5F9"
QUOTE_ACCENT = "2563EB"
CODE_FILL = "EFF1F4"

CJK_CHAR = re.compile(r"[\u2e80-\u9fff\u3000-\u303f\uff00-\uffef]")

# XML 子元素顺序表（OOXML 对 pPr / rPr / tblPr / tcPr 的子元素顺序有要求）
PPR_ORDER = [
    "w:pStyle", "w:keepNext", "w:keepLines", "w:pageBreakBefore", "w:framePr",
    "w:widowControl", "w:numPr", "w:suppressLineNumbers", "w:pBdr", "w:shd",
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
    "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
]
RPR_ORDER = [
    "w:rStyle", "w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:caps",
    "w:smallCaps", "w:strike", "w:dstrike", "w:outline", "w:shadow",
    "w:emboss", "w:imprint", "w:noProof", "w:snapToGrid", "w:vanish",
    "w:webHidden", "w:color", "w:spacing", "w:w", "w:kern", "w:position",
    "w:sz", "w:szCs", "w:highlight", "w:u", "w:effect", "w:bdr", "w:shd",
    "w:fitText", "w:vertAlign", "w:rtl", "w:cs", "w:em", "w:lang",
    "w:eastAsianLayout", "w:specVanish", "w:oMath",
]
TBLPR_ORDER = [
    "w:tblStyle", "w:tblpPr", "w:tblOverlap", "w:bidiVisual",
    "w:tblStyleRowBandSize", "w:tblStyleColBandSize", "w:tblW", "w:jc",
    "w:tblCellSpacing", "w:tblInd", "w:tblBorders", "w:shd", "w:tblLayout",
    "w:tblCellMar", "w:tblLook", "w:tblCaption", "w:tblDescription",
]
TCPR_ORDER = [
    "w:cnfStyle", "w:tcW", "w:gridSpan", "w:hMerge", "w:vMerge",
    "w:tcBorders", "w:shd", "w:noWrap", "w:tcMar", "w:textDirection",
    "w:tcFitText", "w:vAlign", "w:hideMark",
]
TRPR_ORDER = [
    "w:cnfStyle", "w:divId", "w:gridBefore", "w:gridAfter", "w:wBefore",
    "w:wAfter", "w:cantSplit", "w:trHeight", "w:tblHeader",
    "w:tblCellSpacing", "w:jc", "w:hidden",
]


def _q(tag: str) -> str:
    return qn(tag)


def _insert_ordered(parent, element, order):
    """按 OOXML schema 顺序把 element 插入 parent。"""
    try:
        idx = order.index(element.tag)
    except ValueError:
        parent.append(element)
        return element
    for child in list(parent):
        try:
            if order.index(child.tag) > idx:
                child.addprevious(element)
                return element
        except ValueError:
            continue
    parent.append(element)
    return element


def _set_rfonts(rpr, eastasia=None, latin=None):
    """设置 rPr/rFonts，并清掉模板里可能残留的 theme 字体属性。"""
    if rpr is None:
        return None
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rstyle = rpr.find(qn("w:rStyle"))
        if rstyle is not None:
            rstyle.addnext(rf)
        else:
            rpr.insert(0, rf)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(attr)) is not None:
            del rf.attrib[qn(attr)]
    if latin:
        rf.set(qn("w:ascii"), latin)
        rf.set(qn("w:hAnsi"), latin)
        rf.set(qn("w:cs"), latin)
    if eastasia:
        rf.set(qn("w:eastAsia"), eastasia)
    return rf


def _shade_run(run, fill=CODE_FILL):
    rpr = run._r.get_or_add_rPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    _insert_ordered(rpr, shd, RPR_ORDER)


def _shade_cell(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    _insert_ordered(tcpr, shd, TCPR_ORDER)


def _border_el(tag, size=4, color=GRAY_LINE, val="single", space=0):
    el = OxmlElement(tag)
    el.set(qn("w:val"), val)
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), str(space))
    el.set(qn("w:color"), color)
    return el


def _set_table_borders(table, color=GRAY_LINE, size=4, left_accent=None,
                       inside=True):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right",
                 "insideH", "insideV"):
        if edge.startswith("inside") and not inside:
            el = OxmlElement("w:%s" % edge)
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "auto")
        elif edge == "left" and left_accent:
            el = _border_el("w:left", size=left_accent[0],
                            color=left_accent[1])
        else:
            el = _border_el("w:%s" % edge, size=size, color=color)
        borders.append(el)
    old = tblpr.find(qn("w:tblBorders"))
    if old is not None:
        tblpr.remove(old)
    _insert_ordered(tblpr, borders, TBLPR_ORDER)


def _set_table_layout(table, widths_cm, cell_margin_twips=None):
    tblpr = table._tbl.tblPr
    # 总宽
    total_tw = int(round(sum(widths_cm) / 2.54 * 1440))
    tblw = OxmlElement("w:tblW")
    tblw.set(qn("w:w"), str(total_tw))
    tblw.set(qn("w:type"), "dxa")
    old = tblpr.find(qn("w:tblW"))
    if old is not None:
        tblpr.remove(old)
    _insert_ordered(tblpr, tblw, TBLPR_ORDER)
    # 固定布局
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    old = tblpr.find(qn("w:tblLayout"))
    if old is not None:
        tblpr.remove(old)
    _insert_ordered(tblpr, layout, TBLPR_ORDER)
    # 单元格内边距
    if cell_margin_twips:
        mar = OxmlElement("w:tblCellMar")
        for side, val in cell_margin_twips.items():
            el = OxmlElement("w:%s" % side)
            el.set(qn("w:w"), str(val))
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        old = tblpr.find(qn("w:tblCellMar"))
        if old is not None:
            tblpr.remove(old)
        _insert_ordered(tblpr, mar, TBLPR_ORDER)


def _row_repeat_header(row):
    tr = row._tr
    trpr = tr.find(qn("w:trPr"))
    if trpr is None:
        trpr = OxmlElement("w:trPr")
        tr.insert(0, trpr)
    tbl_header = OxmlElement("w:tblHeader")
    _insert_ordered(trpr, tbl_header, TRPR_ORDER)


def _row_cant_split(row):
    tr = row._tr
    trpr = tr.find(qn("w:trPr"))
    if trpr is None:
        trpr = OxmlElement("w:trPr")
        tr.insert(0, trpr)
    cant = OxmlElement("w:cantSplit")
    _insert_ordered(trpr, cant, TRPR_ORDER)


def _para_bottom_border(paragraph, color=GRAY_LINE, size=6, space=2):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        _insert_ordered(ppr, pbdr, PPR_ORDER)
    pbdr.append(_border_el("w:bottom", size=size, color=color, space=space))


# --------------------------------------------------------------------------- #
# 行内 Markdown 解析
# --------------------------------------------------------------------------- #

INLINE_RE = re.compile(
    r"(\*\*[^*\n]+\*\*"          # **bold**
    r"|__[^_\n]+__"              # __bold__
    r"|`[^`\n]+`"                # `code`
    r"|!?\[[^\]\n]*\]\([^)\n]+\)"  # [text](url)
    r"|~~[^~\n]+~~"              # ~~strike~~
    r"|\*[^*\s][^*\n]*?\*"       # *italic*
    r")"
)

_ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|~])")


def strip_inline(text: str) -> str:
    """去掉行内 Markdown 标记，得到纯文本（用于标题 / 题注）。"""
    text = _ESCAPE_RE.sub(r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("__", "")
    text = text.replace("~~", "")
    text = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"\1", text)
    text = text.replace("`", "")
    return text.strip()


def parse_inline(text: str):
    """把一行 Markdown 拆成 [(kind, value, extra), ...]，kind ∈ text/bold/code/link/strike/italic。"""
    text = _ESCAPE_RE.sub(r"\1", text)
    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            out.append(("text", text[pos:m.start()], None))
        token = m.group(0)
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            out.append(("bold", token[2:-2], None))
        elif token.startswith("__") and token.endswith("__") and len(token) > 4:
            out.append(("bold", token[2:-2], None))
        elif token.startswith("`") and token.endswith("`"):
            out.append(("code", token[1:-1], None))
        elif token.startswith("~~") and token.endswith("~~"):
            out.append(("strike", token[2:-2], None))
        elif token.startswith("["):
            mm = re.match(r"\[([^\]]*)\]\(([^)]+)\)", token)
            if mm:
                out.append(("link", mm.group(1), mm.group(2)))
            else:
                out.append(("text", token, None))
        elif token.startswith("!["):
            mm = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", token)
            out.append(("text", mm.group(1) if mm else token, None))
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            out.append(("italic", token[1:-1], None))
        else:
            out.append(("text", token, None))
        pos = m.end()
    if pos < len(text):
        out.append(("text", text[pos:], None))
    return out


# --------------------------------------------------------------------------- #
# Markdown 块解析
# --------------------------------------------------------------------------- #

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
IMAGE_ONLY_RE = re.compile(r"^!\[([^\]]*)\]\((.+?)\)\s*(?:\{w=([0-9.]+)\})?\s*$")
UL_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
OL_RE = re.compile(r"^(\s*)(\d+)[.)]\s+(.*)$")
TOC_RE = re.compile(r"^\s*<!--\s*TOC:([12])\|(.*)\|([^|]*?)\s*-->\s*$",
                    re.IGNORECASE)
TABLE_SEP_RE = re.compile(
    r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
COMMENT_RE = re.compile(r"^\s*<!--(.*?)-->\s*$")


@dataclass
class Block:
    kind: str
    text: str = ""
    level: int = 0
    items: list = field(default_factory=list)       # 列表 [(level, text)]
    header: list = field(default_factory=list)      # 表头单元格
    rows: list = field(default_factory=list)        # 表体单元格
    aligns: list = field(default_factory=list)      # 列对齐 l/c/r
    paragraphs: list = field(default_factory=list)  # 引用块段落
    path: str = ""                                  # 图片路径
    alt: str = ""                                   # 图片 alt / 题注
    line: int = 0                                   # 源文件行号
    meta: dict = field(default_factory=dict)


def _join_soft_lines(lines):
    """合并 Markdown 软换行：中日韩之间不加空格，其余保留一个空格。"""
    out = ""
    for raw in lines:
        ln = raw.strip()
        if not ln:
            continue
        if not out:
            out = ln
            continue
        prev, nxt = out[-1], ln[0]
        if CJK_CHAR.match(prev) and CJK_CHAR.match(nxt):
            out += ln
        elif CJK_CHAR.match(prev) and nxt in ",.;:!?，。；：！？、）》」』":
            out += ln
        else:
            out += " " + ln
    return out


def _split_table_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.replace("\\|", "|").strip() for c in cells]


def _is_table_start(lines, i):
    if i + 1 >= len(lines):
        return False
    cur, nxt = lines[i], lines[i + 1]
    if "|" not in cur or "|" not in nxt:
        return False
    if not TABLE_SEP_RE.match(nxt):
        return False
    return True


def parse_blocks(text: str, preserve_soft_breaks: bool = False):
    """把 Markdown 文本解析为 Block 列表。

    preserve_soft_breaks=True 用于封面：不加空行的相邻行保持为独立行（渲染时逐行居中），
    避免 Markdown 软换行把封面多行信息合并成一段。
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    lines = text.split("\n")
    blocks = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        # 围栏代码块（SRS 约定不需要，但容错）
        m = FENCE_RE.match(raw)
        if m:
            fence = m.group(1)
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith(fence[:3]):
                buf.append(lines[i])
                i += 1
            i += 1
            blocks.append(Block("code", text="\n".join(buf), line=i))
            continue

        # 目录行（由 build_srs.py 注入）
        m = TOC_RE.match(raw)
        if m:
            blocks.append(Block("toc", text=m.group(2),
                                level=int(m.group(1)),
                                meta={"page": m.group(3)}, line=i + 1))
            i += 1
            continue

        # HTML 注释：pagebreak / coverend / toc 区域标记 / 普通注释
        m = COMMENT_RE.match(raw)
        if m:
            body = m.group(1).strip().lower()
            if "pagebreak" in body or "page-break" in body or "newpage" in body:
                blocks.append(Block("pagebreak", line=i + 1))
            elif "coverend" in body or "cover-end" in body:
                blocks.append(Block("coverend", line=i + 1))
            elif re.search(r"\blandscape\b|横排", body):
                blocks.append(Block("landscape", line=i + 1))
            elif re.search(r"\bportrait\b|竖排", body):
                blocks.append(Block("portrait", line=i + 1))
            elif body in ("toc", "/toc", "toc:begin", "toc:end"):
                blocks.append(Block("marker", text=body, line=i + 1))
            # 其它注释直接忽略
            i += 1
            continue
        if s.startswith("<!--"):
            # 多行注释
            while i < n and "-->" not in lines[i]:
                i += 1
            i += 1
            continue

        # 标题
        m = HEADING_RE.match(s)
        if m:
            level = len(m.group(1))
            if level > 4:
                level = 4
            blocks.append(Block("heading", text=m.group(2), level=level,
                                line=i + 1))
            i += 1
            continue

        # 水平线
        if HR_RE.match(s):
            blocks.append(Block("hr", line=i + 1))
            i += 1
            continue

        # 独立成段的图片
        m = IMAGE_ONLY_RE.match(s)
        if m:
            blocks.append(Block("image", alt=m.group(1).strip(),
                                path=m.group(2).strip().strip("<>"),
                                line=i + 1,
                                meta={"width_cm": float(m.group(3))}
                                if m.group(3) else {}))
            i += 1
            continue

        # 表格
        if _is_table_start(lines, i):
            header = _split_table_row(lines[i])
            aligns = []
            for cell in _split_table_row(lines[i + 1]):
                c = cell.strip()
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("c")
                elif c.endswith(":"):
                    aligns.append("r")
                else:
                    aligns.append("l")
            i += 2
            rows = []
            while i < n:
                ln = lines[i].strip()
                if not ln or "|" not in ln:
                    break
                if ln.startswith("#") or COMMENT_RE.match(ln):
                    break
                rows.append(_split_table_row(ln))
                i += 1
            blocks.append(Block("table", header=header, rows=rows,
                                aligns=aligns, line=i))
            continue

        # 引用块
        if s.startswith(">"):
            paras, buf = [], []
            while i < n:
                ln = lines[i]
                st = ln.strip()
                if not st.startswith(">"):
                    break
                content = st[1:].strip()
                if content:
                    buf.append(content)
                elif buf:
                    paras.append(_join_soft_lines(buf))
                    buf = []
                i += 1
            if buf:
                paras.append(_join_soft_lines(buf))
            blocks.append(Block("quote", paragraphs=paras or [""], line=i))
            continue

        # 列表
        if UL_RE.match(raw) or OL_RE.match(raw):
            ordered = bool(OL_RE.match(raw)) and not UL_RE.match(raw)
            items = []
            while i < n:
                ln = lines[i]
                st = ln.strip()
                if not st:
                    break
                mu, mo = UL_RE.match(ln), OL_RE.match(ln)
                if mu:
                    indent = len(mu.group(1))
                    items.append((min(indent // 2, 2), mu.group(2)))
                elif mo:
                    indent = len(mo.group(1))
                    ordered = True
                    items.append((min(indent // 2, 2), mo.group(3)))
                elif ln.startswith(("  ", "\t")) and items:
                    lvl, prev = items[-1]
                    items[-1] = (lvl, _join_soft_lines([prev, st]))
                else:
                    break
                i += 1
            blocks.append(Block("list", items=items,
                                meta={"ordered": ordered}, line=i))
            continue

        # 普通段落：一直收集到空行 / 特殊块起始
        buf = [s]
        i += 1
        while i < n:
            ln = lines[i]
            st = ln.strip()
            if not st:
                break
            if (HEADING_RE.match(st) or HR_RE.match(st)
                    or st.startswith(">") or COMMENT_RE.match(st)
                    or IMAGE_ONLY_RE.match(st) or FENCE_RE.match(ln)
                    or _is_table_start(lines, i)
                    or UL_RE.match(ln) or OL_RE.match(ln)):
                break
            buf.append(st)
            i += 1
        blocks.append(Block("para",
                            text=("\n".join(buf) if preserve_soft_breaks
                                  else _join_soft_lines(buf)), line=i))
    return blocks


FIG_RE = re.compile(r"^(图|Figure)\s*[\d一二三四五六七八九十]")
_FIG_REF_HINTS = ("见", "如下", "所示", "展示", "说明", "描述", "参见", "如图")


def reorder_section_markers(blocks):
    """把夹在「表格题注」和「表格」之间的横排/纵向标记前移：

    [表 B-2 题注, <!-- landscape -->, 表格] → [<!-- landscape -->, 表 B-2 题注, 表格]
    保证题注与表格在同一节（同一页宽）里，避免题注留在纵向页、表格跑到横向页。
    """
    out = []
    i = 0
    while i < len(blocks):
        if (i + 2 < len(blocks)
                and blocks[i].kind == "table_caption"
                and blocks[i + 1].kind in ("landscape", "portrait")
                and blocks[i + 2].kind == "table"):
            out.append(blocks[i + 1])
            out.append(blocks[i])
            out.append(blocks[i + 2])
            i += 3
            continue
        out.append(blocks[i])
        i += 1
    return out


def mark_captions(blocks):
    """标记表格题注，并处理「图片前后独立成段的图题注」重复问题。

    * 表格前紧邻、以「表 x-y」开头的独立段落 → 表格题注；
    * 图片前后紧邻、以「图 x-y」开头的独立短段落 → 图片题注（若 alt 为空则复用其文字；
      若 alt 已有题注则去重，避免同一题注出现两次）。
    """
    for idx, blk in enumerate(blocks):
        if blk.kind != "para":
            continue
        plain = strip_inline(blk.text).strip()
        nxt = blocks[idx + 1] if idx + 1 < len(blocks) else None
        prev = blocks[idx - 1] if idx > 0 else None
        if nxt is not None and nxt.kind == "table" and re.match(
                r"^(表|Table)\s*[\d一二三四五六七八九十]", plain):
            blk.kind = "table_caption"
            continue
        if not (FIG_RE.match(plain) and len(plain) <= 80):
            continue
        # 明显是「正文引用图」的句子（含提示词 / 句末标点）不当作题注
        is_reference = (any(h in plain for h in _FIG_REF_HINTS)
                        or plain.endswith(("。", "；", "：", "，", ".", ";", ":")))
        if is_reference:
            continue
        if nxt is not None and nxt.kind == "image":
            nxt.alt = (nxt.alt or "").strip() or plain
            blk.kind = "figure_caption_dup"
        elif prev is not None and prev.kind == "image":
            prev.alt = (prev.alt or "").strip() or plain
            blk.kind = "figure_caption_dup"
    return blocks


# --------------------------------------------------------------------------- #
# PDF 字体替换（macOS LibreOffice 没有宋体/黑体）
# --------------------------------------------------------------------------- #

_FONT_FILES_CACHE = None


def _installed_font_families():
    """返回系统可用字体族名单的实现：优先 fc-list，其次扫描常见字体目录文件名。"""
    global _FONT_FILES_CACHE
    if _FONT_FILES_CACHE is not None:
        return _FONT_FILES_CACHE
    families = ""
    for exe in ("fc-list", "/opt/homebrew/bin/fc-list"):
        try:
            out = subprocess.run([exe, ":", "family"], capture_output=True,
                                 text=True, timeout=20)
            if out.returncode == 0 and out.stdout:
                families = out.stdout
                break
        except Exception:
            continue
    names = []
    for d in (Path.home() / "Library/Fonts", Path("/Library/Fonts"),
              Path("/System/Library/Fonts"),
              Path("/System/Library/Fonts/Supplemental")):
        try:
            if d.is_dir():
                names.extend(p.name.lower() for p in d.iterdir() if p.is_file())
        except OSError:
            continue
    _FONT_FILES_CACHE = (families.lower(), " ".join(names))
    return _FONT_FILES_CACHE


def detect_pdf_font_map():
    """
    选择 PDF 转换用的替代字体。返回 {原字体名: 替代字体名}。
    macOS LibreOffice 实测可用：思源宋体/思源黑体、Noto Serif SC、Hiragino Sans GB。
    """
    fams, files = _installed_font_families()

    def has_family(*needles):
        return any(n.lower() in fams for n in needles)

    def has_file(*prefixes):
        return any(files.find(p) >= 0 for p in prefixes)

    serif = None
    if has_family("source han serif cn") or has_file("sourcehanserifcn"):
        serif = "思源宋体"
    elif has_family("noto serif sc"):
        serif = "Noto Serif SC"
    elif has_family("songti sc"):
        serif = "Songti SC"

    sans = None
    if has_family("source han sans cn") or has_file("sourcehansanscn"):
        sans = "思源黑体"
    elif has_family("hiragino sans gb"):
        sans = "Hiragino Sans GB"
    elif has_family("noto sans sc"):
        sans = "Noto Sans SC"
    elif has_family("heiti sc"):
        sans = "Heiti SC"

    mapping = {}
    if serif:
        for name in ("宋体", "SimSun", "仿宋", "FangSong", "楷体", "KaiTi"):
            mapping[name] = serif
    if sans:
        for name in ("黑体", "SimHei", "微软雅黑", "Microsoft YaHei"):
            mapping[name] = sans
    return mapping


def apply_pdf_font_map(doc, mapping):
    if not mapping:
        return
    roots = [doc.element, doc.styles.element]
    for sec in doc.sections:
        for part in (sec.header, sec.footer, sec.first_page_header,
                     sec.first_page_footer, sec.even_page_header,
                     sec.even_page_footer):
            try:
                roots.append(part._element)
            except Exception:
                continue
    for root in roots:
        for rf in root.iter(qn("w:rFonts")):
            ea = rf.get(qn("w:eastAsia"))
            if ea in mapping:
                rf.set(qn("w:eastAsia"), mapping[ea])


# --------------------------------------------------------------------------- #
# 构建器
# --------------------------------------------------------------------------- #

class SrsBuilder:
    def __init__(self, args):
        self.args = args
        self.src_root = Path(args.src_root).resolve()
        self.md_path = Path(args.md_file).resolve()
        self.doc = Document()
        self.blocks = []
        self.cover_blocks = []
        self.body_blocks = []
        self.has_cover = False
        self.report = {
            "images_total": 0,
            "images_embedded": 0,
            "images_missing": [],
            "tables": 0,
            "headings": {"1": 0, "2": 0, "3": 0, "4": 0},
            "headings_outline": [],
            "chapters": [],
            "toc_entries": 0,
            "missing_images": [],
        }
        self.warnings = []
        self.first_body_rendered = False
        # 当前节版心尺寸（横排分节时动态变化）
        self.text_width_cm = TEXT_WIDTH_CM
        self.text_height_cm = 23.4
        self.current_orientation = "portrait"
        self.img_default_w = float(getattr(args, "image_width", 0) or 0)
        self.img_max_h = float(getattr(args, "image_max_height", 0) or 0)
        self.body_align = (WD_ALIGN_PARAGRAPH.LEFT
                           if getattr(args, "body_align", "justify") == "left"
                           else WD_ALIGN_PARAGRAPH.JUSTIFY)
        self.report["sections"] = []

    # ----------------------------- 文档级设置 ----------------------------- #

    def setup_document(self):
        self._setup_styles()
        self._setup_page()
        self._setup_core_properties()

    def _setup_styles(self):
        doc = self.doc
        # Normal：正文样式
        normal = doc.styles["Normal"]
        normal.font.name = BODY_LATIN
        normal.font.size = Pt(BODY_SIZE)
        normal.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
        rpr = normal.element.get_or_add_rPr()
        _set_rfonts(rpr, eastasia=BODY_EA, latin=BODY_LATIN)
        lang = OxmlElement("w:lang")
        lang.set(qn("w:val"), "en-US")
        lang.set(qn("w:eastAsia"), "zh-CN")
        _insert_ordered(rpr, lang, RPR_ORDER)
        pf = normal.paragraph_format
        pf.alignment = self.body_align
        pf.line_spacing = 1.4
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.first_line_indent = Pt(BODY_SIZE * 2)  # 2 字符
        pf.widow_control = True

        # 标题 1-4
        for level in (1, 2, 3, 4):
            st = doc.styles["Heading %d" % level]
            st.font.name = HEAD_LATIN
            st.font.size = Pt(HEAD_SIZES[level])
            st.font.bold = False
            st.font.italic = False
            st.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
            srpr = st.element.get_or_add_rPr()
            _set_rfonts(srpr, eastasia=HEAD_EA, latin=HEAD_LATIN)
            spf = st.paragraph_format
            spf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            spf.first_line_indent = Pt(0)
            spf.line_spacing = 1.2
            spf.space_before = Pt({1: 0, 2: 12, 3: 8, 4: 6}[level])
            spf.space_after = Pt({1: 12, 2: 6, 3: 4, 4: 3}[level])
            spf.keep_with_next = True
            spf.keep_together = True
            spf.page_break_before = (level == 1)
        # 一级标题下加一条浅灰分隔线
        h1 = doc.styles["Heading 1"]
        ppr = h1.element.get_or_add_pPr()
        pbdr = ppr.find(qn("w:pBdr"))
        if pbdr is None:
            pbdr = OxmlElement("w:pBdr")
            _insert_ordered(ppr, pbdr, PPR_ORDER)
        pbdr.append(_border_el("w:bottom", size=6, color=GRAY_LINE, space=4))

    # ------------------------------ 分节 / 页面 ------------------------------ #

    def _setup_page(self):
        """第一节：A4 纵向；有封面时启用「不同首页」。"""
        sec = self.doc.sections[0]
        self._configure_section(sec, landscape=False, first=True)
        self._build_header_footer(sec, self.text_width_cm)

    def _configure_section(self, sec, landscape=False, first=False):
        """设置节的页面尺寸、页边距与版心宽度。"""
        if landscape:
            sec.page_width = Cm(29.7)
            sec.page_height = Cm(21.0)
            sec.top_margin = Cm(2.4)
            sec.bottom_margin = Cm(2.4)
            sec.left_margin = Cm(2.2)
            sec.right_margin = Cm(2.2)
            self.text_width_cm = LANDSCAPE_WIDTH_CM
            self.text_height_cm = 14.7   # 21 - 2.4*2 - 页眉页脚余量
        else:
            sec.page_width = Cm(21.0)
            sec.page_height = Cm(29.7)
            sec.top_margin = Cm(2.5)
            sec.bottom_margin = Cm(2.3)
            sec.left_margin = Cm(2.5)
            sec.right_margin = Cm(2.5)
            self.text_width_cm = TEXT_WIDTH_CM
            self.text_height_cm = 21.5
        sec.header_distance = Cm(1.4)
        sec.footer_distance = Cm(1.2)
        # 只有第一节（封面）使用「不同首页」
        sec.different_first_page_header_footer = bool(first and self.has_cover)

    def _clear_paragraph(self, paragraph):
        """清空段落内容（文本 / 域 / 制表位），用于重建页眉页脚。"""
        for child in list(paragraph._p):
            if child.tag != qn("w:pPr"):
                paragraph._p.remove(child)
        try:
            paragraph.paragraph_format.tab_stops.clear_all()
        except Exception:
            pass

    def _build_header_footer(self, sec, width_cm):
        """按当前节宽重建页眉页脚。

        页眉不用「制表位 + 右对齐 tab」：实测 LibreOffice 会忽略页眉里超过约
        半版心的自定义制表位，导致右侧文字没有贴右边界。改用 1×2 无框表格
        （左格左对齐、右格右对齐、表格底边为分隔线），Word / LibreOffice 均稳定。
        页脚用段落居中 + PAGE/NUMPAGES 域，与横竖排无关。
        """
        try:
            sec.header.is_linked_to_previous = False
            sec.footer.is_linked_to_previous = False
        except Exception:
            pass

        # ---------- 页眉：1×2 表格 ----------
        try:
            hdr_el = sec.header._element
            for child in list(hdr_el):
                hdr_el.remove(child)
            header = sec.header
            widths = [width_cm / 2.0, width_cm / 2.0]
            tbl = header.add_table(rows=1, cols=2, width=Cm(width_cm))
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            _set_table_layout(tbl, widths,
                              cell_margin_twips={"top": 0, "left": 0,
                                                 "bottom": 0, "right": 0})
            borders = OxmlElement("w:tblBorders")
            for edge in ("top", "left", "bottom", "right",
                         "insideH", "insideV"):
                el = _border_el("w:%s" % edge, size=4, color=GRAY_LINE)
                if edge != "bottom":
                    el.set(qn("w:val"), "none")
                    el.set(qn("w:sz"), "0")
                    el.set(qn("w:color"), "auto")
                borders.append(el)
            old = tbl._tbl.tblPr.find(qn("w:tblBorders"))
            if old is not None:
                tbl._tbl.tblPr.remove(old)
            _insert_ordered(tbl._tbl.tblPr, borders, TBLPR_ORDER)
            for j, text in enumerate((self.args.header_left,
                                      self.args.header_right)):
                cell = tbl.rows[0].cells[j]
                cell.width = Cm(widths[j])
                p = cell.paragraphs[0]
                pf = p.paragraph_format
                pf.space_before = Pt(0)
                pf.space_after = Pt(3)
                pf.line_spacing = 1.0
                pf.first_line_indent = Pt(0)
                pf.alignment = (WD_ALIGN_PARAGRAPH.LEFT if j == 0
                                else WD_ALIGN_PARAGRAPH.RIGHT)
                self._header_run(p, text)
            # 表格后补一个小段落，保证 header 以段落结尾（Word 兼容）
            tail = header.add_paragraph()
            tail.paragraph_format.space_before = Pt(0)
            tail.paragraph_format.space_after = Pt(0)
            tail.paragraph_format.line_spacing = 1.0
            tr = tail.add_run()
            tr.font.size = Pt(1)
        except Exception as exc:
            self.warnings.append("页眉重建失败：%s" % exc)

        # ---------- 页脚：居中 + PAGE / NUMPAGES 域 ----------
        fp = sec.footer.paragraphs[0]
        self._clear_paragraph(fp)
        fpf = fp.paragraph_format
        fpf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fpf.space_before = Pt(2)
        fpf.space_after = Pt(0)
        fpf.line_spacing = 1.0
        self._footer_run(fp, "第 ")
        self._footer_field(fp, "PAGE", "1")
        self._footer_run(fp, " 页 / 共 ")
        self._footer_field(fp, "NUMPAGES", "1")
        self._footer_run(fp, " 页")

        if sec.different_first_page_header_footer:
            # 首页页眉/页脚保持为空（不同首页 = 封面）
            try:
                for part in (sec.first_page_header, sec.first_page_footer):
                    for p in part.paragraphs:
                        for r in list(p.runs):
                            r._r.getparent().remove(r._r)
            except Exception:
                pass

    def _switch_orientation(self, landscape, line=None):
        """插入新节切换横排 / 纵向；重复方向时忽略。"""
        orientation = "landscape" if landscape else "portrait"
        if orientation == self.current_orientation:
            return
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._configure_section(sec, landscape=landscape, first=False)
        try:
            self._build_header_footer(sec, self.text_width_cm)
        except Exception as exc:  # 页眉页脚重建失败不应中断整篇构建
            self.warnings.append("横排分节页眉页脚重建失败：%s" % exc)
        self.current_orientation = orientation
        self.report["sections"].append({
            "orientation": orientation,
            "text_width_cm": round(self.text_width_cm, 2),
            "source_line": line,
        })

    def _header_run(self, paragraph, text):
        run = paragraph.add_run(text)
        run.font.size = Pt(9)
        run.font.name = BODY_LATIN
        run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                    latin=BODY_LATIN)
        return run

    def _footer_run(self, paragraph, text):
        run = paragraph.add_run(text)
        run.font.size = Pt(9)
        run.font.name = BODY_LATIN
        run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                    latin=BODY_LATIN)
        return run

    def _footer_field(self, paragraph, instr, cached):
        def field_run():
            run = paragraph.add_run()
            run.font.size = Pt(9)
            run.font.name = BODY_LATIN
            run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                        latin=BODY_LATIN)
            return run

        r1 = field_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "begin")
        r1._r.append(fc)

        r2 = field_run()
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = " %s " % instr
        r2._r.append(it)

        r3 = field_run()
        fc2 = OxmlElement("w:fldChar")
        fc2.set(qn("w:fldCharType"), "separate")
        r3._r.append(fc2)

        r4 = field_run()
        r4.text = cached

        r5 = field_run()
        fc3 = OxmlElement("w:fldChar")
        fc3.set(qn("w:fldCharType"), "end")
        r5._r.append(fc3)

    def _setup_core_properties(self):
        cp = self.doc.core_properties
        cp.title = self.args.title
        cp.author = self.args.author
        cp.subject = self.args.subject
        cp.last_modified_by = self.args.author
        cp.category = "SRS"
        cp.keywords = "租安 LeaseGuard; SRS; System Analysis and Design; Assignment 1"
        cp.comments = "由 tools/build_srs.sh + tools/md2docx.py 自动生成"
        cp.language = "zh-CN"
        now = _dt.datetime.now().replace(microsecond=0)
        cp.created = now
        cp.modified = now
        cp.revision = 1

    # ------------------------------ 行内文本 ------------------------------ #

    def add_inline(self, paragraph, text, size=BODY_SIZE, color=None,
                   bold=False, eastasia=BODY_EA, latin=BODY_LATIN,
                   italic=False):
        if text is None:
            return
        for kind, value, extra in parse_inline(text):
            if kind == "link":
                self._add_hyperlink(paragraph, value, extra, size, color,
                                    bold)
                continue
            run = paragraph.add_run(value)
            run.font.size = Pt(size)
            run.font.name = latin
            run.font.bold = bool(bold or kind == "bold")
            run.font.italic = bool(italic or kind == "italic")
            if kind == "strike":
                run.font.strike = True
            if kind == "code":
                run.font.name = MONO_LATIN
                run.font.size = Pt(max(size - 0.5, 7.5))
                _set_rfonts(run._r.get_or_add_rPr(), eastasia=eastasia,
                            latin=MONO_LATIN)
                _shade_run(run)
                run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
            else:
                _set_rfonts(run._r.get_or_add_rPr(), eastasia=eastasia,
                            latin=latin)
                if color:
                    run.font.color.rgb = RGBColor.from_string(color)
        if paragraph.runs and color and not paragraph.runs[-1].font.color.rgb:
            pass

    def _add_hyperlink(self, paragraph, text, url, size, color, bold):
        try:
            part = paragraph.part
            r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
        except Exception:
            run = paragraph.add_run(text)
            run.font.size = Pt(size)
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                        latin=BODY_LATIN)
            return
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)
        run = paragraph.add_run(text)
        run.font.size = Pt(size)
        run.font.name = BODY_LATIN
        run.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        run.font.underline = True
        run.font.bold = bool(bold)
        _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                    latin=BODY_LATIN)
        hyperlink.append(run._r)
        paragraph._p.append(hyperlink)

    # ------------------------------ 段落工厂 ------------------------------ #

    def _para(self, align=None, first_indent_cm=None, left_cm=None,
              hanging_cm=None, space_before=0, space_after=0,
              line_spacing=1.4, keep_with_next=False, keep_together=False,
              style=None):
        p = self.doc.add_paragraph(style=style)
        pf = p.paragraph_format
        if align is not None:
            pf.alignment = align
        if first_indent_cm is not None:
            pf.first_line_indent = Cm(first_indent_cm)
        if left_cm is not None:
            pf.left_indent = Cm(left_cm)
        if hanging_cm is not None:
            pf.first_line_indent = Cm(-hanging_cm)
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.line_spacing = line_spacing
        pf.keep_with_next = keep_with_next
        pf.keep_together = keep_together
        pf.widow_control = True
        return p

    # ------------------------------- 渲染 ------------------------------- #

    def build(self, text):
        raw = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
        marker = re.search(r"<!--\s*coverend\s*-->", raw, re.IGNORECASE)
        if marker:
            # 显式封面边界：封面保留原始行（逐行居中），正文照常解析
            self.cover_blocks = mark_captions(
                parse_blocks(raw[:marker.start()], preserve_soft_breaks=True))
            self.body_blocks = reorder_section_markers(
                mark_captions(parse_blocks(raw[marker.end():])))
            self.has_cover = bool(self.cover_blocks)
        else:
            blocks = reorder_section_markers(mark_captions(parse_blocks(raw)))
            first_h1 = next((i for i, b in enumerate(blocks)
                             if b.kind == "heading" and b.level == 1), None)
            if first_h1 is not None and first_h1 > 0:
                self.cover_blocks = blocks[:first_h1]
                self.body_blocks = blocks[first_h1:]
                self.has_cover = True
            else:
                self.cover_blocks = []
                self.body_blocks = list(blocks)
                self.has_cover = False

        self.setup_document()

        # 渲染封面（不同首页：首页无页眉页脚）
        if self.has_cover:
            # 顶部留白，让封面标题落在页面偏上位置（约 4cm）
            for _ in range(2):
                sp = self.doc.add_paragraph()
                sp.paragraph_format.space_before = Pt(0)
                sp.paragraph_format.space_after = Pt(0)
                sp.paragraph_format.line_spacing = 1.0
                r = sp.add_run()
                r.font.size = Pt(22)
            for blk in self.cover_blocks:
                self.render_block(blk, in_cover=True)
            # 若正文第一个块不是 H1，则显式分页（H1 自身带 page_break_before）
            first_body = next((b for b in self.body_blocks
                               if b.kind not in ("marker", "coverend")), None)
            if first_body is not None and not (
                    first_body.kind == "heading" and first_body.level == 1):
                self._page_break()

        # 渲染正文
        body = [b for b in self.body_blocks if b.kind not in ("marker", "coverend")]
        for idx, blk in enumerate(body):
            nxt = body[idx + 1] if idx + 1 < len(body) else None
            if blk.kind == "pagebreak":
                if nxt is None:
                    continue
                if nxt.kind == "heading" and nxt.level == 1:
                    continue  # H1 自带分页，避免空白页
                if nxt.kind in ("landscape", "portrait"):
                    continue  # 分节符本身会另起一页
            self.render_block(blk)

        if not self.doc.paragraphs:
            raise SystemExit("[FATAL] 输入 Markdown 没有可渲染内容")
        return self.report

    def render_block(self, blk, in_cover=False):
        kind = blk.kind
        if kind == "heading":
            self._render_heading(blk, in_cover)
        elif kind == "para":
            self._render_paragraph(blk.text, in_cover)
        elif kind == "table_caption":
            self._render_table_caption(blk.text)
        elif kind == "table":
            self._render_table(blk)
        elif kind == "image":
            self._render_image(blk)
        elif kind == "quote":
            self._render_quote(blk.paragraphs)
        elif kind == "list":
            self._render_list(blk)
        elif kind == "toc":
            self._render_toc_entry(blk)
        elif kind == "hr":
            self._render_hr()
        elif kind == "pagebreak":
            self._page_break()
        elif kind == "landscape":
            self._switch_orientation(True, blk.line)
        elif kind == "portrait":
            self._switch_orientation(False, blk.line)
        elif kind == "code":
            self._render_code_block(blk.text)
        # marker / coverend 忽略

    # ---------- 标题 ----------

    def _render_heading(self, blk, in_cover=False):
        level = max(1, min(4, blk.level))
        text = strip_inline(blk.text)
        if not text:
            return
        if in_cover:
            sizes = {1: 26, 2: 16, 3: 13, 4: 12}
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf.first_line_indent = Pt(0)
            pf.line_spacing = 1.2
            pf.space_before = Pt({1: 0, 2: 10, 3: 8, 4: 6}[level])
            pf.space_after = Pt({1: 8, 2: 4, 3: 3, 4: 3}[level])
            pf.keep_with_next = True
            run = p.add_run(text)
            run.font.size = Pt(sizes[level])
            run.font.name = HEAD_LATIN
            run.font.bold = False
            run.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=HEAD_EA,
                        latin=HEAD_LATIN)
            if level == 1:
                _para_bottom_border(p, color="1D4ED8", size=8, space=6)
            return

        self.report["headings"][str(level)] += 1
        self.report["headings_outline"].append({"level": level, "text": text})
        p = self.doc.add_paragraph(style="Heading %d" % level)
        run = p.add_run(text)
        run.font.name = HEAD_LATIN
        run.font.size = Pt(HEAD_SIZES[level])
        run.font.bold = False
        run.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
        _set_rfonts(run._r.get_or_add_rPr(), eastasia=HEAD_EA,
                    latin=HEAD_LATIN)

    # ---------- 正文段落 ----------

    def _render_paragraph(self, text, in_cover=False):
        if not text.strip():
            return
        if in_cover:
            # 封面：每个原始行各自居中成段（不缩进、不加段间距）
            for line in text.split("\n"):
                line = line.strip()
                if not line:
                    continue
                p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                               first_indent_cm=0, space_before=0,
                               space_after=1, line_spacing=1.35)
                self.add_inline(p, line, size=12, color="374151")
            return
        p = self._para(align=self.body_align,
                       first_indent_cm=BODY_SIZE * 2 / 28.3465,
                       space_before=0, space_after=0, line_spacing=1.4)
        self.add_inline(p, text)

    def _render_table_caption(self, text):
        p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                       first_indent_cm=0, space_before=8, space_after=3,
                       line_spacing=1.15, keep_with_next=True)
        self.add_inline(p, text.strip(), size=CAPTION_SIZE, color=GRAY_TEXT,
                        bold=True)

    # ---------- 表格 ----------

    @staticmethod
    def _visual_len(text):
        """按视觉宽度估算：中文/全角 1.0，ASCII 约 0.55。"""
        plain = strip_inline(text or "")
        total = 0.0
        for ch in plain:
            total += 1.0 if ord(ch) > 0x2E7F else 0.55
        return total

    # 不可断 token：ID（FR-CR-01 / NFR-PR-01 / UC-02 …）与长英文单词
    _ID_TOKEN_RE = re.compile(r"^[A-Z]{1,}(?:-[A-Z0-9]+)+$")
    _TOKEN_STRIP = "，。；：、（）()[]【】《》,.!?;:'\"“”‘’"

    @classmethod
    def _min_col_width(cls, values):
        """列的最小宽度（cm）：保证最长的单个 ASCII token 不被折断。

        Word 会把 `FR-CR-01` 在连字符处断成 `FR-` / `CR-01`，因此列宽必须
        至少放得下最长 token。估算按 9pt 拉丁字 ≈ 0.20cm/字符，加 0.30cm
        单元格边距余量；ID 列（形如 FR-*、NFR-*、UC-*）再加 0.10cm 安全余量。
        """
        longest = 0
        is_id_col = False
        token_re = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+#%()\-]*")
        for value in values:
            plain = strip_inline(value or "")
            # 从中文/标点混排中抽出纯 ASCII token（如「NFR-A-01、NFR-PR-01」→ 两个 ID）
            for tok in token_re.findall(plain):
                core = tok.strip(cls._TOKEN_STRIP)
                # CJK 可逐字断行，只需关心纯 ASCII 的「不可断」token
                if len(core) < 3 or any(ord(c) >= 128 for c in core):
                    continue
                # 去掉包裹的标点后再判 ID
                longest = max(longest, len(core))
                if cls._ID_TOKEN_RE.match(core.rstrip(".:,;!?")):
                    is_id_col = True
        if longest < 3:
            return 0.0, is_id_col
        # 9pt 拉丁大写字母 ≈ 0.20cm/字符；0.40cm 覆盖单元格左右内边距，
        # ID 列（FR-CR-01 / A-JR-01 / NFR-PR-01 …）再加 0.15cm 安全余量，
        # 避免 Word 在连字符处把 ID 断成两行。
        width = 0.20 * longest + 0.40 + (0.15 if is_id_col else 0.0)
        # 单个超长 token（URL 等）不强求，避免为它挤压其他列
        return min(width, 5.0), is_id_col

    @classmethod
    def _column_widths(cls, header, rows, total_cm=TEXT_WIDTH_CM):
        """按内容分配列宽，并保证「不可断 token」列的最小宽度（总计 16cm）。"""
        ncols = len(header)
        if ncols == 0:
            return []
        weights = []
        min_widths = []
        for j in range(ncols):
            values = [header[j] if j < len(header) else ""]
            values += [row[j] for row in rows if j < len(row)]
            vlen = sorted(cls._visual_len(v) for v in values) or [4.0]
            med = vlen[len(vlen) // 2]
            peak = vlen[-1] if vlen else 4.0
            weight = max(4.0, min(60.0, 0.4 * peak + 0.6 * med))
            # 表头较长的列给一点加权，避免「自主等级」被压成逐字换行
            head_v = cls._visual_len(header[j] if j < len(header) else "")
            weight = max(weight, head_v * 1.7)
            weights.append(weight)
            min_w, _ = cls._min_col_width(values)
            # 短表头（≤4 字）不应被拆成两行：给出能放下表头的最小宽度
            if 3 <= head_v <= 4:
                min_w = max(min_w, head_v * 0.42 + 0.55)
            min_widths.append(min_w)

        # 列数很多时全局下限适当降低，避免总宽超版心
        floor_w = min(1.15, total_cm / max(ncols, 1) * 0.72)
        min_widths = [max(m, floor_w) for m in min_widths]

        wsum = sum(weights) or 1.0
        targets = [total_cm * w / wsum for w in weights]
        widths = [max(t, m) for t, m in zip(targets, min_widths)]

        # 1) 超宽：只从「宽于最小宽度」的列按富余比例回收，不破坏 ID 列
        over = sum(widths) - total_cm
        if over > 0.005:
            slack = [w - m for w, m in zip(widths, min_widths)]
            ssum = sum(slack)
            if ssum > 0.005:
                take = min(over, ssum)
                widths = [w - take * s / ssum for w, s in zip(widths, slack)]
            widths = [max(w, m) for w, m in zip(widths, min_widths)]
            # 仍超宽（最小宽度之和本身超过版心）时等比压缩并给出提示
            over2 = sum(widths) - total_cm
            if over2 > 0.005:
                cur = sum(widths)
                widths = [w * total_cm / cur for w in widths]

        # 2) 不足 16cm：把余量优先分给内容最多的列
        under = total_cm - sum(widths)
        if under > 0.005:
            grow = [w - m for w, m in zip(widths, min_widths)]
            gsum = sum(grow)
            if gsum > 0.005:
                widths = [w + under * g / gsum for w, g in zip(widths, grow)]
            else:
                cur = sum(widths) or 1.0
                widths = [w + under * w / cur for w in widths]

        # 3) 最终精确归一化到版心宽度
        cur = sum(widths) or 1.0
        return [w * total_cm / cur for w in widths]

    def _render_table(self, blk):
        self.report["tables"] += 1
        header = list(blk.header)
        rows = [list(r) for r in blk.rows]
        ncols = max([len(header)] + [len(r) for r in rows] + [1])
        header += [""] * (ncols - len(header))
        for r in rows:
            if len(r) < ncols:
                r += [""] * (ncols - len(r))
            elif len(r) > ncols:
                del r[ncols:]
        widths = self._column_widths(header, rows,
                                     total_cm=self.text_width_cm)
        table = self.doc.add_table(rows=len(rows) + 1, cols=ncols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        _set_table_layout(table, widths,
                          cell_margin_twips={"top": 40, "left": 100,
                                             "bottom": 40, "right": 100})
        _set_table_borders(table, color=GRAY_LINE, size=4)
        for j, w in enumerate(widths):
            table.columns[j].width = Cm(w)

        def fill_cell(cell, text, j, is_header):
            cell.width = Cm(widths[j])
            if is_header:
                _shade_cell(cell, TABLE_HEAD_FILL)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.left_indent = Pt(0)
            pf.space_before = Pt(1)
            pf.space_after = Pt(1)
            pf.line_spacing = 1.15
            align = blk.aligns[j] if j < len(blk.aligns) else "l"
            if is_header or align == "c":
                pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif align == "r":
                pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            self.add_inline(p, text, size=TABLE_SIZE, bold=is_header)

        for j, txt in enumerate(header):
            fill_cell(table.rows[0].cells[j], txt, j, True)
        _row_repeat_header(table.rows[0])
        _row_cant_split(table.rows[0])
        for r_i, row in enumerate(rows, start=1):
            for j, txt in enumerate(row):
                fill_cell(table.rows[r_i].cells[j], txt, j, False)
            _row_cant_split(table.rows[r_i])
        # 表后轻微留白
        spacer = self._para(first_indent_cm=0, space_before=0,
                            space_after=6, line_spacing=1.0)
        spacer.add_run("").font.size = Pt(4)

    # ---------- 图片 ----------

    def _resolve_image(self, raw):
        """多根回退解析图片路径。

        依次尝试：
          1. src_root/path            （约定：图片路径相对 SRS/src）
          2. src_root.parent/path     （SRS/path，兼容 models/png/... 写法）
          3. project_root/path        （工作区根，兼容 SRS/models/png/... 写法）
          4. 合并后 md 所在目录 / 当前工作目录 / 绝对路径
        命中即用，全部失败才判缺失。
        """
        raw = raw.strip()
        if raw.startswith("<") and raw.endswith(">"):
            raw = raw[1:-1]
        raw = raw.split(' "')[0].strip()
        # URL 解码（%20 空格等）
        try:
            from urllib.parse import unquote
            raw = unquote(raw)
        except Exception:
            pass
        p = Path(raw)
        candidates = []
        if p.is_absolute():
            candidates.append(p)
        else:
            src_parent = self.src_root.parent
            project_root = src_parent.parent
            candidates.extend([
                self.src_root / raw,
                src_parent / raw,
                project_root / raw,
                self.md_path.parent / raw,
                Path.cwd() / raw,
            ])
        seen = set()
        for c in candidates:
            key = str(c)
            if key in seen:
                continue
            seen.add(key)
            try:
                if c.exists() and c.is_file():
                    return c
            except OSError:
                continue
        return None

    def _render_image(self, blk):
        self.report["images_total"] += 1
        alt = strip_inline(blk.alt) or Path(blk.path).stem
        resolved = self._resolve_image(blk.path)
        if resolved is None:
            self.report["images_missing"].append(
                {"path": blk.path, "alt": alt, "line": blk.line})
            self.warnings.append("图片缺失（第 %s 行）：%s" % (blk.line, blk.path))
            p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                           first_indent_cm=0, space_before=6, space_after=2,
                           line_spacing=1.15)
            run = p.add_run("［图片缺失］")
            run.font.size = Pt(9)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xB9, 0x1C, 0x1C)
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                        latin=BODY_LATIN)
            self.add_inline(p, " %s（%s）" % (alt, blk.path), size=9,
                            color=GRAY_TEXT)
        else:
            try:
                img = DocxImage.from_file(str(resolved))
                px_w, px_h = img.px_width, img.px_height
                dpi = img.horz_dpi if img.horz_dpi and 50 < img.horz_dpi < 1200 else 144
                nat_w = px_w / dpi * 2.54
                nat_h = px_h / dpi * 2.54
                hint = (blk.meta or {}).get("width_cm")
                default_w = self.img_default_w or self.text_width_cm
                max_w = min(hint or default_w, self.text_width_cm)
                max_h = min(self.img_max_h or MAX_IMAGE_H_CM, self.text_height_cm)
                scale = min(1.0, max_w / max(nat_w, 0.1),
                            max_h / max(nat_h, 0.1))
                w_cm = nat_w * scale
                p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                               first_indent_cm=0, space_before=8,
                               space_after=2, line_spacing=1.0,
                               keep_with_next=True)
                run = p.add_run()
                run.add_picture(str(resolved), width=Cm(w_cm))
                self.report["images_embedded"] += 1
            except Exception as exc:  # 损坏 / 不支持的格式（如 SVG）
                self.report["images_missing"].append(
                    {"path": blk.path, "alt": alt, "line": blk.line,
                     "error": str(exc)})
                self.warnings.append(
                    "图片无法嵌入（第 %s 行）：%s（%s）" % (blk.line, blk.path, exc))
                p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                               first_indent_cm=0, space_before=6,
                               space_after=2, line_spacing=1.15)
                run = p.add_run("［图片无法嵌入］")
                run.font.size = Pt(9)
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xB9, 0x1C, 0x1C)
                self.add_inline(p, " %s" % alt, size=9, color=GRAY_TEXT)
        # 题注
        cap = self._para(align=WD_ALIGN_PARAGRAPH.CENTER,
                         first_indent_cm=0, space_before=0, space_after=10,
                         line_spacing=1.15)
        self.add_inline(cap, alt, size=CAPTION_SIZE, color=GRAY_TEXT)

    # ---------- 引用块 ----------

    def _render_quote(self, paragraphs):
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        widths = [self.text_width_cm]
        _set_table_layout(table, widths,
                          cell_margin_twips={"top": 90, "left": 170,
                                             "bottom": 90, "right": 150})
        _set_table_borders(table, color="E2E8F0", size=4,
                           left_accent=(18, QUOTE_ACCENT), inside=False)
        cell = table.rows[0].cells[0]
        cell.width = Cm(self.text_width_cm)
        _shade_cell(cell, QUOTE_FILL)
        _row_cant_split(table.rows[0])
        first = True
        for para in paragraphs:
            if first:
                p = cell.paragraphs[0]
                first = False
            else:
                p = cell.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.left_indent = Pt(0)
            pf.space_before = Pt(0)
            pf.space_after = Pt(3)
            pf.line_spacing = 1.35
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            self.add_inline(p, para, size=9.5, color="1F2937")
        spacer = self._para(first_indent_cm=0, space_before=0,
                            space_after=6, line_spacing=1.0)
        spacer.add_run("").font.size = Pt(4)

    # ---------- 列表 ----------

    def _render_list(self, blk):
        ordered = bool(blk.meta.get("ordered"))
        counters = [0, 0, 0]
        bullets = ["•", "◦", "▪"]
        for level, text in blk.items:
            level = max(0, min(2, level))
            if ordered:
                counters[level] += 1
                for k in range(level + 1, 3):
                    counters[k] = 0
                marker = "%d." % counters[level]
            else:
                marker = bullets[level]
                counters[level] += 1
            left_cm = 0.74 + level * 0.74
            p = self._para(align=WD_ALIGN_PARAGRAPH.LEFT,
                           left_cm=left_cm, hanging_cm=0.48,
                           space_before=0, space_after=2,
                           line_spacing=1.35)
            run = p.add_run(marker + " ")
            run.font.size = Pt(BODY_SIZE)
            run.font.name = HEAD_LATIN
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=HEAD_EA,
                        latin=HEAD_LATIN)
            self.add_inline(p, text)

    # ---------- 目录 ----------

    def _render_toc_entry(self, blk):
        self.report["toc_entries"] += 1
        level = blk.level
        page = (blk.meta.get("page") or "").strip()
        title = strip_inline(blk.text)
        is_l1 = level == 1
        p = self._para(align=WD_ALIGN_PARAGRAPH.LEFT,
                       first_indent_cm=0,
                       left_cm=0 if is_l1 else 0.85,
                       space_before=4 if is_l1 else 0,
                       space_after=1,
                       line_spacing=1.25,
                       keep_together=True)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(self.text_width_cm), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run = p.add_run(title + "\t")
        run.font.size = Pt(11 if is_l1 else 10.5)
        run.font.name = BODY_LATIN
        run.font.bold = is_l1
        run.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
        _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                    latin=BODY_LATIN)
        run2 = p.add_run(page or "—")
        run2.font.size = Pt(11 if is_l1 else 10.5)
        run2.font.name = BODY_LATIN
        run2.font.bold = is_l1
        if not page:
            run2.font.color.rgb = RGBColor(0x9C, 0xA3, 0xAF)
        _set_rfonts(run2._r.get_or_add_rPr(), eastasia=BODY_EA,
                    latin=BODY_LATIN)

    # ---------- 杂项 ----------

    def _render_hr(self):
        p = self._para(first_indent_cm=0, space_before=8, space_after=8,
                       line_spacing=1.0)
        run = p.add_run()
        run.font.size = Pt(2)
        _para_bottom_border(p, color=GRAY_LINE, size=6, space=1)

    def _page_break(self):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        run = p.add_run()
        run.add_break(WD_BREAK.PAGE)
        run.font.size = Pt(1)

    def _render_code_block(self, text):
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        _set_table_layout(table, [self.text_width_cm],
                          cell_margin_twips={"top": 80, "left": 120,
                                             "bottom": 80, "right": 120})
        _set_table_borders(table, color="E2E8F0", size=4)
        cell = table.rows[0].cells[0]
        cell.width = Cm(self.text_width_cm)
        _shade_cell(cell, "F8FAFC")
        for idx, line in enumerate(text.split("\n")):
            p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.line_spacing = 1.15
            run = p.add_run(line if line else " ")
            run.font.size = Pt(8.5)
            run.font.name = MONO_LATIN
            _set_rfonts(run._r.get_or_add_rPr(), eastasia=BODY_EA,
                        latin=MONO_LATIN)
        spacer = self._para(first_indent_cm=0, space_before=0,
                            space_after=6, line_spacing=1.0)
        spacer.add_run("").font.size = Pt(4)

    # ------------------------------ 输出 ------------------------------ #

    def finish(self):
        # 从正文 H1 生成「每章」清单（页码需 PDF 生成后由 index_pdf 补齐）
        for item in self.report["headings_outline"]:
            if item["level"] == 1:
                m = re.match(r"^(\d+|[A-H]|附录\s*[A-H])", item["text"])
                self.report["chapters"].append({
                    "chapter": m.group(1) if m else "",
                    "title": item["text"],
                    "page": None,
                })
        out = Path(self.args.output).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(out))
        saved = [str(out)]
        if self.args.pdf_out:
            mapping = self.args.pdf_font_map_parsed
            if mapping:
                apply_pdf_font_map(self.doc, mapping)
            pdf_out = Path(self.args.pdf_out).resolve()
            pdf_out.parent.mkdir(parents=True, exist_ok=True)
            self.doc.save(str(pdf_out))
            saved.append(str(pdf_out))
            self.report["pdf_font_map"] = mapping
        self.report["outputs"] = saved
        self.report["warnings"] = self.warnings
        if self.args.report_json:
            rp = Path(self.args.report_json).resolve()
            rp.parent.mkdir(parents=True, exist_ok=True)
            rp.write_text(json.dumps(self.report, ensure_ascii=False,
                                     indent=2), encoding="utf-8")
        return saved


# --------------------------------------------------------------------------- #
# PDF 页码索引（供 TOC / 构建报告使用）
# --------------------------------------------------------------------------- #

def extract_headings(text: str, max_level: int = 2):
    """提取合并 Markdown 中的 H1/H2 标题（自动跳过封面区域）。"""
    raw = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    marker = re.search(r"<!--\s*coverend\s*-->", raw, re.IGNORECASE)
    if marker:
        raw = raw[marker.end():]
    blocks = parse_blocks(raw)
    out = []
    for b in blocks:
        if b.kind == "heading" and b.level <= max_level:
            title = strip_inline(b.text)
            if title:
                out.append({"level": b.level, "text": title})
    return out


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", "", s)


def map_heading_pages(pdf_path, headings):
    """在 PDF 中定位每个标题所在的物理页码（从 1 开始）。

    策略：
      1. `pdftotext -layout` 按页切分；
      2. 统计每页命中的标题数，命中数明显偏多的页（目录页）跳过；
      3. 按文档顺序向后搜索，避免正文里的交叉引用误命中。
    返回 (pages 列表, 总页数, 跳过的目录页列表, 未定位列表)。
    """
    pdf = Path(pdf_path)
    try:
        out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                             capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        out = None
    if out is not None and out.returncode == 0:
        page_texts = out.stdout.split("\f")
        if page_texts and not page_texts[-1].strip():
            page_texts = page_texts[:-1]
    else:
        try:
            import fitz
        except Exception as exc:
            raise SystemExit("[FATAL] 找不到 pdftotext 或 PyMuPDF，无法索引 PDF 页码：%s" % exc)
        with fitz.open(pdf) as doc:
            page_texts = [page.get_text("text") for page in doc]
    page_norm = [_norm_text(p) for p in page_texts]
    titles = [_norm_text(h["text"]) for h in headings]
    valid_titles = [t for t in titles if t]

    hits = [sum(1 for t in valid_titles if t and t in pg) for pg in page_norm]
    threshold = max(4, min(8, max(1, len(valid_titles) // 3)))
    toc_pages = {i for i, h in enumerate(hits) if h >= threshold}

    pages = []
    last = 0
    for title in titles:
        found = None
        # The TOC heading is itself extracted from merged Markdown.  It must
        # not match a later prose reference to "目录" and move the search
        # cursor past the real Summary, forcing a false match in the TOC.
        if title == "目录":
            found = next((i for i, text in enumerate(page_texts)
                          if any(_norm_text(line) == title
                                 for line in text.splitlines())), None)
            pages.append(found + 1 if found is not None else None)
            continue
        if title:
            for i in range(last, len(page_norm)):
                if i in toc_pages:
                    continue
                if title in page_norm[i]:
                    # 优先整行精确匹配，若同一页同时命中多标题也可接受
                    found = i
                    break
            if found is None:
                for i in sorted(toc_pages):
                    if title in page_norm[i]:
                        found = i
                        break
        if found is not None:
            last = found
            pages.append(found + 1)
        else:
            pages.append(None)
    unlocated = [headings[i] for i, p in enumerate(pages) if p is None]
    return pages, len(page_texts), sorted(p + 1 for p in toc_pages), unlocated


def run_index_mode(args):
    md = Path(args.md_file)
    if not md.is_file():
        sys.stderr.write("[FATAL] 找不到 Markdown 文件：%s\n" % md)
        return 2
    headings = extract_headings(md.read_text(encoding="utf-8", errors="replace"),
                                max_level=args.index_level)
    pages, total, toc_pages, unlocated = map_heading_pages(args.index_pdf,
                                                           headings)
    outline = []
    chapters = []
    for h, page in zip(headings, pages):
        item = {"level": h["level"], "text": h["text"], "page": page}
        outline.append(item)
        if h["level"] == 1:
            m = re.match(r"^(\d+|[A-H]|附录\s*[A-H])", h["text"])
            chapters.append({"chapter": m.group(1) if m else "",
                             "title": h["text"], "page": page})
    report = {
        "pdf": str(Path(args.index_pdf).resolve()),
        "pages": total,
        "toc_pages": toc_pages,
        "headings_outline": outline,
        "chapters": chapters,
        "unlocated": unlocated,
    }
    if args.pages_json:
        rp = Path(args.pages_json).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    if args.report_json:
        rp = Path(args.report_json).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        merged = {}
        if rp.is_file():
            try:
                merged = json.loads(rp.read_text(encoding="utf-8"))
            except Exception:
                merged = {}
        merged.update({"pages": total, "toc_pages": toc_pages,
                       "headings_outline": outline, "chapters": chapters,
                       "unlocated": unlocated})
        rp.write_text(json.dumps(merged, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    if not args.quiet:
        print("[md2docx] PDF 索引：%s，%d 页，跳过目录页 %s" % (
            Path(args.index_pdf).name, total,
            ",".join(map(str, toc_pages)) or "无"))
        for ch in chapters:
            print("[md2docx]   第 %-4s 页  %s" % (ch["page"] or "—", ch["title"]))
        for h in unlocated:
            print("[WARN] 未在 PDF 中定位到标题：%s" % h["text"])
    if args.pages_json is None and args.report_json is None:
        sys.stderr.write("[FATAL] 索引模式需要 --pages-json 或 --report-json\n")
        return 2
    return 0


# --------------------------------------------------------------------------- #
# 命令行
# --------------------------------------------------------------------------- #

def _parse_font_map(value):
    if not value:
        return None
    v = value.strip()
    if v.lower() in ("none", "off", "0", "false"):
        return {}
    if v.lower() == "auto":
        return detect_pdf_font_map()
    mapping = {}
    for pair in v.split(","):
        if "=" not in pair:
            continue
        a, b = pair.split("=", 1)
        a, b = a.strip(), b.strip()
        if a and b:
            mapping[a] = b
    return mapping


def build_arg_parser():
    ap = argparse.ArgumentParser(
        description="租安 LeaseGuard SRS Markdown → A4 Word 构建器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("用法示例")[-1] if __doc__ else None)
    ap.add_argument("md_file", help="合并后的 Markdown 文件")
    ap.add_argument("-o", "--output", default=None,
                    help="输出 .docx 路径（索引模式可省略）")
    ap.add_argument("--src-root", default="SRS/src",
                    help="图片路径的解析基准（默认 SRS/src）")
    ap.add_argument("--pdf-out", default=None,
                    help="另存一份「供 PDF 转换」的 docx（字体可替换）")
    ap.add_argument("--pdf-font-map", default="none",
                    help="auto | none | 宋体=思源宋体,黑体=思源黑体")
    ap.add_argument("--report-json", default=None, help="构建统计 JSON 输出路径")
    ap.add_argument("--index-pdf", default=None,
                    help="索引模式：从已生成的 PDF 定位标题页码，不构建 docx")
    ap.add_argument("--index-level", type=int, default=2, choices=(1, 2, 3),
                    help="索引的标题层级上限（默认 2 = H1+H2）")
    ap.add_argument("--pages-json", default=None,
                    help="索引模式：标题/章节页码 JSON 输出路径")
    ap.add_argument("--title", default="租安 LeaseGuard SRS v2.0")
    ap.add_argument("--author", default="租安 LeaseGuard 团队")
    ap.add_argument("--subject", default="System Analysis and Design · Assignment 1")
    ap.add_argument("--header-left", default="租安 LeaseGuard · SRS v2.0")
    ap.add_argument("--header-right",
                    default="System Analysis and Design · Assignment 1")
    ap.add_argument("--image-max-height", type=float, default=0.0,
                    help="图片最大高度（cm，默认 21.5）")
    ap.add_argument("--image-width", type=float, default=0.0,
                    help="未标注宽度的图片默认宽度（cm，默认取版心宽）")
    ap.add_argument("--body-align", default="justify", choices=("justify", "left"),
                    help="正文对齐方式；left 可避免 LibreOffice 在两端对齐时吞掉行末标点")
    ap.add_argument("--strict-images", action="store_true",
                    help="有图片缺失时以非零码退出")
    ap.add_argument("--quiet", action="store_true")
    return ap


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    if args.index_pdf:
        return run_index_mode(args)
    if not args.output:
        sys.stderr.write("[FATAL] 构建模式必须指定 -o/--output\n")
        return 2
    args.pdf_font_map_parsed = _parse_font_map(args.pdf_font_map)
    md = Path(args.md_file)
    if not md.is_file():
        sys.stderr.write("[FATAL] 找不到 Markdown 文件：%s\n" % md)
        return 2
    text = md.read_text(encoding="utf-8", errors="replace")
    builder = SrsBuilder(args)
    try:
        report = builder.build(text)
        builder.finish()
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.stderr.write("[FATAL] 构建失败：%s\n" % exc)
        return 2

    if not args.quiet:
        print("[md2docx] 输出：%s" % ", ".join(report.get("outputs", [])))
        print("[md2docx] 标题 H1/H2/H3/H4：%s / 表格 %d / 目录条目 %d" % (
            "/".join(str(report["headings"][k]) for k in ("1", "2", "3", "4")),
            report["tables"], report["toc_entries"]))
        print("[md2docx] 图片：%d/%d 已嵌入%s" % (
            report["images_embedded"], report["images_total"],
            "" if not report["images_missing"] else
            "，缺失 %d" % len(report["images_missing"])))
        for w in builder.warnings:
            print("[WARN] %s" % w)
        if report.get("pdf_font_map"):
            print("[md2docx] PDF 字体替换：%s" % ", ".join(
                "%s→%s" % (k, v) for k, v in report["pdf_font_map"].items()))
    if args.strict_images and report["images_missing"]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
