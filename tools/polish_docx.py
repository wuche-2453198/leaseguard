#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""polish_docx.py — 对 md2docx 生成的 docx 做统一排版。

规则：
  1. 项目符号（• / ◦）改为数字序号：一级 1. 2. 3.，二级 （1）（2）（3）；悬挂缩进。
  2. 正文自然段统一首行缩进 2 字符（10.5pt × 2 = 21pt），两端对齐。
  3. 正文段后距 3pt、行距 1.4、启用孤行控制；标题与表题注设置「与下段同页」。
  4. 居中的封面行、题注、空段不动。

用法： python tools/polish_docx.py <docx>   （原地修改）
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from docx.oxml.ns import qn

CJK_RE = re.compile(r"[\u4e00-\u9fff\uff00-\uffef\u3000-\u303f]")
TOKEN_RE = re.compile(r"[\u4e00-\u9fff\uff00-\uffef\u3000-\u303f]+|[A-Za-z0-9_.\-/:%]+")
CHAR_TW = 210          # 1 个汉字 ≈ 210 twips（10.5pt 字号下的经验值）
LAT_TW = 105           # 1 个西文字符 ≈ 105 twips
CELL_PAD = 216         # 单元格左右内边距合计（Word 默认 108×2）
MAX_SHARE = 0.35       # 单列最多占表宽的 35%，防止长串把表撑爆


def _token_twips(text: str) -> int:
    """估算单元格内容中「不可断行片段」所需的最大宽度。"""
    best = 0
    for tok in TOKEN_RE.findall(text):
        cjk = len(CJK_RE.findall(tok))
        lat = len(tok) - cjk
        best = max(best, cjk * CHAR_TW + lat * LAT_TW)
    return best + CELL_PAD


def fix_table_widths(doc) -> int:
    """把过窄的列加宽到其内容可容纳的最小宽度，差额从最宽的列中按比例扣回。"""
    fixed = 0
    for table in doc.tables:
        try:
            grid = table._tbl.find(qn("w:tblGrid"))
            if grid is None:
                continue
            cols = [int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol"))]
            ncol = len(cols)
            if ncol < 2:
                continue
            # 仅处理无合并单元格的表（每行列数一致）
            if any(len(r.cells) != ncol for r in table.rows):
                continue
            total = sum(cols)
            if total <= 0:
                continue

            need = [0] * ncol
            for r in table.rows:
                for i, c in enumerate(r.cells):
                    need[i] = max(need[i], _token_twips(c.text.strip()))

            cap = int(total * MAX_SHARE)
            need = [min(v, cap) for v in need]
            deficit = [max(0, need[i] - cols[i]) for i in range(ncol)]
            if sum(deficit) <= 0:
                continue

            slack = [max(0, cols[i] - need[i]) for i in range(ncol)]
            pool = sum(slack)
            if pool < sum(deficit):
                continue  # 空间不够，保持原样，避免把长文本列压成竖条

            new = []
            for i in range(ncol):
                add = deficit[i]
                take = int(round(sum(deficit) * slack[i] / pool)) if pool else 0
                new.append(cols[i] + add - min(take, slack[i]))

            diff = total - sum(new)
            if diff:
                widest = max(range(ncol), key=lambda i: new[i])
                new[widest] += diff
            if new == cols:
                continue

            for g, w in zip(grid.findall(qn("w:gridCol")), new):
                g.set(qn("w:w"), str(w))
            tblW = table._tbl.tblPr.find(qn("w:tblW"))
            if tblW is not None:
                tblW.set(qn("w:w"), str(sum(new)))
            for r in table.rows:
                for c, w in zip(r.cells, new):
                    c.width = Pt(w / 20)
            fixed += 1
        except Exception:
            continue
    return fixed

CHAR = Pt(10.5)              # 正文字号，用于换算 2 字符缩进
INDENT = Pt(10.5 * 2)        # 首行缩进 2 字符
L0_TEXT = Pt(10.5 * 3)       # 一级列表正文位置（3 字符）
L0_HANG = Pt(10.5 * 1.4)     # 一级序号悬挂（约 1.4 字符）
L1_TEXT = Pt(10.5 * 5)       # 二级列表正文位置（5 字符）
L1_HANG = Pt(10.5 * 2)       # 二级序号悬挂（2 字符，容纳「（1）」）
BULLET0 = re.compile(r"^[\u2022\u00b7\u25aa\u25e6\u2023]\s*")   # • · ▪ ◦ ‣
BULLET1 = re.compile(r"^[\u25e6\u25cb\u25aa\u2043]\s*")          # ◦ ○ ▪ ⁃
ORDERED = re.compile(r"^(\d{1,2})[.\uff0e]\s+|^\uff08(\d{1,2})\uff09\s*")
CAPTION = re.compile(r"^(图|表)\s?\d+[-.．]\d+")


def _is_list(p) -> bool:
    return bool(BULLET0.match(p.text.strip()))


def _strip_marker(text: str) -> tuple[str, int]:
    if BULLET1.match(text):
        return BULLET1.sub("", text, count=1), 1
    if BULLET0.match(text):
        return BULLET0.sub("", text, count=1), 0
    return text, 0


def polish(path: Path) -> dict:
    doc = Document(str(path))
    stats = {"renumbered0": 0, "renumbered1": 0, "indented": 0, "captions": 0, "headings": 0}

    c0 = c1 = 0          # 一级、二级序号计数
    prev_was_list = False

    for p in doc.paragraphs:
        text = p.text
        stripped = text.strip()
        style = p.style.name

        # ---------- 标题 ----------
        if style.startswith("Heading"):
            pf = p.paragraph_format
            pf.keep_with_next = True
            pf.keep_together = True
            stats["headings"] += 1
            c0 = c1 = 0
            prev_was_list = False
            continue

        # ---------- 空段 ----------
        if not stripped:
            c0 = c1 = 0
            prev_was_list = False
            continue

        pf = p.paragraph_format

        # ---------- 已是数字序号的列表项：只统一缩进，不重复编号 ----------
        om = ORDERED.match(stripped)
        if om:
            level = 0 if om.group(1) else 1
            if level == 0:
                c0 = int(om.group(1))
                c1 = 0
                pf.left_indent = L0_TEXT
                pf.first_line_indent = -L0_HANG
            else:
                c1 = int(om.group(2))
                pf.left_indent = L1_TEXT
                pf.first_line_indent = -L1_HANG
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf.space_before = Pt(0)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.35
            pf.keep_together = True
            prev_was_list = True
            continue

        # ---------- 列表项：改为数字序号 ----------
        if _is_list(p):
            body, level = _strip_marker(stripped)
            if not prev_was_list:
                c0, c1 = 0, 0
            if level == 0:
                c0 += 1
                c1 = 0
                marker = f"{c0}. "
                pf.left_indent = L0_TEXT
                pf.first_line_indent = -L0_HANG
                stats["renumbered0"] += 1
            else:
                c1 += 1
                marker = f"（{c1}）"
                pf.left_indent = L1_TEXT
                pf.first_line_indent = -L1_HANG
                stats["renumbered1"] += 1
            for run in list(p.runs)[1:]:
                run.text = ""
            if p.runs:
                p.runs[0].text = marker + body
            else:
                p.add_run(marker + body)
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf.space_before = Pt(0)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.35
            pf.keep_together = True
            prev_was_list = True
            continue

        # 非列表：重置计数
        prev_was_list = False
        c0 = c1 = 0

        # ---------- 题注 ----------
        if CAPTION.match(stripped):
            pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf.first_line_indent = Pt(0)
            pf.space_before = Pt(6)
            pf.space_after = Pt(3)
            pf.keep_with_next = True
            stats["captions"] += 1
            continue

        # ---------- 封面/居中行：不动 ----------
        if p.alignment == WD_ALIGN_PARAGRAPH.CENTER:
            continue

        # ---------- 正文自然段 ----------
        pf.first_line_indent = INDENT          # 首行缩进 2 字符
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.space_before = Pt(0)
        pf.space_after = Pt(3)
        pf.line_spacing = 1.4
        pf.widow_control = True
        stats["indented"] += 1

    doc.save(str(path))
    stats["tables_fixed"] = fix_table_widths(doc)
    doc.save(str(path))
    return stats


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("用法: python tools/polish_docx.py <docx>")
    p = Path(sys.argv[1])
    s = polish(p)
    print(f"[polish] 一级序号 {s['renumbered0']} 项、二级序号 {s['renumbered1']} 项；"
          f"正文缩进 {s['indented']} 段；题注 {s['captions']} 条；标题 {s['headings']} 个")


if __name__ == "__main__":
    main()
