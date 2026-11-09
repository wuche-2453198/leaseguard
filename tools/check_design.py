#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_design.py —— 租安 LeaseGuard Part II（Design）结构机检

检查项（对应 Assignment 2 九项交付物 + `DESIGN/_shared/design-canon.md`）：
   1. 九项交付物齐全（每项对应章节文件存在且非空）
   2. 章节文件齐全、H1 章号与文件号一致（00-summary = 第 0 章）
   3. ADR 14 条，逐条含 Status / Context / Options（≥2）/ Decision / Consequences / Related
   4. CHG 13 条，逐条含 改什么 / 为什么 / 影响 / 追溯（+ 表 4-1 唯一 ID = 13）
   5. OI 15 条，逐条含 问题 / 为何不确定 / Part III 验证方法 / 成功判据 / 决策期限
   6. QAS 10 条，每条有可度量目标
   7. REF 10 条，英文 200–300 words，含 "Influence on design"
   8. 图号：17 个设计图 ID ↔ models/png 文件 ↔ 正文引用/题注 一一对应且编号连续
   9. 表号：按章连续、无跳号；引用命中；表题注不得用设计 ID 替代章序表号
  10. 数字白名单：度量类数字必须已登记；未登记 → WARN（--strict-numbers 升 FAIL）
  11. 试点期降级口径：99.5% / 15 min 出现处必须带降级语境（CHG-13）
  12. A0–A3 与人工交接逐字口径；A3 无执行路径；四类阈值齐全
  13. 新增需求编号登记 7 个（FR-AG-09/10、FR-AC-07/08、FR-EV-07、NFR-M-04/05）
  14. 8 个白名单工具名齐全
  15. 禁用词（TODO/TBD/待定/大概/v1.1/附录 C–H/BR-xx）
  16. 引用 SRS 图表必须带 `SRS` 前缀（本仓自有图表除外）
  17. 每张设计图配 150–250 字叙述（超出 100–420 字 → WARN）

用法：
  python3 tools/check_design.py                        # 检查 DESIGN/src/sections/**
  python3 tools/check_design.py --quiet                # 只输出非 PASS 项
  python3 tools/check_design.py --strict-numbers       # 未登记数字升为 FAIL
  python3 tools/check_design.py --json .local/check-design.json
  python3 tools/check_design.py --report DESIGN/review/check-report.md

退出码：0 = 无 FAIL（允许 WARN）；1 = 存在 FAIL；2 = 环境/路径错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)")
CAP_TABLE_RE = re.compile(r"^表\s*([0-9]+)-([0-9]+)\s")
CAP_TABLE_ID_RE = re.compile(r"^表\s*((?:ADR|C4|EGR|DEP|CLS|SEQ|STM|TOOL|QAS|CHG|OI|INV|REF)-[0-9]+)\s")
REF_TABLE_RE = re.compile(r"表\s*([0-9]+)-([0-9]+)")

# --------------------------------------------------------------------------- #
# 事实底座（全部来自 DESIGN/_shared/design-canon.md，改这里必须同时改 canon）
# --------------------------------------------------------------------------- #

ROOT_DEFAULT = Path(__file__).resolve().parent.parent
SECTIONS_REL = Path("DESIGN") / "src" / "sections"
PNG_REL = Path("DESIGN") / "models" / "png"

# (文件号, 文件名, 章号, 章名关键词)
CHAPTERS = [
    ("00", "00-cover.md", None, "封面"),
    ("00", "00-summary.md", 0, "设计摘要"),
    ("01", "01-architecture.md", 1, "架构与关键决策"),
    ("02", "02-adrs.md", 2, "架构决策记录"),
    ("03", "03-models.md", 3, "设计模型"),
    ("04", "04-requirements.md", 4, "需求精化"),
    ("05", "05-uiux.md", 5, "UI/UX 设计"),
    ("06", "06-open-issues.md", 6, "开放问题与风险"),
    ("07", "07-references.md", 7, "注释参考文献"),
    ("08", "08-ai-reflection.md", 8, "AI 工具反思"),
    ("09", "09-contributions.md", 9, "团队分工与贡献"),
]
SECTION_ORDER = [c[1] for c in CHAPTERS]

# Assignment 2 九项交付物 → 覆盖章节（文件缺失即 FAIL）
DELIVERABLES = [
    ("1 Design Summary", ["00-summary.md"]),
    ("2 Architecture and Key Decisions", ["01-architecture.md", "02-adrs.md"]),
    ("3 Design Models", ["03-models.md"]),
    ("4 Updated Requirements", ["04-requirements.md"]),
    ("5 UI and UX Design", ["05-uiux.md"]),
    ("6 Open Issues and Risks", ["06-open-issues.md"]),
    ("7 AI Tools Reflection", ["08-ai-reflection.md"]),
    ("8 Annotated References", ["07-references.md"]),
    ("9 Team member contributions", ["09-contributions.md"]),
]

# 17 张设计图：ID → 期望文件名词干（下层按 ID 前缀+编号匹配任意子目录）
FIGURES = {
    "C4-01": "系统上下文图（C4 L1）",
    "C4-02": "容器图（C4 L2）",
    "C4-03": "组件图（C4 L3）",
    "C4-04": "动态视图（C4 Dynamic）",
    "EGR-01": "出域数据流图（DFD）",
    "DEP-01": "部署图",
    "CLS-01": "案件与存证链类图",
    "CLS-02": "审查与规则类图",
    "CLS-03": "核算与争议材料类图",
    "CLS-04": "自治、交接与平台类图",
    "SEQ-01": "合同审查用例实现",
    "SEQ-02": "退租押金核算用例实现",
    "SEQ-03": "争议材料与人工交接用例实现",
    "SEQ-04": "规则发布与回归用例实现",
    "STM-01": "Case 状态机",
    "STM-02": "HandoverTask 状态机",
    "STM-03": "RuleVersion 状态机",
}

TOOLS = ["ocr_extract", "clause_extract", "rule_match", "evidence_hash",
         "deposit_calc", "doc_generate", "notice_send", "human_handoff"]

NEW_REQ_IDS = ["FR-AG-09", "FR-AG-10", "FR-AC-07", "FR-AC-08",
               "FR-EV-07", "NFR-M-04", "NFR-M-05"]

DISABLED_WORDS = [
    (r"\bTODO\b", "TODO"),
    (r"\bTBD\b", "TBD"),
    (r"\bFIXME\b", "FIXME"),
    (r"待定", "待定"),
    (r"待补", "待补"),
    (r"待写", "待写"),
    (r"大概", "大概"),
    (r"\bv1\.1\b", "v1.1（旧版本号）"),
    (r"附录\s*[C-H]\b", "附录 C–H（已删除编号）"),
    (r"\bBR-\d", "BR-xx（已删除业务规则编号）"),
]

# A0–A3 与人工交接的逐字口径（canon §5）
CANON_PHRASES = [
    ("A0 定义", "A0 仅建议"),
    ("A1 定义", "A1 确认后执行"),
    ("A2 定义", "A2 授权内自动"),
    ("A3 硬禁用", "A3 永久禁用"),
    ("交接自动创建", "自动创建"),
    ("交接可撤回", "可撤回"),
    ("交接 48 h 接单", "48 h"),
    ("阈值金额", "¥5,000"),
    ("阈值诉讼或仲裁", "诉讼或仲裁"),
    ("阈值用户主动", "用户主动"),
    ("阈值低置信", "低置信"),
]

# 度量类数字白名单（来源：canon §4 + SRS v2-canon §4.7）。键 = (数字, 单位) 或 (数字,)
NUMBER_WHITELIST = {
    # 时长 / 延迟
    ("180", "s"), ("3", "s"), ("1", "s"), ("48", "h"), ("1", "h"), ("4", "h"),
    ("24", "h"), ("10", "h"), ("30", "h"), ("15", "min"), ("30", "min"),
    ("10", "min"), ("200", "ms"), ("48", "小时"),
    # 数据保留
    ("1", "年"), ("3", "年"),
    # 百分比（含贡献比例 31/33/36、WCAG 200% 缩放）
    ("100", "%"), ("95", "%"), ("99.5", "%"), ("90", "%"), ("85", "%"), ("98", "%"),
    ("200", "%"), ("31", "%"), ("33", "%"), ("36", "%"),
    # 金额
    ("300", "¥"), ("0.60", "¥"), ("1.50", "¥"), ("5000", "¥"), ("6200", "¥"),
    # 预算与规模
    ("60", "k token"), ("8", "步"), ("4", "步"),
    # AI 反思中的工时/抽样估算（canon §7 允许以「≈」标注的估计值）
    ("40", "%"), ("10", "%"),
    # 质量指标（两位小数）
    ("0.85", ""), ("0.95", ""), ("0.75", ""), ("0.90", ""), ("0.98", ""),
    ("0.60", ""), ("1.50", ""), ("0.07", ""), ("0.15", ""),
}

RESULT_ORDER = {"PASS": 0, "WARN": 1, "FAIL": 2}


# --------------------------------------------------------------------------- #
def norm_text(s: str) -> str:
    return re.sub(r"\s+", "", s)


def cn_len(s: str) -> int:
    """中文字符数（不含空白与 Markdown 标记）。"""
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"[`*_>#|\-]", "", s)
    return len(re.findall(r"[\u3400-\u9fff]", s))


class Checker:
    def __init__(self, args):
        self.args = args
        self.root = Path(args.root).resolve()
        self.design = self.root / "DESIGN"
        self.sections_dir = (Path(args.sections_dir).resolve()
                             if args.sections_dir else self.root / SECTIONS_REL)
        self.png_dir = self.root / PNG_REL
        self.results = []
        self.text = {}        # 文件名 → 全文
        self.lines = []       # [(文件名, 行号, 行文本)]
        self.missing_files = []

    # ---------------- 记录 ---------------- #
    def add(self, status, name, detail="", hint=""):
        self.results.append({"status": status, "name": name,
                             "detail": detail, "hint": hint})

    def ok(self, name, detail=""):
        self.add("PASS", name, detail)

    def warn(self, name, detail="", hint=""):
        self.add("WARN", name, detail, hint)

    def fail(self, name, detail="", hint=""):
        self.add("FAIL", name, detail, hint)

    # ---------------- 读取 ---------------- #
    def load(self):
        if not self.sections_dir.is_dir():
            sys.stderr.write("[FATAL] 找不到章节目录：%s\n" % self.sections_dir)
            raise SystemExit(2)
        for name in SECTION_ORDER:
            p = self.sections_dir / name
            if not p.is_file():
                self.missing_files.append(name)
                continue
            t = p.read_text(encoding="utf-8", errors="replace")
            self.text[name] = t
            for i, line in enumerate(t.split("\n"), 1):
                self.lines.append((name, i, line))
        if not self.text:
            sys.stderr.write("[FATAL] 章节目录为空：%s\n" % self.sections_dir)
            raise SystemExit(2)

    # ---------------- 工具 ---------------- #
    def all_text(self, names=None) -> str:
        keys = names if names is not None else list(self.text)
        return "\n".join(self.text.get(k, "") for k in keys)

    def where(self, pattern, names=None, limit=6):
        """返回 [(文件, 行号, 摘录)]。"""
        pat = re.compile(pattern)
        out = []
        for f, i, line in self.lines:
            if names is not None and f not in names:
                continue
            if pat.search(line):
                out.append((f, i, line.strip()[:110]))
                if len(out) >= limit:
                    break
        return out

    def fmt_where(self, hits):
        return "；".join("%s:%d" % (f, ln) for f, ln, _ in hits[:6])

    def table_captions(self):
        """只认「紧邻表格之前」的「表 X-Y」题注（段落开头的引用不算题注）。"""
        out = []
        for name in self.text:
            lines = self.text[name].split("\n")
            for i, line in enumerate(lines):
                m = CAP_TABLE_RE.match(line.strip())
                if not m:
                    continue
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and lines[j].strip().startswith("|"):
                    out.append((int(m.group(1)), int(m.group(2)), name,
                                i + 1, line.strip()))
        return out

    def h1(self, name):
        t = self.text.get(name, "")
        for line in t.split("\n"):
            m = re.match(r"^#\s+(.+?)\s*$", line)
            if m:
                return m.group(1).strip()
        return ""

    # ---------------- 1. 九项交付物 ---------------- #
    def check_deliverables(self):
        missing, empty, present = [], [], []
        for label, files in DELIVERABLES:
            lack = [f for f in files
                    if f not in self.text or not self.text.get(f, "").strip()]
            if lack:
                (empty if any(f in self.text for f in lack) else missing).append(
                    "%s（%s）" % (label, "/".join(lack)))
            else:
                present.append(label.split(" ", 1)[0])
        if missing:
            self.fail("九项交付物齐全",
                      "缺 %d 项：%s" % (len(missing), "、".join(missing)),
                      "补齐后用 python3 tools/build_design.py 重建")
        elif empty:
            self.fail("九项交付物齐全",
                      "存在空章节：%s" % "、".join(empty))
        else:
            self.ok("九项交付物齐全",
                    "9/9 项均有对应章节（%s）" % "、".join(present))

    # ---------------- 2. 章节与章号 ---------------- #
    def check_chapters(self):
        if self.missing_files:
            self.fail("章节文件齐全",
                      "缺 %d 个：%s" % (len(self.missing_files),
                                       "、".join(self.missing_files)))
        else:
            self.ok("章节文件齐全", "%d 个章节文件均在位" % len(SECTION_ORDER))

        bad, ok_n = [], 0
        for fid, name, num, kw in CHAPTERS:
            if name not in self.text:
                continue
            title = self.h1(name)
            if not title:
                bad.append("%s 无 H1" % name)
                continue
            if num is None:              # 封面不要求章号
                ok_n += 1
                continue
            m = re.match(r"^(\d+)\s+", title)
            if num == 0:
                if m:
                    bad.append("%s 章号为 %s，应为 0（第 0 章）"
                               % (name, m.group(1)))
                else:
                    ok_n += 1        # 封面式 H1 允许，但目录里会缺少「0」前缀
            elif m and int(m.group(1)) == num:
                ok_n += 1
            else:
                bad.append("%s H1「%s」章号与文件号 %d 不一致"
                           % (name, title[:24], num))
        if bad:
            self.warn("H1 章号与文件号一致",
                      "；".join(bad[:6]),
                      "canon §3：文件号 = 章号；00-summary 建议改为「0 设计摘要」")
        else:
            self.ok("H1 章号与文件号一致", "%d 个章节标题编号正确" % ok_n)

    # ---------------- 3. ADR ---------------- #
    def check_adrs(self):
        t = self.text.get("02-adrs.md", "")
        blocks = re.split(r"(?m)^##\s+2\.\d+\s+(ADR-\d{2})", t)
        ids = blocks[1::2]
        if not ids:
            self.fail("ADR 条数与字段", "未找到 `## 2.x ADR-NN` 小节")
            return
        self._check_id_sequence("ADR", ids, 14)
        problems = []
        for i in range(0, len(blocks) - 1, 2):
            aid, body = blocks[i + 1], blocks[i + 2]
            missing = [k for k in ("Status", "Context", "Options", "Decision",
                                   "Consequences", "Related")
                       if ("**%s**" % k) not in body]
            opts = len(re.findall(r"(?m)^-\s*[A-Z][\)）]", body))
            if missing:
                problems.append("%s 缺 %s" % (aid, "/".join(missing)))
            elif opts < 2:
                problems.append("%s 的 Options 只有 %d 个（需 ≥2）" % (aid, opts))
        if problems:
            self.fail("ADR 必填字段完整",
                      "；".join(problems[:8]),
                      "canon §7.3：每个决策必须 Context→Options→Decision→Consequences→Related")
        else:
            self.ok("ADR 必填字段完整",
                    "%d 条均含 Status/Context/Options(≥2)/Decision/Consequences/Related"
                    % len(ids))
        sixq = len(re.findall(r"\*\*六问自检\*\*", t))
        if sixq < len(ids):
            self.warn("ADR 六问自检", "%d/%d 条含六问自检" % (sixq, len(ids)))
        else:
            self.ok("ADR 六问自检", "%d/%d 条含六问自检" % (sixq, len(ids)))

    def _check_id_sequence(self, prefix, ids, expected):
        """检查 ID 数量与连续性。"""
        nums = sorted({int(x.split("-")[1]) for x in ids if x.startswith(prefix)})
        want = list(range(1, expected + 1))
        if nums == want:
            self.ok("%s 条数与编号连续" % prefix,
                    "%d 条（%s-01…%s-%02d）" % (expected, prefix, prefix, expected))
            return
        gap = sorted(set(want) - set(nums))
        extra = sorted(set(nums) - set(want))
        self.fail("%s 条数与编号连续" % prefix,
                  "期望 %d 条，实际 %d 条；缺 %s；多 %s"
                  % (expected, len(nums), gap or "无", extra or "无"),
                  "canon §3 规定数量，不得增删")

    # ---------------- 4. CHG ---------------- #
    def check_changes(self):
        t = self.text.get("04-requirements.md", "")
        table_ids = sorted(set(re.findall(r"(?m)^\|\s*(CHG-\d{2})\s*\|", t)))
        detail_ids = re.findall(r"(?m)^###\s+(CHG-\d{2})", t)
        ok = True
        if len(table_ids) != 13:
            self.fail("CHG 条数", "表 4-1 唯一 ID %d 条（应为 13）" % len(table_ids))
            ok = False
        if len(detail_ids) != 13:
            self.fail("CHG 逐条说明", "`### CHG-NN` 小节 %d 个（应为 13）"
                      % len(detail_ids))
            ok = False
        if ok:
            self.ok("CHG 条数", "13 条（表 4-1 与逐条说明一致）")
        self._check_id_sequence("CHG", table_ids, 13)

        blocks = re.split(r"(?m)^###\s+(CHG-\d{2})", t)
        need = ["改什么", "为什么", "影响", "追溯"]
        problems = []
        for i in range(0, len(blocks) - 1, 2):
            cid, body = blocks[i + 1], blocks[i + 2]
            miss = [k for k in need if ("**%s**" % k) not in body]
            if miss:
                problems.append("%s 缺 %s" % (cid, "/".join(miss)))
        if problems:
            self.fail("CHG 四要素", "；".join(problems[:8]))
        else:
            self.ok("CHG 四要素", "13 条均含 改什么/为什么/影响/追溯")

        # 表 4-2 追溯矩阵与表 4-1 对齐
        trace = sorted(set(re.findall(r"(?m)^\|\s*(CHG-\d{2})\s*\|",
                                     t.split("表 4-2")[-1] if "表 4-2" in t else "")))
        if trace and trace != table_ids:
            self.warn("CHG 追溯矩阵对齐",
                      "表 4-2 覆盖 %d 条，与表 4-1 不一致" % len(trace))
        elif trace:
            self.ok("CHG 追溯矩阵对齐", "表 4-2 覆盖 13 条，与表 4-1 一一对应")

    # ---------------- 5. OI ---------------- #
    def check_open_issues(self):
        t = self.text.get("06-open-issues.md", "")
        table_ids = sorted(set(re.findall(r"(?m)^\|\s*(OI-\d{2})\s*\|", t)))
        detail = re.findall(r"(?m)^###\s+(OI-\d{2})", t)
        if len(table_ids) == 15 and len(detail) == 15:
            self.ok("OI 条数", "15 条（总览表与逐条说明一致）")
        else:
            self.fail("OI 条数",
                      "总览表 %d 条 / 逐条 %d 条（应为 15/15）"
                      % (len(table_ids), len(detail)))
        self._check_id_sequence("OI", table_ids, 15)

        need = ["问题", "为何不确定", "Part III 验证方法", "成功判据", "决策期限"]
        blocks = re.split(r"(?m)^###\s+(OI-\d{2})", t)
        problems = []
        for i in range(0, len(blocks) - 1, 2):
            oid, body = blocks[i + 1], blocks[i + 2]
            miss = [k for k in need if ("**%s**" % k) not in body]
            if miss:
                problems.append("%s 缺 %s" % (oid, "/".join(miss)))
        if problems:
            self.fail("OI 验证方法与成功判据", "；".join(problems[:8]),
                      "每条 OI 必须能指导 Part III 的实验")
        else:
            self.ok("OI 验证方法与成功判据",
                    "15 条均含 问题/为何不确定/验证方法/成功判据/决策期限")

    # ---------------- 6. QAS ---------------- #
    def check_qas(self):
        t = self.text.get("01-architecture.md", "")
        rows = re.findall(r"(?m)^\|\s*(QAS-\d{2})\s*\|(.*)$", t)
        ids = [r[0] for r in rows]
        if len(ids) != 10:
            self.fail("QAS 条数", "质量属性场景 %d 条（应为 10）" % len(ids))
            return
        self._check_id_sequence("QAS", ids, 10)
        no_measure = []
        for qid, rest in rows:
            cells = [c.strip() for c in rest.split("|")]
            # 列：属性 / 刺激 / 度量 / 战术（rest 以 | 结尾，末尾有空单元）
            metric = cells[2] if len(cells) > 2 else ""
            if not re.search(r"\d|≤|≥", metric):
                no_measure.append(qid)
        if no_measure:
            self.fail("QAS 含可度量目标", "无度量的场景：%s" % "、".join(no_measure))
        else:
            self.ok("QAS 含可度量目标", "10 条均含数值/≤/≥ 度量与架构战术")

    # ---------------- 7. REF ---------------- #
    def check_references(self):
        t = self.text.get("07-references.md", "")
        parts = re.split(r"(?m)^\*\*(REF-\d{2})｜", t)
        ids = parts[1::2]
        if len(ids) != 10:
            self.fail("REF 条数", "%d 条（应为 10）" % len(ids))
            return
        self._check_id_sequence("REF", ids, 10)
        problems, detail = [], []
        for i in range(0, len(parts) - 1, 2):
            rid, body = parts[i + 1], parts[i + 2]
            body = re.split(r"(?m)^##\s", body)[0]
            words = re.findall(r"[A-Za-z][A-Za-z'’\-]*", body)
            n = len(words)
            has_inf = "Influence on design" in body
            detail.append("%s=%d" % (rid, n))
            if not has_inf:
                problems.append("%s 缺 “Influence on design” 段" % rid)
            elif not (200 <= n <= 300):
                problems.append("%s 注释 %d words（目标 200–300）" % (rid, n))
        if problems:
            self.warn("REF 字数 200–300 且含 Influence on design",
                      "%s｜分布：%s" % ("；".join(problems[:6]), " ".join(detail)),
                      "统计口径：英文单词 [A-Za-z][A-Za-z'’-]*；超出 ±10 词建议微调")
        else:
            self.ok("REF 字数 200–300 且含 Influence on design",
                    "10 条均达标（%s）" % " ".join(detail))

    # ---------------- 8. 图号 ↔ PNG ↔ 引用 ---------------- #
    def check_figures(self):
        if not self.png_dir.is_dir():
            self.fail("设计图 PNG 存在", "缺目录 %s" % self.png_dir)
            return
        pngs = sorted(p for p in self.png_dir.rglob("*.png"))
        by_id = {}
        for p in pngs:
            for fid in FIGURES:
                if re.search(re.escape(fid), p.name, re.IGNORECASE):
                    by_id.setdefault(fid, []).append(p)
                    break
        lacking = [f for f in FIGURES if f not in by_id]
        dup = {f: v for f, v in by_id.items() if len(v) > 1}
        if lacking:
            self.fail("设计图 PNG 存在",
                      "缺 %d 张：%s" % (len(lacking), "、".join(lacking)),
                      "先跑 PlantUML 渲染（tools/render_puml.sh）")
        elif dup:
            self.warn("设计图 PNG 存在",
                      "%d 张 PNG 重复匹配同一 ID：%s"
                      % (len(dup), "、".join(dup)))
        else:
            self.ok("设计图 PNG 存在", "17/17 张 PNG 均命中唯一设计 ID")

        # 编号连续性
        gaps = []
        for prefix in ("C4", "CLS", "SEQ", "STM"):
            nums = sorted(int(f.split("-")[1]) for f in FIGURES
                          if f.startswith(prefix + "-"))
            if nums != list(range(1, len(nums) + 1)):
                gaps.append("%s 编号不连续：%s" % (prefix, nums))
        if gaps:
            self.fail("图号连续", "；".join(gaps))
        else:
            self.ok("图号连续", "C4-01…04 / CLS-01…04 / SEQ-01…04 / STM-01…03 连续，"
                                "单张 EGR-01、DEP-01")

        # 图片引用：alt 中的图号 ↔ 文件
        imgs = []
        for name in self.text:
            for m in IMG_RE.finditer(self.text[name]):
                imgs.append((name, m.group(1), m.group(2)))
        if len(imgs) != 17:
            self.warn("正文图片引用数", "Markdown 图片引用 %d 处（期望 17）" % len(imgs))
        else:
            self.ok("正文图片引用数", "17 处 `![图 ID …](models/png/…)`")

        ref_ids, missing_png, bad_alt = [], [], []
        for name, alt, path in imgs:
            m = re.search(r"((?:C4|EGR|DEP|CLS|SEQ|STM)-\d{2})", alt)
            if not m:
                bad_alt.append("%s 的图片题注无设计图号：%s" % (name, alt[:36]))
                continue
            fid = m.group(1)
            ref_ids.append(fid)
            if fid not in by_id:
                missing_png.append("%s → %s" % (fid, path))
            if not path.startswith("models/png/"):
                bad_alt.append("%s 图片路径不在 models/png/：%s" % (fid, path))
        if bad_alt:
            self.fail("图片题注与路径规范", "；".join(bad_alt[:5]))
        elif missing_png:
            self.fail("图片题注与文件对应", "；".join(missing_png[:5]))
        else:
            self.ok("图片题注与路径规范",
                    "17 处题注均以设计图号开头，路径均在 models/png/ 下")

        # 正文交叉引用（图 X 出现在正文，而不是只有题注）
        body_refs = {}
        for fid in FIGURES:
            n = len(re.findall(r"图\s*" + re.escape(fid), self.all_text()))
            body_refs[fid] = n
        never = [f for f, n in body_refs.items() if n <= 1]
        if never:
            self.warn("图号正文引用",
                      "%d 张图仅出现在题注、正文未引用：%s"
                      % (len(never), "、".join(never)),
                      "canon §7.4：每张图应有 150–250 字叙述并说明回答什么问题")
        else:
            self.ok("图号正文引用",
                    "17 张图均在题注外被正文引用（最少 %d 次/张）"
                    % min(body_refs.values()))

        # 图叙述字数（按题注后的第一段中文长度粗检）
        too_short, too_long = [], []
        for name in self.text:
            for m in IMG_RE.finditer(self.text[name]):
                fid_m = re.search(r"((?:C4|EGR|DEP|CLS|SEQ|STM)-\d{2})", m.group(1))
                if not fid_m:
                    continue
                fid = fid_m.group(1)
                tail = self.text[name][m.end():]
                nxt = re.search(r"(?m)^#{1,6}\s|^!\[", tail)
                seg = tail[:nxt.start()] if nxt else tail[:1200]
                seg = "\n".join(l for l in seg.split("\n")
                                if not l.strip().startswith("|")
                                and not CAP_TABLE_RE.match(l.strip()))
                seg = re.sub(r"(?m)^表\s*[0-9]+-[0-9]+.*$", "", seg)
                n = cn_len(seg)
                if n < 100:
                    too_short.append("%s(%d字)" % (fid, n))
                elif n > 420:
                    too_long.append("%s(%d字)" % (fid, n))
        if too_short or too_long:
            self.warn("图配文 150–250 字",
                      "偏短：%s；偏长：%s"
                      % ("、".join(too_short) or "无", "、".join(too_long) or "无"),
                      "粗检口径：题注后到下一标题/图片之间的中文字符数")
        else:
            self.ok("图配文 150–250 字", "17 张图的叙述字数均在 100–420 字粗检区间内")

    # ---------------- 9. 表号 ---------------- #
    def check_tables(self):
        caps = self.table_captions()
        per_chapter = {}
        for ch, num, name, lineno, text in caps:
            per_chapter.setdefault(ch, []).append((num, name, lineno))
        gaps = []
        for ch, items in sorted(per_chapter.items()):
            nums = sorted(n for n, _, _ in items)
            want = list(range(1, len(nums) + 1))
            if nums != want:
                dup = [n for n in set(nums) if nums.count(n) > 1]
                gaps.append("第 %d 章表号 %s（重复 %s）" % (ch, nums, dup or "无"))
        if gaps:
            self.fail("表号按章连续", "；".join(gaps),
                      "canon §3：表按所在章顺序编号（表 1-1、表 4-1…）")
        else:
            summary = "、".join("表 %d-1…%d-%d" % (ch, ch, len(v))
                               for ch, v in sorted(per_chapter.items()))
            self.ok("表号按章连续", "%d 个编号表，无跳号（%s）"
                    % (sum(len(v) for v in per_chapter.values()), summary))

        # 设计 ID 作表题注（canon §3：设计 ID 不替代章序表号）
        id_caps = []
        for name in self.text:
            lines = self.text[name].split("\n")
            for i, line in enumerate(lines, 1):
                m = CAP_TABLE_ID_RE.match(line.strip())
                if not m:
                    continue
                j = i                      # 下一行（0-based i 即下一行）
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and lines[j].strip().startswith("|"):
                    id_caps.append((m.group(1), name, i))
        if id_caps:
            self.warn("表题注不得用设计 ID 替代章序表号",
                      "；".join("%s @%s:%d" % (i, f, ln) for i, f, ln in id_caps[:6]),
                      "canon §3：设计 ID 用于跨章追溯，不替代章序表号（如 表 1-13）")

        # 引用命中：正文引用的表号必须存在（或带 SRS 前缀）
        own = {"%d-%d" % (ch, n) for ch, items in per_chapter.items()
               for n, _, _ in items}
        dead = []
        for f, i, line in self.lines:
            for m in REF_TABLE_RE.finditer(line):
                key = "%s-%s" % (m.group(1), m.group(2))
                if key in own:
                    continue
                if re.search(r"SRS\s*表\s*" + re.escape(key), line):
                    continue
                dead.append("%s:%d 表 %s（本仓无此表）" % (f, i, key))
        if dead:
            self.warn("表号引用命中", "；".join(dead[:6]))
        else:
            self.ok("表号引用命中", "正文引用的本仓表号均存在")

    # ---------------- 10. 数字白名单 ---------------- #
    def mask_identifiers(self, text):
        # 标题前的章节编号（## 2.10 / ### 5.3.1）先剥掉，避免被当成小数度量
        text = re.sub(r"(?m)^(#{1,6}\s+)\d+(?:\.\d+)*\s", r"\1", text)
        for pat in (r"SRS\s*表\s*[0-9]+-[0-9]+", r"SRS\s*图\s*[0-9]+-[0-9]+",
                    r"表\s*[0-9]+-[0-9]+", r"图\s*[0-9]+-[0-9]+",
                    r"\b(?:ADR|CHG|OI|QAS|REF|TOOL|INV|C4|EGR|DEP|CLS|SEQ|STM)-\d+",
                    r"\b(?:NFR|FR|UC|A-JR)(?:-[A-Z]{2})?-\d+",
                    r"\bNFR-[A-Z]{1,2}-\d+", r"\bFR-[A-Z]{2}-\d+",
                    r"\bW\d{2}\b", r"\b20\d{2}-\d{2}-\d{2}\b", r"\b\d{1,2}-\d{2}\b",
                    r"W-\d", r"RFC\s*\d+", r"v\d+\.\d+", r"L\d\b", r"\d+\.\d+\.\d+",
                    r"\b\d+\.\d+\s*节", r"第\s*\d+(?:\.\d+)*\s*[章节条]",
                    r"§\s*\d+(?:\.\d+)*", r"\bn=\d+", r"#\d+",
                    r"[A-Za-z]+\s*\d+\.\d+"):
            text = re.sub(pat, " ", text)
        return text

    METRIC_PATTERNS = [
        ("time", re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*"
                            r"(ms|毫秒|s(?![A-Za-z])|秒|min(?![A-Za-z])|分钟|"
                            r"h(?![A-Za-z])|小时)(?!\w)")),
        ("day", re.compile(r"(?<![\w.])(\d+)\s*(工作日|天|年)(?!\w)")),
        ("pct", re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*%")),
        ("money", re.compile(r"[¥￥]\s*(\d[\d,]*(?:\.\d+)?)")),
        ("token", re.compile(r"(?<![\w.])(\d+)\s*k\s*token")),
        ("step", re.compile(r"(?<![\w.])(\d+)\s*步")),
        ("dec", re.compile(r"(?<![\w.])(0?\.\d{2})(?![\d])")),
    ]

    def check_numbers(self):
        unknown = []
        for name in self.text:
            masked = self.mask_identifiers(self.text[name])
            for kind, pat in self.METRIC_PATTERNS:
                for m in pat.finditer(masked):
                    if kind == "money":
                        key = (m.group(1).replace(",", ""), "¥")
                    elif kind == "pct":
                        key = (m.group(1), "%")
                    elif kind == "day":
                        key = (m.group(1), m.group(2))
                    elif kind == "dec":
                        key = (m.group(1), "")
                    elif kind == "token":
                        key = (m.group(1), "k token")
                    elif kind == "step":
                        key = (m.group(1), "步")
                    else:                       # time
                        key = (m.group(1), m.group(2))
                    if key in NUMBER_WHITELIST:
                        continue
                    lineno = masked[:m.start()].count("\n") + 1
                    shown = m.group(0).strip()
                    unknown.append("%s:%d 「%s」" % (name, lineno, shown))
        if unknown:
            status = "FAIL" if self.args.strict_numbers else "WARN"
            self.add(status, "数字白名单",
                     "%d 处未登记度量值（示例：%s）"
                     % (len(unknown), "；".join(unknown[:8])),
                     "确认口径后补进 check_design.py 的 NUMBER_WHITELIST；"
                     "数值口径以 SRS/_shared/v2-canon.md §4.7 为准")
        else:
            self.ok("数字白名单",
                    "全部度量类数字均在登记表内（%d 条白名单）"
                    % len(NUMBER_WHITELIST))

    def check_degradation(self):
        """99.5% / 15 min 必须与试点期降级语境同现（CHG-13 / ADR-11）。"""
        hits, bad = 0, []
        for f, i, line in self.lines:
            if not re.search(r"99\.5\s*%|15\s*min", line):
                continue
            hits += 1
            if re.search(r"试点|降级|尽力而为|CHG-13|ADR-11|→|->|"
                         r"pilot|degrad|incompatib|recover",
                         line, re.IGNORECASE):
                continue
            bad.append("%s:%d" % (f, i))
        if bad:
            self.warn("试点期降级口径",
                      "%d 处提到 99.5%% / 15 min 但无降级语境：%s"
                      % (len(bad), "、".join(bad[:6])),
                      "canon §4：试点期 RPO 1 h、可用性尽力而为（CHG-13）")
        elif hits:
            self.ok("试点期降级口径",
                    "%d 处 99.5%%/15 min 均带试点或降级语境" % hits)
        else:
            self.warn("试点期降级口径", "未检测到 99.5% / 15 min 的出现")

    # ---------------- 12. 自主等级与人工交接 ---------------- #
    def check_autonomy(self):
        t = self.all_text()
        miss = [label for label, phrase in CANON_PHRASES if phrase not in t]
        if miss:
            self.fail("A0–A3 与人工交接口径",
                      "缺逐字口径：%s" % "、".join(miss),
                      "canon §5 要求逐字复用，不得改写")
        else:
            self.ok("A0–A3 与人工交接口径",
                    "A0–A3 定义、A3 永久禁用、自动创建/可撤回/48 h、四类阈值齐全")
        # 矛盾：A3 有执行路径（同句出现「永久禁用 / 无 API / 无状态」等负向语境即豁免）
        bad = []
        for f, i, line in self.lines:
            if "A3" not in line:
                continue
            if not re.search(r"(允许|开启|可用|可执行|自动提交)", line):
                continue
            if re.search(r"禁用|不可|无 API|无 UI|无状态|不能|禁止|"
                         r"执行次数为 0|无路径|无入口|不存在", line):
                continue
            bad.append((f, i, line.strip()[:90]))
        if bad:
            self.fail("A3 无执行路径",
                      "；".join("%s:%d %s" % (f, i, s) for f, i, s in bad[:4]),
                      "A3 必须无 API / 无 UI / 无状态")
        else:
            self.ok("A3 无执行路径", "未发现 A3 可开启/可执行的表述")
        if "代提交" not in t:
            self.warn("A3 禁用动作清单", "未出现「代提交」等 A3 禁用动作示例")

    # ---------------- 13/14. 新增编号与工具 ---------------- #
    def check_registered_ids(self):
        t = self.all_text()
        miss = [i for i in NEW_REQ_IDS if i not in t]
        if miss:
            self.fail("新增需求编号登记 7 个", "正文未出现：%s" % "、".join(miss),
                      "canon §3.1 登记的 7 个新增编号必须在正文可追溯")
        else:
            self.ok("新增需求编号登记 7 个",
                    "FR-AG-09/10、FR-AC-07/08、FR-EV-07、NFR-M-04/05 均出现")

        miss_t = [x for x in TOOLS if x not in t]
        if miss_t:
            self.fail("8 个白名单工具", "缺：%s" % "、".join(miss_t))
        else:
            self.ok("8 个白名单工具", "8 个工具名全部出现：%s" % "、".join(TOOLS))

    # ---------------- 15. 禁用词 ---------------- #
    def check_disabled_words(self):
        hits = []
        for name in self.text:
            for i, line in enumerate(self.text[name].split("\n"), 1):
                for pat, label in DISABLED_WORDS:
                    if re.search(pat, line):
                        hits.append((label, name, i, line.strip()[:80]))
        if hits:
            self.fail("禁用词",
                      "%d 处：%s" % (len(hits), "；".join(
                          "%s @%s:%d" % (h[0], h[1], h[2]) for h in hits[:8])),
                      "canon §7.5：定稿不得出现 TODO/待定/大概/旧编号")
        else:
            self.ok("禁用词", "无 TODO/TBD/FIXME/待定/待补/待写/大概/v1.1/附录 C–H/BR-xx")
        n_pending = len(re.findall(r"\[待核实\]|待核实", self.all_text()))
        if n_pending:
            self.warn("待核实标记", "%d 处「待核实」" % n_pending,
                      "设计文档原则：未核实的数字/条号/版本号不写进正文")
        else:
            self.ok("待核实标记", "无「待核实」残留")

    # ---------------- 16. SRS 引用前缀 ---------------- #
    def check_srs_prefix(self):
        own_tables, own_figs = set(), set(FIGURES)
        for name in self.text:
            for line in self.text[name].split("\n"):
                m = CAP_TABLE_RE.match(line.strip())
                if m:
                    own_tables.add("%s-%s" % (m.group(1), m.group(2)))
        bare = []
        for f, i, line in self.lines:
            for m in REF_TABLE_RE.finditer(line):
                key = "%s-%s" % (m.group(1), m.group(2))
                if key in own_tables:
                    continue
                before = line[:m.start()]
                if re.search(r"SRS\s*$", before):
                    continue
                if re.search(r"SRS\s*表\s*$", before):
                    continue
                bare.append("%s:%d 表 %s" % (f, i, key))
            for m in re.finditer(r"图\s*([0-9]+)-([0-9]+)", line):
                key = "%s-%s" % (m.group(1), m.group(2))
                if key in own_figs:
                    continue
                before = line[:m.start()]
                if re.search(r"SRS\s*$", before):
                    continue
                bare.append("%s:%d 图 %s" % (f, i, key))
        n_srs = len(re.findall(r"SRS\s*(?:表|图)", self.all_text()))
        if bare:
            self.fail("SRS 图表引用带前缀",
                      "%d 处缺 SRS 前缀：%s" % (len(bare), "；".join(bare[:6])),
                      "canon §3：引用 SRS 图表必须写「SRS 表 7-5」「SRS 图 5-1」")
        else:
            self.ok("SRS 图表引用带前缀",
                    "%d 处 SRS 图/表引用均带前缀，无裸引用" % n_srs)

    # ---------------- 汇总 ---------------- #
    def run(self):
        self.load()
        self.check_deliverables()
        self.check_chapters()
        self.check_adrs()
        self.check_changes()
        self.check_open_issues()
        self.check_qas()
        self.check_references()
        self.check_figures()
        self.check_tables()
        self.check_numbers()
        self.check_degradation()
        self.check_autonomy()
        self.check_registered_ids()
        self.check_disabled_words()
        self.check_srs_prefix()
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


# --------------------------------------------------------------------------- #
def print_report(ch: Checker, quiet=False):
    print("=" * 78)
    print("租安 LeaseGuard Part II 设计文档结构机检")
    print("章节目录：%s" % ch.sections_dir)
    print("扫描章节：%d 个 / PNG：%d 张"
          % (len(ch.text), len(list(ch.png_dir.rglob('*.png')))
             if ch.png_dir.is_dir() else 0))
    print("-" * 78)
    for r in ch.results:
        if quiet and r["status"] == "PASS":
            continue
        print("[%s] %s" % (r["status"], r["name"]))
        if r["detail"]:
            print("       %s" % r["detail"])
        if r["hint"] and r["status"] != "PASS":
            print("       提示：%s" % r["hint"])
    counts, worst = ch.summary()
    print("-" * 78)
    print("汇总：PASS=%d  WARN=%d  FAIL=%d  →  结论：%s"
          % (counts["PASS"], counts["WARN"], counts["FAIL"], worst))
    if worst == "FAIL":
        print("修复 FAIL 后重新运行：python3 tools/check_design.py")
    print("=" * 78)


def write_markdown_report(ch: Checker, path: Path):
    counts, worst = ch.summary()
    lines = ["# Part II 机检报告（check_design.py）", "",
             "> 自动生成，请勿手改。复现：`python3 tools/check_design.py --report DESIGN/review/check-report.md`",
             "",
             "| 项 | 值 |", "|---|---|",
             "| 结论 | **%s** |" % worst,
             "| PASS / WARN / FAIL | %d / %d / %d |"
             % (counts["PASS"], counts["WARN"], counts["FAIL"]),
             "| 扫描章节 | %d 个 |" % len(ch.text),
             "| 数据来源 | `DESIGN/src/sections/`（不改正文） |",
             "",
             "## 逐条结果", "", "| 状态 | 检查项 | 说明 |", "|---|---|---|"]
    for r in ch.results:
        det = (r["detail"] or "").replace("|", "／")
        lines.append("| %s | %s | %s |" % (r["status"], r["name"], det))
    warn = [r for r in ch.results if r["status"] != "PASS"]
    if warn:
        lines += ["", "## 需处理项", ""]
        for r in warn:
            lines.append("- **[%s] %s**：%s" % (r["status"], r["name"], r["detail"]))
            if r["hint"]:
                lines.append("  - 提示：%s" % r["hint"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="租安 LeaseGuard Part II 设计文档结构机检",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("退出码")[0] if __doc__ else None)
    ap.add_argument("--root", default=None, help="项目根目录（默认：tools/ 上一级）")
    ap.add_argument("--sections-dir", default=None,
                    help="章节目录（默认：<root>/DESIGN/src/sections）")
    ap.add_argument("--strict-numbers", action="store_true",
                    help="未登记度量数字由 WARN 升级为 FAIL")
    ap.add_argument("--json", default=None, help="把结果写入 JSON")
    ap.add_argument("--report", default=None, help="把 Markdown 报告写入指定路径")
    ap.add_argument("--quiet", action="store_true", help="只输出非 PASS 项")
    args = ap.parse_args(argv)
    if args.root is None:
        args.root = str(ROOT_DEFAULT)
    try:
        ch = Checker(args)
        ch.run()
    except SystemExit:
        raise
    except Exception as exc:                                  # noqa: BLE001
        import traceback
        traceback.print_exc()
        sys.stderr.write("[FATAL] 检查失败：%s\n" % exc)
        return 2

    print_report(ch, quiet=args.quiet)
    counts, worst = ch.summary()
    if args.report:
        p = Path(args.report)
        write_markdown_report(ch, p)
        print("[check_design] Markdown 报告：%s" % p)
    if args.json:
        p = Path(args.json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({
            "sections_dir": str(ch.sections_dir),
            "scanned": list(ch.text),
            "results": ch.results,
            "summary": {"pass": counts["PASS"], "warn": counts["WARN"],
                        "fail": counts["FAIL"], "verdict": worst},
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[check_design] JSON 报告：%s" % p)
    return 1 if worst == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
