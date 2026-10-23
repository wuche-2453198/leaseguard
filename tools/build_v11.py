#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_v11.py — 生成 SRS v1.1（docx + PDF）。

与 tools/build_fallback.py 的差别：
  * 输出文件名与 PDF 元数据带 v1.1；页眉只保留品牌与文档类型，不标版本号；
  * docx→PDF 改用本机 Microsoft Word（COM），不依赖 LibreOffice；
  * 目录页码定位改用 PyMuPDF 提取文本，不依赖 poppler 的 pdftotext/pdfinfo。

用法： python tools/build_v11.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "SRS" / "src"
SECTIONS = SRC / "sections"
APPENDICES = SRC / "appendices"
BUILD = ROOT / ".tmp" / "build-v11"
OUT_DOCX = ROOT / "SRS" / "LeaseGuard-SRS-v1.1.docx"
OUT_PDF = ROOT / "SRS" / "LeaseGuard-SRS-v1.1.pdf"
TOC_MARK = "<!-- toc -->"
VERSION = "v1.1"
TITLE = "\u79df\u5b89 LeaseGuard SRS v1.1"
HEADER = "\u79df\u5b89 LeaseGuard \u00b7 SRS"
AUTHOR = "\u79df\u5b89 LeaseGuard \u56e2\u961f"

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
    print(f"[build-v11] {msg}", flush=True)


def collect_files() -> list[Path]:
    files: list[Path] = []
    for name in SECTION_ORDER:
        p = SECTIONS / name
        if p.exists():
            files.append(p)
        else:
            log(f"WARN 缺少章节文件：{name}")
    got = [p for p in sorted(APPENDICES.glob("*.md"))
           if any(p.name.startswith(pref) for pref in APPENDIX_ORDER)]
    files.extend(got)
    return files


def merge(files: list[Path]) -> tuple[str, list[tuple[int, str]]]:
    chunks: list[str] = []
    headings: list[tuple[int, str]] = []
    for p in files:
        text = p.read_text(encoding="utf-8")
        if p.name in ("01-toc.md", "00-cover.md"):
            chunks.append(text)
            continue
        for line in text.splitlines():
            m = re.match(r"^(#{1,2})\s+(.+?)\s*$", line)
            if m:
                headings.append((len(m.group(1)), m.group(2).strip()))
        chunks.append(text)
    merged = "\n\n".join(chunks)
    merged = re.sub(r"\]\(models/", "](../models/", merged)
    merged = re.sub(r"\]\(mockups/", "](../mockups/", merged)
    return merged, headings


def make_toc(headings: list[tuple[int, str]], pages: dict[str, str]) -> str:
    return "\n".join(
        f"<!--TOC:{level}|{title}|{pages.get(title, '—')}-->"
        for level, title in headings
    )


def docx_to_pdf(docx_path: Path, pdf_path: Path) -> None:
    """用本机 Word（COM）把 docx 导出为 PDF。Quit 偶发 RPC 异常，不影响产物。"""
    ps = (
        "$ErrorActionPreference='Stop';"
        "$w=New-Object -ComObject Word.Application;"
        "$w.Visible=$false;$w.DisplayAlerts=0;"
        f"$d=$w.Documents.Open('{docx_path}', $false, $true);"
        f"$d.ExportAsFixedFormat('{pdf_path}', 17);"
        "$d.Close(0);"
        "try{$w.Quit()}catch{};"
        "exit 0"
    )
    r = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        capture_output=True, text=True,
    )
    if not pdf_path.exists() or pdf_path.stat().st_size < 100_000:
        log(r.stdout[-2000:])
        log(r.stderr[-2000:])
        raise SystemExit("Word 导出 PDF 失败")
    if r.returncode != 0:
        log("提示：Word 退出时报错（不影响 PDF 产物）")


def build_once(md_text: str, tag: str) -> tuple[Path, Path]:
    BUILD.mkdir(parents=True, exist_ok=True)
    md_path = BUILD / f"srs-{tag}.md"
    md_path.write_text(md_text, encoding="utf-8")
    docx_path = BUILD / f"LeaseGuard-SRS-{tag}.docx"
    rep = BUILD / f"report-{tag}.json"
    cmd = [
        sys.executable, str(ROOT / "tools" / "md2docx.py"), str(md_path),
        "-o", str(docx_path), "--src-root", str(SRC),
        "--report-json", str(rep),
        "--title", TITLE, "--author", AUTHOR,
        "--subject", "System Analysis and Design \u00b7 Assignment 1",
        "--header-left", HEADER,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        log(r.stdout[-3000:])
        log(r.stderr[-3000:])
        raise SystemExit("md2docx 失败")
    for line in (r.stdout + r.stderr).splitlines():
        if "WARN" in line or "图片" in line:
            log(line)
    # 统一排版：项目符号→数字序号、正文首行缩进两字符、段后距与行距
    sys.path.insert(0, str(ROOT / "tools"))
    from polish_docx import polish
    st = polish(docx_path)
    log(f"排版：一级序号 {st['renumbered0']} 项、二级 {st['renumbered1']} 项、"
        f"正文缩进 {st['indented']} 段、题注 {st['captions']} 条")
    pdf_path = BUILD / f"LeaseGuard-SRS-{tag}.pdf"
    docx_to_pdf(docx_path, pdf_path)
    return docx_path, pdf_path


def pdf_pages_text(pdf: Path) -> list[str]:
    with pymupdf.open(pdf) as doc:
        return [page.get_text("text") for page in doc]


def norm(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    return re.sub(r"[\u00b7\u2022.\u2026:：|]", "", s)


def locate(headings: list[tuple[int, str]], pages: list[str]) -> dict[str, str]:
    norm_pages = [norm(p) for p in pages]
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
    files = collect_files()
    log(f"合并 {len(files)} 个文件")
    merged, headings = merge(files)
    log(f"标题（H1+H2）：{len(headings)}")

    md1 = merged.replace(TOC_MARK, make_toc(headings, {}))
    docx1, pdf1 = build_once(md1, "pass1")
    pages1 = pdf_pages_text(pdf1)
    log(f"pass1 页数：{len(pages1)}")

    pages_map = locate(headings, pages1)
    log(f"定位到 {len(pages_map)}/{len(headings)} 个标题")

    md2 = merged.replace(TOC_MARK, make_toc(headings, pages_map))
    docx2, pdf2 = build_once(md2, "pass2")
    pages2 = pdf_pages_text(pdf2)
    log(f"pass2 页数：{len(pages2)}")
    if len(pages2) != len(pages1):
        log("WARN pass2 页数与 pass1 不同，目录页码可能偏移")

    OUT_DOCX.write_bytes(docx2.read_bytes())
    shutil.copyfile(pdf2, OUT_PDF)

    # Word 导出不会带上文档属性，这里补齐 PDF 元数据
    with pymupdf.open(OUT_PDF) as doc:
        doc.set_metadata({
            "title": TITLE,
            "author": AUTHOR,
            "subject": "System Analysis and Design \u00b7 Assignment 1",
            "keywords": "\u79df\u5b89, LeaseGuard, SRS, \u8f6f\u4ef6\u9700\u6c42\u89c4\u683c\u8bf4\u660e\u4e66, v1.1",
            "creator": "LeaseGuard tools/build_v11.py",
            "producer": "Microsoft Word 17.0 / PyMuPDF",
        })
        tmp = OUT_PDF.with_suffix(".meta.pdf")
        doc.save(tmp, garbage=3, deflate=True)
    tmp.replace(OUT_PDF)

    log(f"输出：{OUT_DOCX}")
    log(f"输出：{OUT_PDF}")

    with pymupdf.open(OUT_PDF) as doc:
        log(f"最终页数：{doc.page_count}")
        log(f"元数据：{doc.metadata.get('title')} / {doc.metadata.get('author')}")

    summary = {
        "version": VERSION,
        "pages": len(pages2),
        "headings": len(headings),
        "toc_located": len(pages_map),
        "docx": str(OUT_DOCX),
        "pdf": str(OUT_PDF),
    }
    (BUILD / "summary-v11.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log("完成")


if __name__ == "__main__":
    main()
