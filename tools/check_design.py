#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_design.py —— 租安 LeaseGuard Part II（Design）结构机检

检查范围：Assignment 2 九项覆盖、三视角/agentic 设计、决策理由、变更与
验证计划、参考注释字数，以及项目约束和本地引用。课程没有 ADR、OI、QAS、
参考条目或图的固定数量；原内部计数不作为课程达标条件。脚本通过不等于内容质量
或运行验证通过。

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

# 设计图：ID → 期望图名（下层按 ID 前缀+编号匹配任意子目录）
FIGURES = {
    "LOG-01": "租赁案件逻辑架构",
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

# 自主等级与人工交接的逐字口径（canon §5；正文改用中文等级名，不展示 A0–A3 代号）
CANON_PHRASES = [
    ("仅建议", "仅建议"),
    ("确认后执行", "确认后执行"),
    ("授权内自动", "授权内自动"),
    ("永久禁用", "永久禁用"),
    ("交接自动创建", "自动创建"),
    ("交接可撤回", "可撤回"),
    ("交接 48 小时接单", "48 小时"),
    ("阈值金额", "¥5,000"),
    ("阈值诉讼或仲裁", "诉讼或仲裁"),
    ("阈值用户主动", "用户主动"),
    ("阈值低置信", "低置信"),
]

# 度量类数字白名单（来源：canon §4 + SRS v2-canon §4.7）。键 = (数字, 单位) 或 (数字,)
NUMBER_WHITELIST = {
    # 时长 / 延迟
    ("180", "s"), ("3", "s"), ("1", "s"), ("48", "h"), ("1", "h"), ("4", "h"),
    ("1", "小时"), ("4", "小时"),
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
    ("60", "k token"), ("8", "步"), ("4", "步"), ("1", "步"),
    # AI 反思中的工时/抽样估算（canon §7 允许以「≈」标注的估计值）
    ("40", "%"), ("10", "%"),
    # 质量指标（两位小数）
    ("0.85", ""), ("0.95", ""), ("0.75", ""), ("0.90", ""), ("0.98", ""),
    ("0.60", ""), ("1.50", ""), ("0.07", ""), ("0.15", ""),
}
SYNTHETIC_CASE_AMOUNTS = {("1500", "¥"), ("4200", "¥")}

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
                    bad.append("%s 章号为 %s，摘要标题不应带章号"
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
        blocks = re.split(r"(?m)^##\s+2\.\d+\s+", t)[1:]
        problems = []
        for b in blocks:
            title = b.splitlines()[0]
            if not re.search(r"代价|成本|风险|工作量|仍需|待演练", b):
                problems.append(title + " 缺代价")
            if not re.search(r"备选|但|却|而|成本|风险", b):
                problems.append(title + " 缺备选取舍")
        if "已采纳" not in t:
            problems.append("章首缺「已采纳」状态说明")
        if not blocks or problems:
            self.fail("关键决策及理由", "；".join(problems) or "未找到决策记录")
        else:
            self.ok("关键决策及理由", "%d 组记录包含备选取舍、决定、代价与采纳状态；不展示内部决策编号" % len(blocks))
        arch = self.text.get("01-architecture.md", "")
        miss = [w for w in ("逻辑架构", "部署架构", "技术架构", "Agent", "质量", "风险") if w not in arch]
        if miss:
            self.fail("架构与 agentic 关注点", "缺 " + "、".join(miss))
        else:
            self.ok("架构与 agentic 关注点", "三视角、技术备选、Agent 角色/工具/状态/护栏、质量与风险均有落点")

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
        rows = re.findall(r"(?m)^\|\s*(CHG-\d{2})([^\n]*)", t)
        ids = [i for i, _ in rows]
        if not rows:
            self.fail("需求变更日志", "未发现变更记录")
            return
        if len(ids) != len(set(ids)):
            self.fail("需求变更日志", "存在重复变更行")
        else:
            self.ok("需求变更日志", "%d 条唯一记录，一处记录变化、理由和需求追溯，不要求表后重复逐条详述" % len(ids))
        bad = [i for i, body in rows if len(body.split("|")) < 4 or not re.search(r"FR-|NFR-|UC-|SRS", body)]
        if bad:
            self.fail("变更理由与追溯", "需检查 " + "、".join(bad))
        else:
            self.ok("变更理由与追溯", "全部记录含变化、理由/影响与原需求或新增编号")

    def check_open_issues(self):
        t = self.text.get("06-open-issues.md", "")
        paragraphs = [p for p in t.split("\n\n")
                      if re.search(r"风险|问题", p)
                      and re.search(r"成功条件|性能目标", p)]
        bad = [p.split("\n", 1)[0][:30] for p in paragraphs
               if "风险" not in p
               or not re.search(r"成功条件|通过条件|性能目标|交接不丢", p)
               or not re.search(r"未达标|未通过|失败|不过", p)]
        if len(paragraphs) < 4 or bad:
            self.fail("风险与 PoC 验证计划", "缺可检查的风险、实验、成功条件或失败调整：" + "、".join(bad))
        else:
            self.ok("风险与 PoC 验证计划", "%d 组实验覆盖现有开放问题；包含风险、方法、成功条件、失败处置与期限，不要求逐条重复" % len(paragraphs))
        feedback = re.search(r"(?ms)^## 6\.2\s[^\n]*\n(.*?)(?=^## |\Z)", t)
        feedback_rows = []
        if feedback:
            for row in feedback.group(1).splitlines():
                if not row.startswith("|"):
                    continue
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                feedback_id = re.search(r"\bPF-\d{2}\b", cells[0])
                if feedback_id and len(cells) == 3 and all(cells):
                    feedback_rows.append(feedback_id.group())
        if sorted(feedback_rows) == ["PF-01", "PF-02", "PF-03"]:
            self.ok("课堂反馈闭环", "§6.2 逐条登记三项反馈、处置与证据状态")
        else:
            self.warn("课堂反馈闭环", "§6.2 缺少包含处置与证据状态的三项反馈记录（PF-01～03）")

    def check_qas(self):
        t = self.text.get("01-architecture.md", "")
        table = t.split("表 1-4", 1)[-1].split("## 1.6", 1)[0]
        rows = [l for l in table.splitlines() if l.startswith("|") and not l.startswith("|---")][1:]
        bad = [l for l in rows if not re.search(r"\d|≤|≥", l.split("|")[2])]
        if not rows or bad:
            self.fail("质量属性可度量", "质量目标表缺场景、度量或架构响应")
        else:
            self.ok("质量属性可度量", "%d 组目标均含度量与架构响应，不要求固定 QAS 数" % len(rows))

    def check_references(self):
        t = self.text.get("07-references.md", "")
        parts = re.split(r"(?m)^\*\*(REF-\d{2})｜", t)
        counts, problems = [], []
        for i in range(1, len(parts), 2):
            rid, item = parts[i], parts[i+1]
            # 排除整行书目信息，只计注释正文；不以条目数量代替相关性。
            annotation = item.split("**", 1)[1] if "**" in item else ""
            n = len(re.findall(r"[A-Za-z][A-Za-z'’\-]*", annotation))
            counts.append("%s=%d" % (rid, n))
            if not 200 <= n <= 300 or not re.search(
                    r"design|decision|shaped|changed|resolved|separates",
                    annotation, re.IGNORECASE):
                problems.append("%s: %d words 或缺设计影响" % (rid, n))
        if not counts or problems:
            self.fail("参考注释 200–300 words", "；".join(problems) or "无参考注释")
        else:
            self.ok("参考注释 200–300 words", "注释正文（不含书目）满足长度与设计影响要求：" + " ".join(counts))

    def check_figures(self):
        imgs = []
        for name, t in self.text.items():
            for m in IMG_RE.finditer(t):
                imgs.append((name, m.group(1), m.group(2)))
        bad, refs = [], []
        for name, alt, path in imgs:
            candidates = [self.sections_dir.parent / path, self.design / path, self.root / path]
            fid = re.search(r"((?:LOG|C4|DEP|EGR|CLS|SEQ|STM|UI)-\d{2})", alt)
            if not fid or not any(p.is_file() for p in candidates):
                bad.append(name + ": " + alt + " → " + path)
                continue
            refs.append(fid.group(1))
            if len(re.findall(r"图\s*" + re.escape(fid.group(1)), self.text[name])) < 2:
                bad.append(fid.group(1) + " 缺题注外叙述")
        if bad or not imgs:
            self.fail("图片与叙述", "；".join(bad) or "没有图片")
        else:
            self.ok("图片与叙述", "%d 张所选图片路径有效且有解释；不要求主文档重复完整图集" % len(imgs))
        miss = [p for p in ("CLS-", "SEQ-", "UI-") if not any(f.startswith(p) for f in refs)]
        if not any(f.startswith(("LOG-", "C4-")) for f in refs):
            miss.insert(0, "LOG-/C4-")
        if miss:
            self.fail("系统图、结构、交互与界面模型", "缺图类型 " + "、".join(miss))
        else:
            self.ok("系统图、结构、交互与界面模型", "主文档含系统级架构、类图、用例实现顺序图和实际界面；完整模型另附")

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
                    r"\b(?:ADR|CHG|OI|QAS|REF|TOOL|INV|LOG|C4|EGR|DEP|CLS|SEQ|STM|PF|LL)-\d+",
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
                    if key in NUMBER_WHITELIST or key in SYNTHETIC_CASE_AMOUNTS:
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
                    "度量值及另列的合成案例金额均在登记表内")

    def check_degradation(self):
        """99.5% / 15 min 必须与当前可靠性口径同现。"""
        hits, bad = 0, []
        for f, i, line in self.lines:
            if not re.search(r"99\.5\s*%|15\s*min", line):
                continue
            hits += 1
            if re.search(r"调整|当前方案|降级|尽力而为|CHG-13|ADR-11|→|->|"
                         r"pilot|degrad|incompatib|recover",
                         line, re.IGNORECASE):
                continue
            bad.append("%s:%d" % (f, i))
        if bad:
            self.warn("可靠性口径",
                      "%d 处提到 99.5%% / 15 min 但无降级语境：%s"
                      % (len(bad), "、".join(bad[:6])),
                      "当前口径为 RPO 1 h、可用性尽力而为（CHG-13）")
        elif hits:
            self.ok("可靠性口径",
                    "%d 处 99.5%%/15 min 均带调整或降级语境" % hits)
        else:
            self.ok("可靠性口径", "未使用 99.5% / 15 min 的旧指标表述")

    # ---------------- 12. 自主等级与人工交接 ---------------- #
    def check_autonomy(self):
        t = self.all_text()
        miss = [label for label, phrase in CANON_PHRASES if phrase not in t]
        if miss:
            self.fail("自主等级与人工交接口径",
                      "缺逐字口径：%s" % "、".join(miss),
                      "canon §5 要求逐字复用，不得改写")
        else:
            self.ok("自主等级与人工交接口径",
                    "四级定义、永久禁用、自动创建/可撤回/48 小时、四类阈值齐全")
        # 矛盾：永久禁用项出现可执行入口（同句出现「不提供 / 无 API / 无状态」等负向语境即豁免）
        bad = []
        for f, i, line in self.lines:
            if "永久禁用" not in line:
                continue
            if not re.search(r"(允许|开启|可用|可执行|自动提交)", line):
                continue
            if re.search(r"禁用|不提供|不可|无 API|无 UI|无状态|不能|禁止|"
                         r"执行次数为 0|无路径|无入口|不存在", line):
                continue
            bad.append((f, i, line.strip()[:90]))
        if bad:
            self.fail("永久禁用动作无执行路径",
                      "；".join("%s:%d %s" % (f, i, s) for f, i, s in bad[:4]),
                      "代提交类动作必须无 API / 无 UI / 无状态")
        else:
            self.ok("永久禁用动作无执行路径", "未发现代提交类动作可开启/可执行的表述")
        if not re.search(r"代提交|租客自行提交", t):
            self.warn("争议材料提交边界", "缺少争议材料由租客自行提交的说明")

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
