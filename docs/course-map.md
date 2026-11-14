# 课程要求 → 交付物映射

> 课程：System Analysis and Design · 2026–2027 第一学期。
> 权威原文：`course/assignments/System Analysis & Design Assignment_1.pdf` 与 `..._Assignment_2.pdf`（本地文件，不入库；索引见 [`course/README.md`](../course/README.md)）。
> 本文只做映射；要求以 PDF 原文为准。

## 1. 两次作业

| | Assignment 1 · Part I | Assignment 2 · Part II |
|---|---|---|
| 主题 | Ideate & Requirements Analysis | Design |
| 权重 | 30% | 30% |
| 关键节点 | Idea：2026-10-12 13:30；SRS：2026-10-23 19:00 | 展示：Week 9/10，6 分钟全员；提交：**2026-11-20 19:00** |
| 交什么 | SRS（11 节）+ 建模文件；Idea 可任何形式 | 九项设计交付物（见下）+ 课堂展示 |
| 我们的目录 | `IDEA/`、`SRS/` | `DESIGN/`（含 `DESIGN/slides/versions/` 的 PPT 全部版本） |

## 2. Part I（已完成）

SRS v2.0 已提交。课程要求的 11 节与我们的对应关系见 [`SRS/README.md`](../SRS/README.md) §3；2026-11-13 复核后主 PDF 37 页；自检 PASS 17 / WARN 1 / FAIL 0。中文引言计数、实际贡献和 AI 成本工时仍需核对，见 [SRS 复核](../SRS/review/srs-concision-review-2026-11-13.md)。

| 课程要求 | 我们的文件 |
|---|---|
| SRS 规格文档（11 节：目录/引言/战略/路线图/用例与流程/术语/补充规约/UI 原型/文献/贡献/AI 反思） | `SRS/LeaseGuard-SRS-v2.0.pdf/.docx`，源在 `SRS/src/sections/` |
| 建模文件（用例图、≥5 份详细规格、活动/BPMN、agent 输入/工具/人工交接） | `SRS/LeaseGuard-建模文件-v2.0.pdf`，源在 `SRS/models/` |
| UI 原型 ≥4 屏 | 正文 4 屏；`SRS/mockups/` 与独立模型保留完整 7 屏 |
| AI 六项反思 | SRS 第 11 章 |
| 前序 Idea | `IDEA/`（v2 四页报告） |

## 3. Part II（收口中）

九项交付物全部有源文件与成品。成品主文档：`.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.pdf`（28 页）。

| # | 课程要求的交付物 | 我们的源文件 | 成品位置 | 状态 |
|---|---|---|---|---|
| 1 | Design Summary（~500 words） | [`00-summary.md`](../DESIGN/src/sections/00-summary.md) | 主文档 p3 | ✅ |
| 2 | Architecture & Key Decisions（逻辑/部署/技术三视角、ADR、QAS、风险、agentic） | [`01-architecture.md`](../DESIGN/src/sections/01-architecture.md)、[`02-adrs.md`](../DESIGN/src/sections/02-adrs.md) | 主文档 p4–12（6 组决策，保留原 ADR 编号） | ✅ |
| 3 | Design Models（类图、交互、状态、契约） | [`03-models.md`](../DESIGN/src/sections/03-models.md)、[`DESIGN/models/`](../DESIGN/models/) | 主文档 p13–15 + 独立模型文件 31 页 | ✅ |
| 4 | Updated Requirements（变更日志：改了什么/为什么/影响/追溯） | [`04-requirements.md`](../DESIGN/src/sections/04-requirements.md) | 主文档 p16–17（13 条 CHG） | ✅ |
| 5 | UI and UX Design（mockups + flows） | [`05-uiux.md`](../DESIGN/src/sections/05-uiux.md)、[`DESIGN/ui/`](../DESIGN/ui/) | 主文档 p18–20；10 屏原型 + 15 张样张 | ✅ |
| 6 | Open Issues and Risks（Part III 验证方法/判据） | [`06-open-issues.md`](../DESIGN/src/sections/06-open-issues.md) | 主文档 p21–22（合并为 5 组关键实验，保留 OI 追溯） | ✅ |
| 7 | AI Tools Reflection（使用/贡献/局限/批判评估） | [`08-ai-reflection.md`](../DESIGN/src/sections/08-ai-reflection.md) | 主文档 p27 | ✅ |
| 8 | Annotated References（原文只规定每条 200–300 words，未规定条数；本稿 6 条） | [`07-references.md`](../DESIGN/src/sections/07-references.md) | 主文档 p23–26 | ✅ |
| 9 | Team Member Contributions | [`09-contributions.md`](../DESIGN/src/sections/09-contributions.md) | 主文档 p28 | ✅ |

展示件各版本统一存放在 [`DESIGN/slides/versions/`](../DESIGN/slides/versions/LeaseGuard-PPT-全部版本索引.md)：v1.0（12 页，16:9，备注 12/12；规划 5:40）、v1.0 原始导出、v2.0（11 页）、v3.0（13 页）；放映 PDF 待本机导出，不入库。

## 4. 评分重点（来自 Assignment 2 原文）

- **设计决策质量 > 文档体量**：每条关键决策要有替代方案、理由与取舍。
- **三视角**：逻辑、部署、技术架构；至少一张系统级图（C4/UML/SysML）+ 叙述。
- **建模**：类图、交互图（顺序/协作）、用例实现；符号服从表达。
- **变化管理**：设计暴露的需求缺口要记录「改了什么/为什么/影响/追溯」。
- **Agentic 专项**：agent 角色、工具边界、记忆与状态、编排、guardrails、人在回路、自主等级。
- **可验证**：开放问题要写清 Part III 的 PoC 方法与成功判据。

## 5. 课程材料在哪

| 材料 | 位置 | 入库？ |
|---|---|---|
| Assignment 1 / 2 PDF | `course/assignments/` | 否（版权归课程组） |
| 6 份讲义（导论、敏捷、需求、OOAD、Moving into Design、Agent） | `course/lectures/` | 否 |
| 课程要求摘要与讲义索引 | [`course/README.md`](../course/README.md) | 是 |

## 6. 提交前检查

1. 九项源文件与主文档页码一致（改完重建 `python3 tools/build_design.py`）。
2. `python3 tools/check_design.py` 无 FAIL；`python3 tools/check_srs.py` 无 FAIL。
3. PPT 备注齐全、计时 ≤6:00；PDF 字体不回退。
4. 提交件按 Canvas 命名，放 `.local/`，不把 PDF/DOCX 提交进仓库。

2026-11-13 精简依据与删除处置见 [`DESIGN/review/design-concision-review-2026-11-13.md`](../DESIGN/review/design-concision-review-2026-11-13.md)。课堂反馈与成员实际贡献仍需团队核对，不能仅据源文件存在就认定最终作业完成。
