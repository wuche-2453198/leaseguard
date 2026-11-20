#!/usr/bin/env python3
"""构建 Part II 独立《设计模型文件》PDF（D5 第二件）。

来源：DESIGN/src/detail/03-models.md（全量模型章，含 11 张图与叙述）
输出：DESIGN/deliverables/LeaseGuard-Design-Models-v1.0.docx/.pdf
报告：DESIGN/review/models-pack-report.md
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / ".local" / "vendor"
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))
SRC = ROOT / "DESIGN/src/detail/03-models.md"
OUT_DIR = ROOT / "DESIGN" / "deliverables"
BUILD = ROOT / ".local/build/design-models"
REPORT = ROOT / "DESIGN/review/models-pack-report.md"
TITLE = "租安 LeaseGuard 设计模型文件"
AUTHOR = "黄茁宇、彭浩、苏黄罡"

COVER = f"""# {TITLE}

Part II Design · 2026-11-19 修订

课程：System Analysis and Design · 2026–2027 学年第一学期

团队：{AUTHOR}

本文件是主设计文档《LeaseGuard-Design-v1.0》的配套件，收录 **11 张设计模型图**（4 张类图切片、4 张顺序图、3 张状态机）及逐图说明、12 个聚合根、16 条领域不变量、八个工具与领域对象的映射，以及条款定位契约。主文档只展示核心模型；本件保留全量图与叙述，供实现与评审使用。

> 说明：本文件描述的设计以合成数据为例，不含真实合同与个人信息。产品输出仅供参考，不构成法律意见；重大权益事项请咨询执业律师。

<!-- coverend -->

"""

FIG_INDEX = """
## 图索引

在源包的 `DESIGN/models/puml/domain/` 下查找 `.puml` 源图，在 `DESIGN/models/png/domain/` 下查找同名的 `.png` 渲染图。

| 图号 | 名称 | 文件名（去扩展名） |
|---|---|---|
| CLS-01 | 案件与存证链类图 | `CLS-01-case-evidence` |
| CLS-02 | 审查与规则类图 | `CLS-02-review-rule` |
| CLS-03 | 核算与争议材料类图 | `CLS-03-deposit-dispute` |
| CLS-04 | 自治、交接与平台类图 | `CLS-04-autonomy-platform` |
| SEQ-01 | 合同审查顺序图 | `SEQ-01-contract-review` |
| SEQ-02 | 补录入住证据与退租核算顺序图 | `SEQ-02-deposit-reconciliation` |
| SEQ-03 | 争议材料与交接顺序图 | `SEQ-03-dispute-handoff` |
| SEQ-04 | 规则发布回归顺序图 | `SEQ-04-rule-release` |
| STM-01 | Case 状态机 | `STM-01-case` |
| STM-02 | HandoverTask 状态机 | `STM-02-handover-task` |
| STM-03 | RuleVersion 状态机 | `STM-03-rule-version` |
"""


def run(cmd: list[str]) -> None:
    print("[models-pack]", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="构建设计模型文件的 DOCX 与 PDF")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="模型文件输出目录")
    parser.add_argument("--report", type=Path, help="指定模型构建报告路径")
    args = parser.parse_args()
    out_dir = ROOT / args.out_dir
    default_report = REPORT if out_dir == OUT_DIR else BUILD / "models-pack-report.md"
    report_path = ROOT / (args.report or default_report)
    if not SRC.exists():
        print(f"[models-pack] 缺少源文件：{SRC}", file=sys.stderr)
        return 1
    BUILD.mkdir(parents=True, exist_ok=True)

    body = SRC.read_text(encoding="utf-8")
    merged = COVER + body.rstrip() + "\n" + FIG_INDEX
    merged_path = BUILD / "models-pack.md"
    merged_path.write_text(merged, encoding="utf-8")

    docx = BUILD / "LeaseGuard-Design-Models-v1.0.docx"
    run([
        sys.executable, str(ROOT / "tools/md2docx.py"), str(merged_path),
        "-o", str(docx),
        "--src-root", str(ROOT / "DESIGN"),
        "--title", TITLE,
        "--author", AUTHOR,
        "--subject", "Part II Design · 设计模型文件",
        "--header-left", "租安 LeaseGuard · Part II Design Models v1.0",
        "--header-right", "System Analysis and Design · Assignment 2",
        "--body-align", "left",
        "--image-width", "15",
        "--image-max-height", "14",
        "--strict-images",
        "--quiet",
    ])

    pdf = docx.with_suffix(".pdf")
    lo_home = BUILD / "lo-home"
    lo_home.mkdir(parents=True, exist_ok=True)
    from docx import Document
    from docx.oxml.ns import qn
    from docx.shared import Cm, RGBColor

    document = Document(docx)
    document.core_properties.keywords = "LeaseGuard; Part II Design; Design Models; Assignment 2"
    document.core_properties.category = "Part II Design"
    for style_name in ("Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3", "Heading 4"):
        style = document.styles[style_name]
        style.font.color.rgb = RGBColor(0, 0, 0)
        for border in list(style.element.findall(".//" + qn("w:pBdr"))):
            border.getparent().remove(border)
    title = next(paragraph for paragraph in document.paragraphs if paragraph.text.strip())
    title.style = document.styles["Title"]
    for paragraph in document.paragraphs:
        if paragraph.style.name in ("Title", "Subtitle") or paragraph.style.name.startswith("Heading"):
            for border in list(paragraph._p.findall(".//" + qn("w:pBdr"))):
                border.getparent().remove(border)
            for run_text in paragraph.runs:
                run_text.font.color.rgb = RGBColor(0, 0, 0)
    # Mildly reduce the first three class figures so more of their descriptions stay on the figure page.
    for shape in document.inline_shapes:
        picture = next(shape._inline.iter(qn("pic:cNvPr")), None)
        if picture is None or not picture.get("name", "").startswith(("CLS-01-", "CLS-02-", "CLS-03-")):
            continue
        if shape.width > Cm(15):
            shape.height = round(shape.height * Cm(15) / shape.width)
            shape.width = Cm(15)
    document.save(docx)
    print("[models-pack] PDF convert")
    pdf.unlink(missing_ok=True)
    soffice = shutil.which("soffice")
    if not soffice and sys.platform == "win32":
        candidate = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
        if candidate.is_file():
            soffice = str(candidate)
    if soffice:
        render_env = dict(os.environ)
        if sys.platform == "darwin":
            render_env.setdefault("FONTCONFIG_FILE", str(ROOT / "tools/design-fontconfig.conf"))
        subprocess.run([
            soffice, "-env:UserInstallation=" + lo_home.resolve().as_uri(), "--headless", "--convert-to", "pdf",
            "--outdir", str(BUILD), str(docx),
        ], check=True, env=render_env)
    elif sys.platform == "win32":
        powershell = shutil.which("powershell") or shutil.which("pwsh")
        if not powershell:
            raise FileNotFoundError("LibreOffice and PowerShell are unavailable")
        subprocess.run([
            powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(ROOT / "tools/docx_to_pdf.ps1"),
            "-InputPath", str(docx), "-OutputDir", str(BUILD),
        ], check=True)
    else:
        raise FileNotFoundError("LibreOffice is unavailable")
    if not pdf.exists():
        print(f"[models-pack] PDF 未生成：{pdf}", file=sys.stderr)
        return 1
    pages = 0
    try:
        info = subprocess.check_output(["pdfinfo", str(pdf)]).decode("utf-8", "ignore")
        for line in info.splitlines():
            if line.startswith("Pages:"):
                pages = int(line.split()[1])
    except Exception:
        try:
            import fitz
            with fitz.open(pdf) as doc:
                pages = doc.page_count
        except Exception:
            pass
    imgs = len(re.findall(r"!\[[^\]]*\]\([^)]*\)", body))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_docx, out_pdf = out_dir / docx.name, out_dir / pdf.name
    if out_dir.resolve() != BUILD.resolve():
        shutil.copyfile(docx, out_docx)
        shutil.copyfile(pdf, out_pdf)
    report_docx = out_docx.relative_to(ROOT) if out_docx.is_relative_to(ROOT) else out_docx
    report_pdf = out_pdf.relative_to(ROOT) if out_pdf.is_relative_to(ROOT) else out_pdf
    report = f"""# 设计模型文件构建报告

> 自动生成，请勿手改。复现：`python3 tools/build_models_pack.py`

| 项 | 值 |
|---|---|
| 生成时间 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} |
| 源文件 | `DESIGN/src/detail/03-models.md` |
| 输出 DOCX | `{report_docx}` |
| 输出 PDF | `{report_pdf}` |
| PDF 页数 | {pages} |
| 图片 | {imgs} |
| 图索引 | 11 行 |
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(f"[models-pack] 输出：{out_pdf}（{pages} 页，{imgs} 图）")
    print(f"[models-pack] 报告：{report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
