#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_fallback.py —— SRS 构建器

功能：
  1. 按固定顺序合并 SRS/src 下的章节与附录为单个 Markdown；
  2. 重写图片相对路径（models/ → ../models/，mockups/ → ../mockups/）；
  3. 生成章级静态目录，迭代至提交版 PDF 物理页码一致；
  4. 调用 tools/md2docx.py 生成 docx，再用 LibreOffice 转 PDF；
  5. 输出 SRS/LeaseGuard-SRS-v2.0.docx 与 .pdf，并打印校验摘要。

用法：python3 tools/build_fallback.py [--skip-copy]
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "SRS" / "src"
SECTIONS = SRC / "sections"
APPENDICES = SRC / "appendices"
BUILD = ROOT / ".tmp" / "build"
OUT_DOCX = ROOT / "SRS" / "LeaseGuard-SRS-v2.0.docx"
OUT_PDF = ROOT / "SRS" / "LeaseGuard-SRS-v2.0.pdf"
TOC_MARK = "<!-- toc -->"

SECTION_ORDER = [
    "00-cover.md",
    "00-preface.md",
    "01-toc.md",
    "02-introduction.md",
    "03-strategic-analysis.md",
    "04-roadmap.md",
    "05-usecases.md",
    "06-glossary.md",
    "07-supplementary-spec.md",
    "08-mockups.md",
    "09-references.md",
    "10-contributions.md",
    "11-ai-reflection.md",
]
APPENDIX_ORDER = [f"{ch}-" for ch in "ABCDEFGH"]


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


def collect_files() -> list[Path]:
    files: list[Path] = []
    for name in SECTION_ORDER:
        p = SECTIONS / name
        if p.exists():
            files.append(p)
        else:
            log(f"WARN 缺少章节文件：{name}")
    got = []
    for p in sorted(APPENDICES.glob("*.md")):
        if any(p.name.startswith(pref) for pref in APPENDIX_ORDER):
            got.append(p)
    files.extend(got)
    return files


def merge(files: list[Path]) -> tuple[str, list[tuple[int, str]]]:
    chunks: list[str] = []
    headings: list[tuple[int, str]] = []
    for p in files:
        text = p.read_text(encoding="utf-8")
        if p.name == "01-toc.md":
            chunks.append(text)
            continue
        if p.name == "00-cover.md":
            # 封面标题不进入目录
            chunks.append(text)
            continue
        for line in text.splitlines():
            m = re.match(r"^(#)\s+(.+?)\s*$", line)
            if m:
                headings.append((len(m.group(1)), m.group(2).strip()))
        chunks.append(text)
    merged = "\n\n".join(chunks)
    # 图片路径：相对 SRS/src 的兄弟目录
    merged = re.sub(r"\]\(models/", "](../models/", merged)
    merged = re.sub(r"\]\(mockups/", "](../mockups/", merged)
    return merged, headings


def make_toc(headings: list[tuple[int, str]], pages: dict[str, str]) -> str:
    lines = []
    for level, title in headings:
        page = pages.get(title, "—")
        lines.append(f"<!--TOC:{level}|{title}|{page}-->")
    return "\n".join(lines)


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True,
                          capture_output=True)


def build_once(md_text: str, tag: str) -> tuple[Path, Path]:
    BUILD.mkdir(parents=True, exist_ok=True)
    md_path = BUILD / f"srs-{tag}.md"
    md_path.write_text(md_text, encoding="utf-8")
    docx_path = BUILD / f"LeaseGuard-SRS-{tag}.docx"
    pdfsrc = BUILD / f"LeaseGuard-SRS-{tag}.pdfsrc.docx"
    rep = BUILD / f"report-{tag}.json"
    r = run([sys.executable, str(ROOT / "tools" / "md2docx.py"), str(md_path),
             "-o", str(docx_path), "--src-root", str(SRC),
             "--pdf-out", str(pdfsrc), "--pdf-font-map", "auto",
             "--report-json", str(rep), "--title", "租安 LeaseGuard SRS v2.0",
             "--header-left", "租安 LeaseGuard · SRS v2.0",
             "--author", "租安 LeaseGuard 团队",
             "--subject", "System Analysis and Design · Assignment 1"])
    if r.returncode != 0:
        log(r.stdout[-3000:])
        log(r.stderr[-3000:])
        raise SystemExit("md2docx 失败")
    for line in (r.stdout + r.stderr).splitlines():
        if "图片" in line or "WARN" in line:
            log(line)
    # Preserve body typography; use a plain black Title and heading hierarchy.
    from docx import Document
    from docx.shared import RGBColor
    from docx.oxml.ns import qn
    for generated in (docx_path, pdfsrc):
        doc = Document(generated)
        for style_name in ('Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Heading 3', 'Heading 4'):
            style = doc.styles[style_name]
            style.font.color.rgb = RGBColor(0, 0, 0)
            for border in list(style.element.findall('.//' + qn('w:pBdr'))):
                border.getparent().remove(border)
        first = True
        for p in doc.paragraphs:
            if re.match(r'^表\s+\S+', p.text):
                p.paragraph_format.keep_with_next = True
            if first and p.text.strip():
                p.style = doc.styles['Title']
                first = False
            if p.style.name in ('Title', 'Subtitle') or p.style.name.startswith('Heading'):
                for border in list(p._p.findall('.//' + qn('w:pBdr'))):
                    border.getparent().remove(border)
                for run_ in p.runs:
                    run_.font.color.rgb = RGBColor(0, 0, 0)
        # Give domain names enough width to avoid wrapping each Chinese term
        # onto two lines and leaving one glossary row on a separate page.
        from docx.shared import Cm
        for table in doc.tables:
            if [c.text.strip() for c in table.rows[0].cells] == ['中文', 'English', '定义']:
                table.autofit = False
                available = doc.sections[-1].page_width - doc.sections[-1].left_margin - doc.sections[-1].right_margin
                for col, ratio in zip(table.columns, (0.18, 0.24, 0.58)):
                    col.width = int(available * ratio)
                for row in table.rows:
                    for cell, ratio in zip(row.cells, (0.18, 0.24, 0.58)):
                        cell.width = int(available * ratio)
        # Keep each core screen's heading, short description, image and caption
        # together, so readers do not have to turn a page to see the UI.
        screen_block = []
        for p in doc.paragraphs:
            if p.style.name.startswith('Heading'):
                if screen_block:
                    for part in screen_block[:-1]:
                        part.paragraph_format.keep_with_next = True
                    screen_block[-1].paragraph_format.keep_with_next = False
                    screen_block = []
                if re.match(r'^8\.[4567]\s', p.text):
                    screen_block = [p]
            elif screen_block:
                screen_block.append(p)
        doc.save(generated)
    (ROOT / ".tmp" / "home").mkdir(parents=True, exist_ok=True)
    import os
    full_env = dict(os.environ)
    fontconfig = ROOT / 'tools' / 'design-fontconfig.conf'
    if fontconfig.is_file():
        full_env.setdefault('FONTCONFIG_FILE', str(fontconfig))
    subprocess.run(["soffice", "-env:UserInstallation=" + (ROOT / '.tmp' / 'home').resolve().as_uri(), "--headless", "--convert-to", "pdf",
                    "--outdir", str(BUILD), str(pdfsrc)],
                   check=True, capture_output=True, env=full_env)
    pdf_path = BUILD / f"LeaseGuard-SRS-{tag}.pdfsrc.pdf"
    if not pdf_path.exists():
        raise SystemExit("PDF 转换失败")
    return docx_path, pdf_path


def pdf_pages_text(pdf: Path) -> list[str]:
    r = run(["pdftotext", "-layout", str(pdf), "-"])
    if r.returncode:
        raise SystemExit('pdftotext 失败：'+r.stderr)
    pages = r.stdout.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def norm(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[·•.…:：|]", "", s)
    return s


def locate(headings: list[tuple[int, str]], pages: list[str]) -> dict[str, str]:
    norm_pages = [norm(p) for p in pages]
    # 目录页特征：同一页出现大量「点线 + 页码」；不要用「句点数量」判断（参考文献页有大量 URL/DOI 句点）
    dot_leader = re.compile(r"\.{5,}\s*[—\-\d]+")
    is_toc = [len(dot_leader.findall(p)) >= 5 for p in pages]
    res: dict[str, str] = {}
    for level, title in headings:
        key = norm(title)
        for i, ptxt in enumerate(norm_pages):
            if is_toc[i]:
                continue
            if key and key in ptxt:
                res[title] = str(i + 1)
                break
        if title not in res:
            log(f"WARN 目录标题未定位：{title}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-copy", action="store_true")
    args = ap.parse_args()

    files = collect_files()
    log(f"合并 {len(files)} 个文件")
    merged, headings = merge(files)
    log(f"章级目录标题：{len(headings)}")

    toc_placeholder = make_toc(headings, {})
    md1 = merged.replace(TOC_MARK, toc_placeholder)
    docx1, pdf1 = build_once(md1, "pass1")
    pages = pdf_pages_text(pdf1)
    if len(re.findall(r'[\u4e00-\u9fff]', '\n'.join(pages))) < 1000:
        raise SystemExit('PDF 中文文本缺失；检查 LibreOffice 字体配置，不交付此文件')
    log(f"pass1 页数：{len(pages)}")
    pages_map = locate(headings, pages)
    log(f"定位到 {len(pages_map)}/{len(headings)} 个标题")

    for n in range(2, 6):
        md2 = merged.replace(TOC_MARK, make_toc(headings, pages_map))
        docx2, pdf2 = build_once(md2, f"pass{n}")
        pages2 = pdf_pages_text(pdf2)
        actual = locate(headings, pages2)
        log(f"pass{n} 页数：{len(pages2)}；目录定位 {len(actual)}/{len(headings)}")
        if actual == pages_map and len(actual) == len(headings):
            break
        pages_map = actual
    else:
        raise SystemExit('目录页码未收敛，不复制最终文件')

    if not args.skip_copy:
        OUT_DOCX.write_bytes(docx2.read_bytes())
        shutil.copyfile(pdf2, OUT_PDF)
        log(f"输出：{OUT_DOCX}")
        log(f"输出：{OUT_PDF}")

    # 摘要
    r = run(["pdfinfo", str(pdf2)])
    for line in r.stdout.splitlines():
        if line.startswith(("Pages", "Page size", "File size")):
            log(line)


if __name__ == "__main__":
    main()
