#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_design.py —— 租安 LeaseGuard Part II（Design）文档构建器

流程（对应 `DESIGN/_shared/design-canon.md` §8）：
  1. 按固定顺序合并 `DESIGN/src/sections/`：00-cover → 目录页 → 00-summary → 01…09；
  2. 合并稿插入 `<!-- coverend -->`（封面无页眉页脚）与 `<!-- toc -->` 目录占位；
  3. 两遍目录：pass1 生成占位目录 → md2docx → LibreOffice PDF → `--index-pdf` 取实际页码
     → 回填 `<!--TOC:级|标题|页码-->` → pass2；若 pass2 页码漂移则再跑 pass3 收敛；
  4. 图片宽度统一到 14.5 cm（band 14–15 cm），受页高上限 21.5 cm 约束（竖长图例外会被记录）；
     PNG 字节与其 300 dpi 元数据原样嵌入，不重采样；
  5. 输出 `DESIGN/deliverables/LeaseGuard-Design-v1.0.docx/.pdf`；
     构建摘要写 `DESIGN/review/build-report.md`。

用法：
  python3 tools/build_design.py                  # 完整构建（两遍目录 + PDF）
  python3 tools/build_design.py --skip-pdf       # 只出 DOCX（目录页码留占位，调试用）
  python3 tools/build_design.py --only-sections 01,02     # 只构建部分章节（单遍，调试用）
  python3 tools/build_design.py --dry-run        # 只做合并与自检，不调 md2docx
  python3 tools/build_design.py --out-dir .local/build/preview
  python3 tools/build_design.py --report DESIGN/review/build-report.md

退出码：0 = 成功；2 = 环境/输入错误；3 = md2docx 或 PDF 转换失败。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / ".local" / "vendor"
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))
DESIGN = ROOT / "DESIGN"
SECTIONS = DESIGN / "src" / "sections"
BUILD = ROOT / ".local" / "build" / "design"
OUT_DIR = ROOT / "DESIGN" / "deliverables"
REPORT_PATH = DESIGN / "review" / "build-report.md"

COVER_END = "<!-- coverend -->"

TITLE = "租安 LeaseGuard Part II 设计文档 v1.0"
AUTHOR = "租安 LeaseGuard 团队"
SUBJECT = "System Analysis and Design · Assignment 2 (Part II: Design)"
HEADER_LEFT = "租安 LeaseGuard · Part II Design v1.0"
HEADER_RIGHT = "Assignment 2 · Part II: Design"
KEYWORDS = ("租安 LeaseGuard; Part II Design; System Analysis and Design; "
            "Architecture; Design Decisions; Design Models")

OUT_BASENAME = "LeaseGuard-Design-v1.0"
SRS_PDF_HINT = ROOT / "SRS" / "LeaseGuard-SRS-v2.0.pdf"

# 图片宽度：默认 14.5 cm；为消除图片造成的版面空白，个别竖长图可下调到 12.5 cm
IMG_WIDTH_CM = 14.5
IMG_MIN_CM = 12.5
IMG_MAX_CM = 15.0
IMG_MAX_H_CM = 21.5

# 章节目录顺序（与 check_design.py 保持一致）
SECTION_ORDER = [
    "00-cover.md",
    "00-summary.md",
    "01-architecture.md",
    "02-adrs.md",
    "03-models.md",
    "04-requirements.md",
    "05-uiux.md",
    "06-open-issues.md",
    "07-references.md",
    "08-ai-reflection.md",
    "09-contributions.md",
]
# 进入目录的章节（封面与目录自身不进目录）
TOC_SOURCES = SECTION_ORDER[1:]

H_RE = re.compile(r"^(#{1,2})\s+(.+?)\s*#*\s*$")
INLINE_RE = re.compile(r"[`*_]{1,2}|!?\[([^\]]*)\]\([^)]*\)")


# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    print("[build_design] %s" % msg, flush=True)


def die(msg: str, code: int = 2) -> "NoReturn":            # noqa: F821
    sys.stderr.write("[FATAL] %s\n" % msg)
    raise SystemExit(code)


def run(cmd, cwd=None, env=None, timeout=600):
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None,
                          text=True, capture_output=True, env=env,
                          timeout=timeout)


def convert_docx_to_pdf(src: Path, out_dir: Path) -> object:
    """Convert with LibreOffice when available, otherwise use local Word."""
    soffice = shutil.which("soffice")
    if not soffice and sys.platform == "win32":
        candidate = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
        if candidate.is_file():
            soffice = str(candidate)
    if soffice:
        lo_home = BUILD / "lo-home"
        lo_home.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        if sys.platform == "darwin":
            env.setdefault("FONTCONFIG_FILE", str(ROOT / "tools/design-fontconfig.conf"))
        return run([
            soffice, "-env:UserInstallation=" + lo_home.resolve().as_uri(),
            "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(src),
        ], env=env, timeout=900)
    if sys.platform == "win32":
        powershell = shutil.which("powershell") or shutil.which("pwsh")
        if not powershell:
            die("找不到 LibreOffice 或 PowerShell，无法导出 PDF", 3)
        return run([
            powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(ROOT / "tools" / "docx_to_pdf.ps1"),
            "-InputPath", str(src), "-OutputDir", str(out_dir),
        ], timeout=900)
    die("找不到 LibreOffice，无法导出 PDF", 3)


# --------------------------------------------------------------------------- #
# 合并
# --------------------------------------------------------------------------- #
def select_files(only_sections: str | None) -> list[Path]:
    """按 --only-sections 选择章节；未指定时返回全部固定顺序。"""
    missing = [n for n in SECTION_ORDER if not (SECTIONS / n).is_file()]
    if only_sections:
        wanted = [t.strip() for t in only_sections.split(",") if t.strip()]
        chosen = []
        for token in wanted:
            hit = [n for n in SECTION_ORDER
                   if n == token or n == token + ".md" or n.startswith(token)]
            if not hit:
                die("--only-sections 未匹配到章节：%s（可选：%s）"
                    % (token, "、".join(SECTION_ORDER)))
            for n in hit:
                if n not in chosen:
                    chosen.append(n)
        chosen.sort(key=SECTION_ORDER.index)
        if "00-cover.md" in missing:
            pass
        return [SECTIONS / n for n in chosen]
    if missing:
        die("缺少章节文件：%s\n        期望目录：%s"
            % ("、".join(missing), SECTIONS))
    return [SECTIONS / n for n in SECTION_ORDER]


def strip_inline(text: str) -> str:
    text = INLINE_RE.sub(lambda m: m.group(1) or "", text)
    return re.sub(r"\s+", " ", text).strip()


def collect_headings(files: list[Path]) -> list[tuple[int, str]]:
    """从参与目录的章节里取 H1（章级目录；封面不进目录）。"""
    out: list[tuple[int, str]] = []
    for p in files:
        if p.name not in TOC_SOURCES:
            continue
        for line in p.read_text(encoding="utf-8").split("\n"):
            m = H_RE.match(line.strip())
            if m and len(m.group(1)) == 1:
                title = strip_inline(m.group(2))
                if title:
                    out.append((len(m.group(1)), title))
    return out


def make_toc(headings: list[tuple[int, str]], pages: dict[str, int | None]) -> str:
    lines = ["# 目录", ""]
    for level, title in headings:
        page = pages.get(title)
        lines.append("<!--TOC:%d|%s|%s-->" % (
            level, title, page if page else "—"))
    return "\n".join(lines)


def merge(files: list[Path], toc_md: str) -> str:
    """封面 → coverend → 目录页 → 正文章节。"""
    chunks: list[str] = []
    for p in files:
        text = p.read_text(encoding="utf-8").strip()
        if p.name == "00-cover.md":
            chunks.append(text)
            chunks.append(COVER_END)
            chunks.append(toc_md)
        else:
            chunks.append(text)
    merged = "\n\n".join(chunks) + "\n"
    # 图片路径统一为相对 DESIGN/src 的写法（md2docx 会再按多根回退解析）
    merged = re.sub(r"\]\((?:\.\./)?models/", "](models/", merged)
    return merged


def inspect_merged(md: str) -> dict:
    """合并稿自检：图片引用/缺失、章节标题、表格数。"""
    img_re = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)")
    images = img_re.findall(md)
    missing = []
    for alt, path in images:
        p = Path(path)
        cands = [SECTIONS.parent / path, DESIGN / path, ROOT / path]
        if not any(c.is_file() for c in cands):
            missing.append(path)
    h1 = len(re.findall(r"(?m)^#\s+\S", md))
    h2 = len(re.findall(r"(?m)^##\s+\S", md))
    tables = len(re.findall(r"(?m)^\|\s*[-:]", md))
    return {"images": len(images), "images_missing": missing,
            "h1": h1, "h2": h2, "tables_hint": tables,
            "chars": len(md)}


# --------------------------------------------------------------------------- #
# 图片宽度归一
# --------------------------------------------------------------------------- #
def normalize_images(docx_path: Path, target_cm: float = IMG_WIDTH_CM,
                     max_h_cm: float = IMG_MAX_H_CM) -> dict:
    """把 docx 里所有内联图片宽度归一到 target_cm（受页高约束），等比缩放。

    只改 docx 的显示尺寸（EMU），PNG 字节与 300 dpi 元数据保持原样。
    """
    try:
        from docx import Document
        from docx.shared import Cm
    except Exception as exc:                              # pragma: no cover
        die("缺少 python-docx：%s（pip install python-docx）" % exc)

    doc = Document(str(docx_path))
    # 主文档只列章级目录；标题使用黑色和留白，去掉模板自带的标题横线。
    from docx.shared import RGBColor
    from docx.oxml.ns import qn
    for style_name in ("Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3", "Heading 4"):
        style = doc.styles[style_name]
        style.font.color.rgb = RGBColor(0, 0, 0)
        for border in list(style.element.findall(".//" + qn("w:pBdr"))):
            border.getparent().remove(border)
    title_seen = False
    for paragraph in doc.paragraphs:
        if not title_seen and paragraph.text.strip():
            paragraph.style = doc.styles["Title"]
            title_seen = True
        if paragraph.style.name in ("Title", "Subtitle") or paragraph.style.name.startswith("Heading"):
            for border in list(paragraph._p.findall(".//" + qn("w:pBdr"))):
                border.getparent().remove(border)
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(0, 0, 0)
    widths, heights, clamped = [], [], []
    for shape in doc.inline_shapes:
        try:
            w_emu, h_emu = int(shape.width), int(shape.height)
        except Exception:                                  # noqa: BLE001
            continue
        if not w_emu or not h_emu:
            continue
        ratio = h_emu / w_emu
        w = w_emu / 360000.0                 # EMU → cm，保留 md2docx 已设宽度
        if w > IMG_MAX_CM:
            w = IMG_MAX_CM
        h = w * ratio
        if h > max_h_cm:                     # 竖长图：以页高为上限反算宽度
            h = max_h_cm
            w = h / ratio
            clamped.append((round(w, 1), round(h, 1)))
        shape.width = Cm(w)
        shape.height = Cm(h)
        widths.append(round(w, 2))
        heights.append(round(h, 2))
    # md2docx 的 core_properties.keywords 硬编码为 SRS/Assignment 1，这里改成 Part II
    try:
        cp = doc.core_properties
        cp.keywords = KEYWORDS
        cp.category = "Part II Design"
        cp.subject = SUBJECT
        cp.comments = "Part II: Design · 由 tools/build_design.py 构建"
    except Exception:                                  # noqa: BLE001
        pass
    doc.save(str(docx_path))
    in_band = [w for w in widths if IMG_MIN_CM <= w <= IMG_MAX_CM]
    return {"count": len(widths),
            "width_min": min(widths) if widths else None,
            "width_max": max(widths) if widths else None,
            "in_band": len(in_band),
            "clamped": clamped}


# --------------------------------------------------------------------------- #
# 单次构建
# --------------------------------------------------------------------------- #
def build_once(md: str, tag: str, want_pdf: bool) -> dict:
    BUILD.mkdir(parents=True, exist_ok=True)
    md_path = BUILD / ("design-%s.md" % tag)
    docx_path = BUILD / ("LeaseGuard-Design-%s.docx" % tag)
    pdfsrc = BUILD / ("LeaseGuard-Design-%s.pdfsrc.docx" % tag)
    rep_json = BUILD / ("report-%s.json" % tag)
    pdf_path = BUILD / ("LeaseGuard-Design-%s.pdfsrc.pdf" % tag)

    md_path.write_text(md, encoding="utf-8")
    cmd = [sys.executable, ROOT / "tools" / "md2docx.py", md_path,
           "-o", docx_path,
           "--src-root", SECTIONS.parent,
           "--report-json", rep_json,
           "--title", TITLE, "--author", AUTHOR, "--subject", SUBJECT,
           "--header-left", HEADER_LEFT, "--header-right", HEADER_RIGHT,
           "--pdf-font-map", "auto", "--strict-images",
           "--body-align", "left", "--image-width", str(IMG_WIDTH_CM)]
    if want_pdf:
        cmd += ["--pdf-out", pdfsrc]
    t0 = time.time()
    r = run(cmd, timeout=900)
    if r.returncode != 0:
        log(r.stdout[-2000:])
        log(r.stderr[-3000:])
        die("md2docx 构建失败（tag=%s，退出码 %d）" % (tag, r.returncode), 3)
    for line in (r.stdout + r.stderr).split("\n"):
        if "[WARN]" in line:
            log("  md2docx %s" % line.strip())
    md2docx_s = time.time() - t0

    stats = normalize_images(docx_path)
    if want_pdf:
        stats = normalize_images(pdfsrc)

    pages = None
    if want_pdf:
        pdf_path.unlink(missing_ok=True)
        t1 = time.time()
        p = convert_docx_to_pdf(pdfsrc, BUILD)
        if p.returncode != 0 or not pdf_path.exists():
            log(p.stdout[-1500:])
            log(p.stderr[-1500:])
            die("LibreOffice 转 PDF 失败（tag=%s）；可用 --skip-pdf 先出 DOCX" % tag, 3)
        pdf_s = time.time() - t1
        pages = pdf_pages(pdf_path)
    else:
        pdf_s = 0.0

    report = {}
    if rep_json.is_file():
        try:
            report = json.loads(rep_json.read_text(encoding="utf-8"))
        except Exception:                                  # noqa: BLE001
            report = {}
    return {"tag": tag, "md": md_path, "docx": docx_path,
            "pdf": pdf_path if want_pdf else None, "pages": pages,
            "report": report, "img": stats,
            "t_md2docx": md2docx_s, "t_pdf": pdf_s}


def pdf_pages(pdf: Path) -> int | None:
    pdfinfo = shutil.which("pdfinfo")
    r = run([pdfinfo, str(pdf)], timeout=120) if pdfinfo else None
    if r is not None and r.returncode == 0:
        m = re.search(r"(?m)^Pages:\s*(\d+)", r.stdout)
        return int(m.group(1)) if m else None
    try:
        import fitz
        with fitz.open(pdf) as doc:
            return doc.page_count
    except Exception:
        return None



def pdf_chars(pdf: Path) -> int:
    """非空白字符数（用于页数体检：判断是排版问题还是内容体积问题）。"""
    pdftotext = shutil.which("pdftotext")
    r = run([pdftotext, "-layout", str(pdf), "-"], timeout=180) if pdftotext else None
    if r is not None and r.returncode == 0:
        return len(re.sub(r"\s", "", r.stdout))
    try:
        import fitz
        with fitz.open(pdf) as doc:
            text = "".join(page.get_text("text") for page in doc)
        return len(re.sub(r"\s", "", text))
    except Exception:
        return 0


def page_diagnosis(pdf: Path | None, pages: int | None) -> dict:
    """记录实际页数与内容密度，不设内部页数上限。"""
    out = {"pages": pages, "chars": 0,
           "density": None, "over": None, "srs_pages": None,
           "srs_density": None, "ratio": None, "implied_pages": None}
    if not pdf or not pages:
        return out
    chars = pdf_chars(pdf)
    out["chars"] = chars
    out["density"] = round(chars / pages) if pages else None
    if SRS_PDF_HINT.is_file():
        srs_pages = pdf_pages(SRS_PDF_HINT)
        srs_chars = pdf_chars(SRS_PDF_HINT)
        if srs_pages and srs_chars:
            out["srs_pages"] = srs_pages
            out["srs_density"] = round(srs_chars / srs_pages)
            out["ratio"] = round(chars / srs_chars, 2)
            out["implied_pages"] = round(chars / (srs_chars / srs_pages))
    return out


def index_pages(pdf: Path, md_path: Path, tag: str) -> dict[str, int]:
    """用 md2docx 的 --index-pdf 模式取「标题 → 物理页码」。"""
    out_json = BUILD / ("pages-%s.json" % tag)
    out_json.unlink(missing_ok=True)
    r = run([sys.executable, ROOT / "tools" / "md2docx.py", md_path,
             "--index-pdf", pdf, "--index-level", "2",
             "--pages-json", out_json, "--quiet"], timeout=300)
    if r.returncode != 0 or not out_json.is_file():
        log(r.stdout[-800:])
        log(r.stderr[-1200:])
        die("目录页码索引失败（--index-pdf）；可用 --skip-pdf 或 --no-toc-index", 3)
    data = json.loads(out_json.read_text(encoding="utf-8"))
    mapping: dict[str, int] = {}
    for item in data.get("headings_outline") or []:
        title = strip_inline(item.get("text") or "")
        page = item.get("page")
        if title and page and title not in mapping:
            mapping[title] = int(page)
    return {"map": mapping, "pages": data.get("pages"),
            "unlocated": data.get("unlocated") or []}


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def write_report(paths: dict, args, t0: float) -> None:
    report_path = paths.get('report_path') or REPORT_PATH
    final = paths["final"]
    idx = paths.get("index") or {}
    md_stats = paths.get("md_stats") or {}
    img = final.get("img") or {}
    rep = final.get("report") or {}
    elapsed = time.time() - t0

    lines = [
        "# Part II 构建报告（build_design.py）", "",
        "> 自动生成，请勿手改。复现：`python3 tools/build_design.py`", "",
        "| 项 | 值 |", "|---|---|",
        "| 生成时间 | %s |" % time.strftime("%Y-%m-%d %H:%M:%S"),
        "| 输出 DOCX | `%s` |" % _rel(final.get("out_docx") or final["docx"]),
        "| 输出 PDF | `%s` |" % (_rel(final.get("out_pdf") or final.get("pdf"))
                                 if final.get("pdf") else "（--skip-pdf 未生成）"),
        "| PDF 页数 | %s |" % (final.get("pages") or "—"),
        "| 构建遍数 | %d（%s） |" % (len(paths["passes"]),
                                    "、".join(p["tag"] for p in paths["passes"])),
        "| 目录条目 | %s |" % (
            "%d 条，命中 %d 条" % (len(paths["headings"]), paths["toc_hit"])),
        "| 图片 | %s |" % (
            "%s/%s 已嵌入%s" % (rep.get("images_embedded", img.get("count", "?")),
                                rep.get("images_total", "?"),
                                "" if not rep.get("images_missing")
                                else "，缺失 %d" % len(rep["images_missing"]))),
        "| 图片宽度 | %s |" % _width_desc(img),
        "| 表格 | %s 个 |" % rep.get("tables", "—"),
        "| 合并稿 | %s 行 / 约 %s 万字 / H1 %s / H2 %s |" % (
            paths.get("md_lines", "—"),
            round(md_stats.get("chars", 0) / 10000.0, 1),
            md_stats.get("h1", "—"), md_stats.get("h2", "—")),
        "| 耗时 | 总计 %.1f s（md2docx %.1f s / PDF %.1f s / 两遍合计） |" % (
            elapsed, final.get("t_md2docx", 0) or 0, final.get("t_pdf", 0) or 0),
        "",
    ]

    diag = paths.get("diag") or {}
    if diag.get("pages"):
        lines += ["## 页数体检", "", "| 指标 | 值 |", "|---|---|",
                  "| 本稿页数 | %d 页 |" % diag["pages"],
                  "| 非空白字符 / 每页密度 | %s / %s 字 |"
                  % (f"{diag['chars']:,}", diag["density"]),
                  "| 对照 SRS v2.0 | %s 页 / %s 字/页（体积 %.2f×） |"
                  % (diag.get("srs_pages") or "—", diag.get("srs_density") or "—",
                     diag.get("ratio") or 0),
                  "| 按 SRS 密度折算页数 | %s 页 |" % (diag.get("implied_pages") or "—"),
                  "",
                  "> 页数仅作规模记录；验收以交付覆盖、内容正确、一致性与可读性为准。", ""]

    if img.get("clamped"):
        lines += ["> ⚠️ 竖长图按页高上限收缩（宽度低于 %g cm 的图）：%s"
                  % (IMG_MIN_CM,
                     "、".join("%g×%g cm" % (w, h) for w, h in img["clamped"])),
                  ""]

    if paths.get("surface_warnings"):
        lines += ["## 需要关注", ""]
        lines += ["- %s" % w for w in paths["surface_warnings"]]
        lines.append("")

    if idx.get("unlocated"):
        lines += ["## 目录未定位标题", ""]
        lines += ["- %s" % strip_inline(u) for u in idx["unlocated"][:12]]
        lines.append("")

    lines += ["## 章节与规模", "", "| 章 | 文件 | 汉字数 |", "|---|---|---|"]
    for name, chars in paths.get("per_file", []):
        lines.append("| %s | `%s` | %s |" % (name[:2], name, chars))
    lines += ["", "## 构建警告（md2docx）", ""]
    warns = (final.get("report") or {}).get("warnings") or []
    lines += (["- %s" % w for w in warns] if warns else ["- 无"])
    lines += ["", "## 复现", "", "```bash",
              "python3 tools/check_design.py            # 先机检",
              "python3 tools/build_design.py            # 两遍目录 + PDF",
              "open %s" % _rel(final["pdf"]) if final.get("pdf") else "",
              "```", ""]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    log("构建报告：%s" % _rel(report_path))


def _rel(p: Path | None) -> str:
    if not p:
        return "—"
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


def _width_desc(img: dict) -> str:
    if not img.get("count"):
        return "—"
    return "%d 张，宽 %.1f–%.1f cm（%d/%d 张落在 %g–%g cm）" % (
        img["count"], img.get("width_min") or 0, img.get("width_max") or 0,
        img.get("in_band", 0), img["count"], IMG_MIN_CM, IMG_MAX_CM)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="租安 LeaseGuard Part II 设计文档构建器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("退出码")[0] if __doc__ else None)
    ap.add_argument("--skip-pdf", action="store_true",
                    help="只生成 DOCX（不做 LibreOffice 转 PDF，不索引目录页码）")
    ap.add_argument("--only-sections", default=None,
                    help="只构建指定章节，逗号分隔（如 01,02 或 01-architecture）")
    ap.add_argument("--no-toc-index", action="store_true",
                    help="不做两遍目录（页码留占位）")
    ap.add_argument("--out-dir", default=None, help="输出目录（默认 DESIGN/deliverables）")
    ap.add_argument("--report", type=Path, help="指定构建报告路径")
    ap.add_argument("--dry-run", action="store_true", help="只合并与自检，不调用 md2docx")
    ap.add_argument("--quiet", action="store_true", help="减少日志")
    args = ap.parse_args(argv)

    global BUILD
    if args.out_dir:
        out_dir = Path(args.out_dir)
    else:
        out_dir = OUT_DIR
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    if args.dry_run:
        BUILD = ROOT / ".local" / "build" / "design-dryrun"

    t0 = time.time()
    files = select_files(args.only_sections)
    headings = collect_headings(files)
    per_file = [(p.name, len(re.findall(r"[\u3400-\u9fff]",
                                        p.read_text(encoding="utf-8"))))
                for p in files]
    log("章节：%d 个｜目录标题（H1）：%d 条" % (len(files), len(headings)))
    for name, chars in per_file:
        if not args.quiet:
            log("  %-24s %6d 汉字" % (name, chars))

    two_pass = not (args.skip_pdf or args.no_toc_index or args.only_sections)
    md1 = merge(files, make_toc(headings, {}))
    md_stats = inspect_merged(md1)
    log("合并稿：%d 字｜图片 %d 处（缺失 %d）｜H1 %d / H2 %d"
        % (md_stats["chars"], md_stats["images"],
           len(md_stats["images_missing"]), md_stats["h1"], md_stats["h2"]))
    if md_stats["images_missing"]:
        die("以下图片路径无法解析：%s" % "、".join(md_stats["images_missing"][:8]))
    if args.dry_run:
        BUILD.mkdir(parents=True, exist_ok=True)
        (BUILD / "design-dryrun.md").write_text(md1, encoding="utf-8")
        log("dry-run 完成：%s（%d 行）"
            % (_rel(BUILD / "design-dryrun.md"), md1.count("\n") + 1))
        return 0

    passes, final, idx = [], None, {}
    surface: list[str] = []
    pages_map: dict[str, int] = {}
    for tag in (["pass1", "pass2"] if two_pass else ["single"]):
        md = merge(files, make_toc(headings, pages_map))
        log("—— %s：构建 DOCX%s" % (tag, " + PDF" if not args.skip_pdf else ""))
        info = build_once(md, tag, want_pdf=not args.skip_pdf)
        passes.append(info)
        final = info
        log("   %s：%s 页｜图片 %s 张（宽 %s–%s cm）｜md2docx %.1fs / pdf %.1fs"
            % (tag, info["pages"] or "—", (info["img"] or {}).get("count"),
               (info["img"] or {}).get("width_min"),
               (info["img"] or {}).get("width_max"),
               info["t_md2docx"], info["t_pdf"]))
        if not two_pass or tag == "pass2":
            break
        # pass1 → 取页码 → 回填
        md_path = info["md"]
        idx = index_pages(info["pdf"], md_path, tag)
        new_map = {}
        for level, title in headings:
            page = idx["map"].get(title)
            if page:
                new_map[title] = page
        hit = len(new_map)
        log("   目录页码：命中 %d/%d 条%s"
            % (hit, len(headings),
               "" if hit == len(headings)
               else "（未定位：%s）" % "、".join(
                   t for _, t in headings if t not in new_map)[:120]))
        if hit < max(1, int(len(headings) * 0.8)):
            log("   WARN 目录命中率偏低（%.0f%%），页码可能不准"
                % (100.0 * hit / max(1, len(headings))))
            surface.append("目录页码命中率仅 %.0f%%（%d/%d），请检查标题是否被"
                           "PDF 换行拆断" % (100.0 * hit / max(1, len(headings)),
                                            hit, len(headings)))
        pages_map = new_map

    # pass2 页码漂移检测（必要时 pass3 收敛）
    toc_hit = len(pages_map)
    if two_pass and final.get("pdf"):
        idx2 = index_pages(final["pdf"], final["md"], final["tag"] + "b")
        drift = [t for t in pages_map
                 if idx2["map"].get(t) and idx2["map"][t] != pages_map[t]]
        if drift:
            log("   页码漂移 %d 条 → 追加 pass3" % len(drift))
            surface.append("目录页码在 pass2 后仍有 %d 条漂移（已用 pass3 收敛）"
                           % len(drift))
            pages_map = {t: idx2["map"].get(t, pages_map[t]) for t in pages_map}
            md = merge(files, make_toc(headings, pages_map))
            info = build_once(md, "pass3", want_pdf=True)
            passes.append(info)
            final = info
            idx2 = index_pages(final["pdf"], final["md"], "pass3b")
            drift = [t for t in pages_map
                     if idx2["map"].get(t) and idx2["map"][t] != pages_map[t]]
            if drift:
                surface.append("pass3 后仍有 %d 条页码漂移（TOC 行数与正文页数相互影响，"
                               "建议人工核对目录）" % len(drift))
        toc_hit = sum(1 for t in pages_map if t)

    # 汇总告警
    rep = final.get("report") or {}
    if rep.get("images_missing"):
        surface.append("有 %d 张图片未嵌入：%s"
                       % (len(rep["images_missing"]),
                          "、".join(str(x.get("path")) for x in rep["images_missing"][:5])))
    img = final.get("img") or {}
    if img.get("count") and img.get("in_band", 0) < img["count"]:
        out = img["count"] - img.get("in_band", 0)
        surface.append("%d 张图片宽度不在 %g–%g cm 区间（%s）"
                       % (out, IMG_MIN_CM, IMG_MAX_CM,
                          "竖长图受页高约束" if img.get("clamped") else "见报告")) 
    diag = page_diagnosis(final.get("pdf"), final.get("pages"))
    if not final.get("pages"):
        surface.append("未生成 PDF（--skip-pdf），目录页码为占位符")

    # 输出
    out_dir.mkdir(parents=True, exist_ok=True)
    out_docx = out_dir / (OUT_BASENAME + ".docx")
    shutil.copyfile(final["docx"], out_docx)
    out_pdf = None
    if final.get("pdf"):
        out_pdf = out_dir / (OUT_BASENAME + ".pdf")
        shutil.copyfile(final["pdf"], out_pdf)
    final["out_docx"], final["out_pdf"] = out_docx, out_pdf
    log("输出：%s" % _rel(out_docx))
    if out_pdf:
        log("输出：%s（%s 页）" % (_rel(out_pdf), final.get("pages")))

    full_build = (not args.only_sections and not args.skip_pdf
                  and out_dir == OUT_DIR)
    default_report = REPORT_PATH if full_build else BUILD / "build-report-debug.md"
    report_path = ROOT / (args.report or default_report)
    surface = list(dict.fromkeys(surface))
    files_info = dict(final)
    write_report({"final": files_info, "passes": passes,
                  "headings": headings, "toc_hit": toc_hit,
                  "index": idx, "md_stats": md_stats, "diag": diag,
                  "report_path": report_path,
                  "md_lines": md1.count("\n") + 1,
                  "per_file": per_file,
                  "surface_warnings": surface}, args, t0)

    if surface:
        log("需要关注 %d 项：" % len(surface))
        for w in surface:
            log("  - %s" % w)
    log("完成，用时 %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
