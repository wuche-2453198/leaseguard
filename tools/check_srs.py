#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_srs.py —— 租安 LeaseGuard SRS 结构自检

检查项（依据 Assignment 1 原文；不把内部篇幅预算当作课程要求）：
  1. 11 个规定章节是否存在（1 目录 … 11 AI 工具反思）
  2. 用例简述 ≥ 16（5.3 节内出现的 UC-xx 编号去重数）
  3. 详细用例规格 ≥ 5（5.4 节下 `### 5.4.x` 条目数）
  4. 活动图 / 业务流程图引用 ≥ 4（第 5 章图片题注或文件名匹配 活动/流程/BPMN）
  5. 术语表 ≥ 10 行
  6. 原型图 ≥ 4 张（第 8 章图片引用去重数）
  7. 至少 1 本领域书或 2 篇文章，各有 30–60 words 注释
  8. AI 反思覆盖 6 行关键词（Tool chain / Cost / Pros / Cons / Verification /
     Enhancement / Artifacts 或中文对应）
  9. 所有 Markdown 引用的图片文件是否真实存在（相对 SRS/src、SRS/、项目根多根回退）
  10. 附加 WARN：前置部件、TODO / [待核实] 数量、puml 是否已渲染 png、空文件等

用法：
  python3 tools/check_srs.py                    # 检查 SRS/src/**
  python3 tools/check_srs.py --tolerant         # 并行开发期：缺 ≤3 章降级为 WARN
  python3 tools/check_srs.py --merged SRS/build/srs.md
  python3 tools/check_srs.py --json SRS/build/check.json --quiet

退出码：0 = 无 FAIL（允许 WARN）；1 = 存在 FAIL；2 = 运行环境/路径错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

H_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")
IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)")
UC_RE = re.compile(r"\bUC-\s?(\d{2})\b", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
LIST_ITEM_RE = re.compile(r"^\s*(?:\d+[.、)]|[-*+])\s+\S")

CHAPTERS = [
    (1, "目录 Table of Contents", [r"\b1\b", r"目录", r"table of contents"]),
    (2, "引言 Introduction", [r"\b2\b", r"引言", r"introduction"]),
    (3, "战略分析 Strategic Analysis", [r"\b3\b", r"战略", r"strategic"]),
    (4, "路线图 Roadmap", [r"\b4\b", r"路线图", r"roadmap"]),
    (5, "用例与业务流程建模 Use Case", [r"\b5\b", r"用例", r"use case"]),
    (6, "术语表 Glossary", [r"\b6\b", r"术语", r"glossary"]),
    (7, "补充规约 Supplementary Specification", [r"\b7\b", r"补充规约", r"supplementary"]),
    (8, "UI 原型 UI Mockups", [r"\b8\b", r"原型", r"mockup", r"\bui\b"]),
    (9, "参考文献 References", [r"\b9\b", r"参考文献", r"references"]),
    (10, "团队贡献 Team Contributions", [r"\b10\b", r"团队", r"contribution"]),
    (11, "AI 工具反思 AI Tools Reflection", [r"\b11\b", r"\bAI\b", r"反思", r"reflection"]),
]

AI_KEYWORDS = [
    ("Tool chain / 工具链", r"tool\s*chain|工具链|工具集"),
    ("Cost / 成本", r"\bcost\b|成本|费用|计费|花费"),
    ("Pros / 优点", r"\bpros?\b|优点|优势|长处"),
    ("Cons / 缺点", r"\bcons?\b|缺点|局限|不足|劣势"),
    ("Verification / 验证", r"verification|验证|核验"),
    ("Enhancement / 增强修正", r"enhancement|增强|修正|改进|人工改动"),
    ("Artifacts / 工件", r"artifact|工件|产物|交付物"),
    ("AI tools reflection 段落", r"ai\s*tools?\s*reflection|ai\s*反思|人工智能工具"),
]

RESULT_ORDER = {"PASS": 0, "WARN": 1, "FAIL": 2}


class Checker:
    def __init__(self, args):
        self.args = args
        self.root = Path(args.root).resolve()
        self.srs_root = (Path(args.srs_root).resolve()
                         if args.srs_root else self.root / "SRS")
        self.tolerant = args.tolerant
        self.results = []
        self.scanned = []
        self.lines = []          # [(file, lineno, text)]
        self.files = []          # [Path]

    # ------------------------------------------------------------------ #
    # 记录
    # ------------------------------------------------------------------ #
    def add(self, status, name, detail="", hint=""):
        self.results.append({"status": status, "name": name,
                             "detail": detail, "hint": hint})

    def ok(self, name, detail=""):
        self.add("PASS", name, detail)

    def warn(self, name, detail="", hint=""):
        self.add("WARN", name, detail, hint)

    def fail(self, name, detail="", hint=""):
        self.add("FAIL", name, detail, hint)

    # ------------------------------------------------------------------ #
    # 读取
    # ------------------------------------------------------------------ #
    def load(self):
        if self.args.merged:
            md = Path(self.args.merged)
            if not md.is_file():
                raise SystemExit("[FATAL] --merged 指定的文件不存在：%s" % md)
            self.files = [md]
            text = md.read_text(encoding="utf-8", errors="replace")
            for i, line in enumerate(text.split("\n"), 1):
                self.lines.append((md, i, line))
            self.scanned = [str(md)]
            return

        sections = self.srs_root / "src" / "sections"
        appendices = self.srs_root / "src" / "appendices"
        files = []
        for d in (sections, appendices):
            if d.is_dir():
                files.extend(sorted(p for p in d.glob("*.md") if p.is_file()))
        if not files:
            raise SystemExit(
                "[FATAL] 没有找到任何 Markdown：%s 或 %s\n"
                "        请确认 SRS 路径（可用 --srs-root 指定）" % (sections, appendices))
        self.files = files
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            if not text.strip():
                self.warn("空章节文件", str(f.relative_to(self.root)))
            for i, line in enumerate(text.split("\n"), 1):
                self.lines.append((f, i, line))
            self.scanned.append(str(f))

    # ------------------------------------------------------------------ #
    # 工具函数
    # ------------------------------------------------------------------ #
    def heading(self, rec):
        m = H_RE.match(rec[2].strip())
        if m:
            return len(m.group(1)), m.group(2).strip()
        return None

    def find_region(self, predicate, start=0):
        """找到满足 predicate(level, title) 的标题，返回其区域 [start, end)。"""
        for i in range(start, len(self.lines)):
            h = self.heading(self.lines[i])
            if h and predicate(h[0], h[1]):
                level = h[0]
                j = i + 1
                while j < len(self.lines):
                    h2 = self.heading(self.lines[j])
                    if h2 and h2[0] <= level:
                        break
                    j += 1
                return i, j
        return None

    def region_text(self, region):
        if region is None:
            return ""
        return "\n".join(rec[2] for rec in self.lines[region[0]:region[1]])

    def region_lines(self, region):
        if region is None:
            return []
        return [rec[2] for rec in self.lines[region[0]:region[1]]]

    @staticmethod
    def strip_fences(lines):
        out, in_fence = [], False
        for line in lines:
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if not in_fence:
                out.append(line)
        return out

    @staticmethod
    def count_table_body_rows(lines):
        total, i = 0, 0
        while i < len(lines):
            if lines[i].strip().startswith("|"):
                block, j = [], i
                while j < len(lines) and lines[j].strip().startswith("|"):
                    block.append(lines[j])
                    j += 1
                has_sep = len(block) >= 2 and TABLE_SEP_RE.match(block[1])
                total += max(0, len(block) - (2 if has_sep else 1))
                i = j
            else:
                i += 1
        return total

    def chapter_region(self, num):
        """按 H1 编号找章区域；找不到则按关键词找任意层级标题。"""
        def num_pred(level, title):
            if level != 1:
                return False
            m = re.match(r"^(\d+)\s", title)
            return bool(m) and int(m.group(1)) == num

        region = self.find_region(num_pred)
        if region is not None:
            return region
        # 容错：编号写法不同（如 "第 2 章 引言"）或层级写错
        pats = [p for n, _, ps in CHAPTERS if n == num for p in ps]
        def kw_pred(level, title):
            return any(re.search(p, title, re.IGNORECASE) for p in pats)
        return self.find_region(kw_pred)

    def image_refs(self, region=None):
        lines = self.region_lines(region) if region else [r[2] for r in self.lines]
        out = []
        for idx, line in enumerate(lines):
            for m in IMG_RE.finditer(line):
                alt = m.group(1).strip()
                path = m.group(2).strip()
                out.append((alt, path, idx))
        return out

    def resolve_image(self, raw):
        raw = raw.strip().strip("<>")
        p = Path(raw)
        if p.is_absolute():
            return p if p.exists() else None
        src = self.srs_root / "src"
        for cand in (src / raw, self.srs_root / raw, self.root / raw,
                     (src / raw).resolve()):
            try:
                if cand.exists() and cand.is_file():
                    return cand
            except OSError:
                continue
        return None

    # ------------------------------------------------------------------ #
    # 各项检查
    # ------------------------------------------------------------------ #
    def check_chapters(self):
        headings = []
        for i, rec in enumerate(self.lines):
            h = self.heading(rec)
            if h:
                headings.append((i, h[0], h[1], rec[0], rec[1]))

        found, missing, wrong_level = {}, [], []
        for num, label, patterns in CHAPTERS:
            hit = None
            for i, level, title, f, lineno in headings:
                m = re.match(r"^(\d+)\s", title)
                if level == 1 and m and int(m.group(1)) == num:
                    hit = (level, title, f, lineno)
                    break
            if hit is None:
                for i, level, title, f, lineno in headings:
                    if any(re.search(p, title, re.IGNORECASE) for p in patterns):
                        hit = (level, title, f, lineno)
                        break
                if hit and hit[0] != 1:
                    wrong_level.append((label, hit[1]))
            if hit:
                found[num] = hit
            else:
                missing.append(label)

        if not missing and not wrong_level:
            self.ok("11 个规定章节", "1–11 章标题齐全（H1）")
        elif not missing and wrong_level:
            self.warn("11 个规定章节",
                      "章节齐全，但 %d 个标题不是 H1：%s" % (
                          len(wrong_level),
                          "；".join("%s→%s" % (a, b) for a, b in wrong_level)),
                      "请把章标题改为一级标题 `# N 标题`")
        else:
            detail = "缺少 %d 章：%s" % (len(missing), "、".join(missing))
            if self.tolerant and len(missing) <= 3:
                self.warn("11 个规定章节（并行开发期容忍）", detail,
                          "定稿前必须补齐；去掉 --tolerant 会判 FAIL")
            else:
                self.fail("11 个规定章节", detail,
                          "每个章节文件应以 `# N 中文 English` 开头")

        # 前置部件（非 11 章硬性，但影响成稿）
        expected_prefix = ["00-cover.md", "00-preface.md", "01-toc.md"]
        sections_dir = self.srs_root / "src" / "sections"
        if not self.args.merged and sections_dir.is_dir():
            present = {p.name for p in sections_dir.glob("*.md")}
            miss = [n for n in expected_prefix if n not in present]
            if miss:
                self.warn("前置部件 00-cover/00-preface/01-toc",
                          "缺少：%s" % "、".join(miss))
            else:
                self.ok("前置部件 00-cover/00-preface/01-toc",
                        "3 个前置文件齐全")
        return found

    def check_use_case_summary(self):
        ch5 = self.chapter_region(5)
        if ch5 is None:
            self.warn("用例简述 ≥16", "未找到第 5 章，跳过")
            return
        region = self.find_region(
            lambda lvl, title: lvl == 2 and re.match(r"^5\.3\b", title),
            start=ch5[0])
        scan_region = region or ch5
        text = self.region_text(scan_region)
        ucs = sorted({m.group(1) for m in UC_RE.finditer(text)})
        n = len(ucs)
        where = "5.3 节" if region else "第 5 章"
        detail = "%d 个 UC 编号（%s）：%s" % (
            n, where, ", ".join("UC-" + u for u in ucs) if ucs else "无")
        if n >= 16:
            self.ok("用例简述 ≥16", detail)
        else:
            self.fail("用例简述 ≥16", detail,
                      "5.3 节应为全部 16 个用例各写 2–4 行简述")

    def check_use_case_specs(self):
        ch5 = self.chapter_region(5)
        if ch5 is None:
            self.warn("详细用例规格 ≥5", "未找到第 5 章，跳过")
            return
        lines = self.region_lines(ch5)
        nums = []
        for line in lines:
            m = re.match(r"^(#{3,4})\s+5\.4\.(\d+)", line.strip())
            if m:
                nums.append(int(m.group(2)))
        n = len(set(nums))
        if n >= 5:
            self.ok("详细用例规格 ≥5", "5.4 节下共 %d 条（要求 ≥5 个）" % n)
        else:
            self.fail("详细用例规格 ≥5", "5.4 节下仅 %d 条" % n,
                      "以 `### 5.4.x UC-xx 用例名` 开头，至少 5 条")

    def check_activity_diagrams(self):
        ch5 = self.chapter_region(5)
        if ch5 is None:
            self.warn("活动图/流程图 ≥4", "未找到第 5 章，跳过")
            return
        refs = []
        for alt, path, _ in self.image_refs(ch5):
            blob = ("%s %s" % (alt, path)).lower()
            hay = "%s %s" % (alt, path)
            if ("活动" in hay or "流程" in hay or "bpmn" in hay.lower()
                    or re.search(r"activity|process|flow", blob)):
                refs.append(path)
        n = len(set(refs))
        # 附：models/puml 下已存在的活动图源文件数（信息）
        puml_activity = 0
        puml_dir = self.srs_root / "models" / "puml"
        if puml_dir.is_dir():
            puml_activity = len([p for p in puml_dir.glob("*.puml")
                                 if re.search(r"activity|flow|bpmn|process", p.name,
                                              re.IGNORECASE)])
        if n >= 4:
            self.ok("活动图/流程图 ≥4", "第 5 章引用 %d 张（puml 中疑似活动图 %d 个）"
                    % (n, puml_activity))
        else:
            self.fail("活动图/流程图 ≥4",
                      "第 5 章仅识别到 %d 张活动/流程/BPMN 图" % n,
                      "题注写「图 5-x …活动图/流程图/BPMN」，或文件名含 activity/flow/bpmn")

    def check_glossary(self):
        ch6 = self.chapter_region(6)
        if ch6 is None:
            self.warn("术语表 ≥10 行", "未找到第 6 章，跳过")
            return
        lines = self.strip_fences(self.region_lines(ch6))
        rows = self.count_table_body_rows(lines)
        if rows >= 10:
            self.ok("术语表 ≥10 行", "表格表体 %d 行（作业下限 10）" % rows)
        else:
            self.fail("术语表 ≥10 行", "表体仅 %d 行" % rows,
                      "用 Markdown 表格列出 中文 | English | 定义 | 关联规则")

    def check_mockups(self):
        ch8 = self.chapter_region(8)
        if ch8 is None:
            self.warn("原型图 ≥4", "未找到第 8 章，跳过")
            return
        refs = self.image_refs(ch8)
        paths = {p for _, p, _ in refs}
        if len(paths) < 4:
            # 兜底：全文里 mockups/ 目录的图片
            paths = {p for _, p, _ in self.image_refs()
                     if "mockup" in p.lower()}
        n = len(paths)
        if n >= 4:
            self.ok("原型图 ≥4", "第 8 章引用 %d 张不同原型图" % n)
        else:
            self.fail("原型图 ≥4", "仅 %d 张" % n,
                      "用 tools/render_html.sh 导出 mockups/png 后插入第 8 章")

    def check_references(self):
        ch9 = self.chapter_region(9)
        if ch9 is None:
            self.warn("参考文献 ≥2 且含注释", "未找到第 9 章，跳过")
            return
        text = self.region_text(ch9)
        records = re.findall(r'(?ms)^\*\*(R\d+)\. (.*?)(?=^\*\*R\d+\.|\Z)', text)
        articles = sum(bool(re.search(r'arXiv:|PROFES|\[J\]', body)) for _, body in records)
        books = sum('[M]' in body for _, body in records)
        bad, lengths = [], []
        for ident, body in records:
            annotation = re.search(r'注释：([^\n]+)', body)
            n = len(re.findall(r"[A-Za-z0-9]+(?:[’'-][A-Za-z0-9]+)*", annotation.group(1))) if annotation else 0
            lengths.append(f'{ident}={n}')
            if not 30 <= n <= 60:
                bad.append(f'{ident}={n}')
        if not (books >= 1 or articles >= 2):
            self.fail('参考文献类型与数量', f'领域书候选 {books}、文章 {articles}；需人工确认书籍领域相关性')
        else:
            self.ok('参考文献类型与数量', f'书籍候选 {books}、文章 {articles}；法规另外保留')
        if not records or bad:
            self.fail('每条参考注释 30–60 words', '；'.join(bad) or '无参考条目')
        else:
            self.ok('每条参考注释 30–60 words', '；'.join(lengths)+'（仅计注释英文词）')

    def check_requirement_coverage(self):
        ch2=self.region_text(self.chapter_region(2))
        chinese=len(re.findall(r'[\u4e00-\u9fff]', ch2))
        if chinese:
            self.warn('引言 400–800 words 的语言口径',
                      f'中文含标题 {chinese} 汉字；不能直接宣称等同英文词数，提交前确认课程中文计数口径')
        else:
            n=len(re.findall(r"[A-Za-z0-9]+(?:[’'-][A-Za-z0-9]+)*",ch2))
            (self.ok if 400<=n<=800 else self.fail)('引言 400–800 words',f'{n} words')
        ch7=self.region_text(self.chapter_region(7))
        groups=[('可用性',r'NFR-U-'),('安全',r'NFR-S-'),('可维护性',r'NFR-M-'),
                ('性能',r'NFR-P-'),('可靠性',r'NFR-R-'),('准确性',r'NFR-A-01'),
                ('延迟成本',r'NFR-A-0[678]'),('自主性',r'NFR-A-09'),('隐私',r'NFR-PR-')]
        missing=[label for label,pat in groups if not re.search(pat,ch7)]
        (self.fail if missing else self.ok)('常规与 AI 非功能类别', '缺少：'+ '、'.join(missing) if missing else '五类常规属性与四项 AI 专项均有需求')
        ch5=self.region_text(self.chapter_region(5))
        if all(s in ch5 for s in ('输入','允许工具','自动创建内部任务','无需先确认','导出','自行提交')):
            self.ok('Agent 输入工具与人工交接', '交接、复核、采纳和导出边界已分别说明；仍需人工检查图与截图')
        else:
            self.fail('Agent 输入工具与人工交接', '缺少输入、工具或确认边界说明')

    def check_ai_reflection(self):
        ch11 = self.chapter_region(11)
        if ch11 is None:
            self.warn("AI 反思 6 行关键词", "未找到第 11 章，跳过")
            return
        text = self.region_text(ch11)
        missing = [label for label, pat in AI_KEYWORDS
                   if not re.search(pat, text, re.IGNORECASE)]
        found_n = len(AI_KEYWORDS) - len(missing)
        detail = "命中 %d/%d 组关键词" % (found_n, len(AI_KEYWORDS))
        if not missing:
            self.ok("AI 反思 6 行关键词", detail)
        elif len(missing) <= 2:
            self.warn("AI 反思 6 行关键词",
                      detail + "：缺少 " + "、".join(missing),
                      "Tool chain / Cost / Pros / Cons / Verification / "
                      "Enhancement / Artifacts 建议逐项成表")
        else:
            self.fail("AI 反思 6 行关键词",
                      detail + "：缺少 " + "、".join(missing),
                      "按 AI Tools Policy 覆盖 6 行（Tool chain、Cost、"
                      "Pros-cons、Verification、Enhancement、Artifacts）")

    def check_images_exist(self):
        missing = []
        total = 0
        for f, lineno, line in self.lines:
            for m in IMG_RE.finditer(line):
                total += 1
                raw = m.group(2).strip()
                if self.resolve_image(raw) is None:
                    try:
                        rel = f.relative_to(self.root)
                    except ValueError:
                        rel = f
                    missing.append((str(rel), lineno, raw))
        if missing:
            detail = "共 %d 处引用，%d 处文件不存在" % (total, len(missing))
            self.fail("图片文件是否都存在", detail,
                      "示例：" + "；".join("%s:%s→%s" % (f, n, p)
                                         for f, n, p in missing[:3]))
            self.image_missing = missing
        else:
            self.ok("图片文件是否都存在", "共 %d 处图片引用，全部命中" % total)
            self.image_missing = []

    def check_extras(self):
        # puml 是否已渲染 png
        puml_dir = self.srs_root / "models" / "puml"
        png_dir = self.srs_root / "models" / "png"
        if puml_dir.is_dir():
            pumls = sorted(puml_dir.glob("*.puml"))
            if pumls:
                not_rendered = [p.stem for p in pumls
                                if not (png_dir / (p.stem + ".png")).is_file()]
                if not_rendered:
                    self.warn("PlantUML 是否已渲染",
                              "%d/%d 个 .puml 还没有对应 png：%s" % (
                                  len(not_rendered), len(pumls),
                                  "、".join(not_rendered[:5])),
                              "运行 tools/render_puml.sh")
                else:
                    self.ok("PlantUML 是否已渲染",
                            "%d 个 .puml 均有对应 png" % len(pumls))

        text = "\n".join(r[2] for r in self.lines)
        todo = len(re.findall(r"TODO|FIXME|TBD|待补|待写", text))
        if todo:
            self.warn("TODO/FIXME 残留", "%d 处" % todo, "定稿前清理")
        else:
            self.ok("TODO/FIXME 残留", "无")

        pending = len(re.findall(r"\[待核实\]", text))
        if pending:
            self.warn("[待核实] 残留", "%d 处，须按实际内容处置" % pending)
        else:
            self.ok("[待核实] 残留", "无；不代表未验证目标已完成")

        # 交叉引用：至少要能解析到章节号
        xrefs = len(re.findall(r"见\s*\d+(?:\.\d+)*\s*节|表\s*\d+-\d+|图\s*\d+-\d+", text))
        if xrefs:
            self.ok("图表/章节交叉引用", "%d 处" % xrefs)
        else:
            self.warn("图表/章节交叉引用", "未发现「见 5.4 节 / 表 7-2 / 图 5-3」形式的引用")

    # ------------------------------------------------------------------ #
    def run(self):
        self.load()
        self.check_chapters()
        self.check_use_case_summary()
        self.check_use_case_specs()
        self.check_activity_diagrams()
        self.check_glossary()
        self.check_mockups()
        self.check_references()
        self.check_requirement_coverage()
        self.check_ai_reflection()
        self.check_images_exist()
        self.check_extras()
        return self.results

    def summary(self):
        counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
        for r in self.results:
            counts[r["status"]] += 1
        worst = "PASS"
        for r in self.results:
            if RESULT_ORDER[r["status"]] > RESULT_ORDER[worst]:
                worst = r["status"]
        return counts, worst


def print_report(checker, quiet=False):
    print("=" * 78)
    print("租安 LeaseGuard SRS 结构检查")
    print("SRS 根目录：%s" % checker.srs_root)
    print("扫描文件：%d 个" % len(checker.scanned))
    for f in checker.scanned:
        try:
            print("  - %s" % Path(f).relative_to(checker.root))
        except ValueError:
            print("  - %s" % f)
    print("-" * 78)
    for r in checker.results:
        print("[%s] %s" % (r["status"], r["name"]))
        if r["detail"]:
            print("       %s" % r["detail"])
        if r["hint"] and r["status"] != "PASS":
            print("       提示：%s" % r["hint"])
    counts, worst = checker.summary()
    print("-" * 78)
    print("汇总：PASS=%d  WARN=%d  FAIL=%d  →  结论：%s" % (
        counts["PASS"], counts["WARN"], counts["FAIL"], worst))
    if worst == "FAIL":
        print("请修复上述 FAIL 项后重新运行：python3 tools/check_srs.py")
    print("=" * 78)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="租安 LeaseGuard SRS 结构自检",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("退出码")[0] if __doc__ else None)
    ap.add_argument("--root", default=None,
                    help="项目根目录（默认：tools/ 的上一级）")
    ap.add_argument("--srs-root", default=None,
                    help="SRS 目录（默认：<root>/SRS）")
    ap.add_argument("--merged", default=None,
                    help="改为检查合并后的 srs.md（不读 src 目录）")
    ap.add_argument("--tolerant", action="store_true",
                    help="并行开发期：缺 ≤3 章降级为 WARN（默认 FAIL）")
    ap.add_argument("--json", default=None, help="把检查结果写入 JSON")
    ap.add_argument("--quiet", action="store_true", help="只输出汇总行")
    args = ap.parse_args(argv)
    if args.root is None:
        args.root = str(Path(__file__).resolve().parent.parent)
    try:
        checker = Checker(args)
        checker.run()
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.stderr.write("[FATAL] 检查失败：%s\n" % exc)
        return 2
    if not args.quiet:
        print_report(checker)
    else:
        counts, worst = checker.summary()
        print("PASS=%d WARN=%d FAIL=%d → %s" % (
            counts["PASS"], counts["WARN"], counts["FAIL"], worst))
        for r in checker.results:
            if r["status"] != "PASS":
                print("[%s] %s %s" % (r["status"], r["name"], r["detail"]))
    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        counts, worst = checker.summary()
        out.write_text(json.dumps({
            "srs_root": str(checker.srs_root),
            "scanned": checker.scanned,
            "results": checker.results,
            "summary": {"pass": counts["PASS"], "warn": counts["WARN"],
                        "fail": counts["FAIL"], "verdict": worst},
            "images_missing": getattr(checker, "image_missing", []),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[check_srs] JSON 已写入：%s" % out)
    counts, worst = checker.summary()
    return 1 if worst == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
