#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_fallback.py —— Lead 的兜底构建器（toolsmith 的 build_srs.sh 就绪后可改用官方版）

功能：
  1. 按固定顺序合并 SRS/src 下的章节与附录为单个 Markdown；
  2. 重写图片相对路径（models/ → ../models/，mockups/ → ../mockups/）；
  3. 两遍生成静态目录（H1+H2，点线页码），页码取提交版 PDF 的物理页；
  4. 调用 tools/md2docx.py 生成 docx，再用 LibreOffice 转 PDF；
  5. 输出 SRS/LeaseGuard-SRS-v1.0.docx 与 .pdf，并打印校验摘要。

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
            m = re.match(r"^(#{1,2})\s+(.+?)\s*$", line)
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
    (ROOT / ".tmp" / "home").mkdir(parents=True, exist_ok=True)
    env = {"HOME": str(ROOT / ".tmp" / "home")}
    import os
    full_env = {**os.environ, **env}
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", str(BUILD), str(pdfsrc)],
                   check=True, capture_output=True, env=full_env)
    pdf_path = BUILD / f"LeaseGuard-SRS-{tag}.pdfsrc.pdf"
    if not pdf_path.exists():
        raise SystemExit("PDF 转换失败")
    return docx_path, pdf_path


def pdf_pages_text(pdf: Path) -> list[str]:
    r = run(["pdftotext", "-layout", str(pdf), "-"])
    return r.stdout.split("\f")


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
    log(f"标题（H1+H2）：{len(headings)}")

    toc_placeholder = make_toc(headings, {})
    md1 = merged.replace(TOC_MARK, toc_placeholder)
    docx1, pdf1 = build_once(md1, "pass1")
    pages = pdf_pages_text(pdf1)
    log(f"pass1 页数：{len(pages)}")
    pages_map = locate(headings, pages)
    log(f"定位到 {len(pages_map)}/{len(headings)} 个标题")

    md2 = merged.replace(TOC_MARK, make_toc(headings, pages_map))
    docx2, pdf2 = build_once(md2, "pass2")
    pages2 = pdf_pages_text(pdf2)
    log(f"pass2 页数：{len(pages2)}")
    if len(pages2) != len(pages):
        log("WARN pass2 页数与 pass1 不同，目录页码可能偏移")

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
