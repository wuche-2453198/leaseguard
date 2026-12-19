# 课程要求 → 交付物映射

> 课程：System Analysis and Design · 2026–2027 第一学期。
> 三份作业原文均位于本地 `course/assignments/`，文件名见[课程索引](../course/README.md)。[跳到当前 Part III 清单](#part-iii)。
> 本文只做映射；要求以 PDF 原文为准。

## 1. 三次作业

当前为 Assignment 3 · Part III，权重 30%。[阶段评估](../IMPLEMENTATION/README.md)与[分工表](../IMPLEMENTATION/DIVISION-OF-LABOR.md)记录本组建议，下面先保留前两次作业的历史映射。

| | Assignment 1 · Part I | Assignment 2 · Part II |
|---|---|---|
| 主题 | Ideate & Requirements Analysis | Design |
| 权重 | 30% | 30% |
| 关键节点 | Idea：2026-10-12 13:30；SRS：2026-10-23 19:00 | 展示：Week 9/10，6 分钟全员；提交：**2026-11-20 19:00** |
| 交什么 | SRS（11 节）+ 建模文件；Idea 可任何形式 | 九项设计交付物（见下）+ 课堂展示 |
| 我们的目录 | `IDEA/`、`SRS/` | `DESIGN/`（含 `DESIGN/slides/versions/` 的 PPT 全部版本） |

## 2. Part I（已完成）

SRS v2.0 已提交。课程要求的 11 节与我们的对应关系见 [`SRS/README.md`](../SRS/README.md) §3；2026-11-16 可读性修订后主 PDF 80 页；自检 PASS 17 / WARN 1 / FAIL 0。修订内容见 [记录](../SRS/review/readability-revision-2026-11-16.md)。

| 课程要求 | 我们的文件 |
|---|---|
| SRS 规格文档（11 节：目录/引言/战略/路线图/用例与流程/术语/补充规约/UI 原型/文献/贡献/AI 反思） | `SRS/LeaseGuard-SRS-v2.0.pdf/.docx`，源在 `SRS/src/sections/` |
| 建模文件（用例图、≥5 份详细规格、活动/BPMN、agent 输入/工具/人工交接） | `SRS/LeaseGuard-建模文件-v2.0.pdf`，源在 `SRS/models/` |
| UI 原型 ≥4 屏 | 正文 4 屏；`SRS/mockups/` 与独立模型保留完整 7 屏 |
| AI 六项反思 | SRS 第 11 章 |
| 前序 Idea | `IDEA/`（v2 四页报告） |

## 3. Part II（2026-11-19 PRE 修订）

九项交付物见 [`DESIGN/deliverables/`](../DESIGN/deliverables/) 下的 `LeaseGuard-Design-v1.0.pdf`，完整 UML 另附独立模型文件。章级页码见主 PDF 目录。

| # | 课程要求的交付物 | 我们的源文件 | 成品位置 | 状态 |
|---|---|---|---|---|
| 1 | Design Summary（约 500 词） | [`00-summary.md`](../DESIGN/src/sections/00-summary.md) | 设计总结 | ✅ |
| 2 | Architecture & Key Decisions（逻辑、部署、技术、ADR、QAS、风险、Agent） | [`01-architecture.md`](../DESIGN/src/sections/01-architecture.md)、[`02-adrs.md`](../DESIGN/src/sections/02-adrs.md) | 第 1、2 章 | ✅ |
| 3 | Design Models（类图、交互、状态、契约） | [`03-models.md`](../DESIGN/src/sections/03-models.md)、[`DESIGN/models/`](../DESIGN/models/) | 第 3 章和独立模型 | ✅ |
| 4 | Updated Requirements（变更、原因、影响与追溯） | [`04-requirements.md`](../DESIGN/src/sections/04-requirements.md) | 第 4 章，14 条 CHG | ✅ |
| 5 | UI and UX Design（界面与流程） | [`05-uiux.md`](../DESIGN/src/sections/05-uiux.md)、[`DESIGN/ui/`](../DESIGN/ui/) | 第 5 章、十屏原型和样张 | ✅ |
| 6 | Open Issues and Risks（Part III 验证与判据） | [`06-open-issues.md`](../DESIGN/src/sections/06-open-issues.md) | 第 6 章、反馈处置和原型走查 | ✅ |
| 7 | AI Tools Reflection（使用、贡献、局限与评估） | [`08-ai-reflection.md`](../DESIGN/src/sections/08-ai-reflection.md) | 第 8 章 | ✅ |
| 8 | Annotated References（每条 200–300 英文词） | [`07-references.md`](../DESIGN/src/sections/07-references.md) | 第 7 章，共 6 条 | ✅ |
| 9 | Team Member Contributions | [`09-contributions.md`](../DESIGN/src/sections/09-contributions.md) | 第 9 章 | ✅ |

展示件各版本统一存放在 [`DESIGN/slides/versions/`](../DESIGN/slides/versions/LeaseGuard-PPT-全部版本索引.md)：v1.0（12 页，16:9，备注 12/12；规划 5:40）、v1.0 原始导出、v2.0（11 页）、v2.3（12 页，当前展示版）、v3.0（13 页，已作废）；放映 PDF 待本机导出。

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
| Assignment 1 / 2 / 3 PDF 与中文译文 | `course/assignments/` | 否（版权归课程组） |
| 6 份讲义（导论、敏捷、需求、OOAD、Moving into Design、Agent） | `course/lectures/` | 否 |
| 课程要求摘要与讲义索引 | [`course/README.md`](../course/README.md) | 是 |

## 6. Part II 提交前检查（历史）

1. 九项源文件与主文档页码一致（改完重建 `python3 tools/build_design.py`）。
2. `python3 tools/check_design.py` 无 FAIL；`python3 tools/check_srs.py` 无 FAIL。
3. PPT 备注齐全、计时 ≤6:00；PDF 字体不回退。
4. 提交件按 Canvas 命名，放 `.local/`，不把 PDF/DOCX 提交进仓库。

2026-11-13 精简依据见[精简核对记录](../DESIGN/review/design-concision-review-2026-11-13.md)。本轮 PRE 反馈、修订及证据见主文档 §6.2。课程提交前由团队核对实际贡献和署名。

<a id="part-iii"></a>

## 7. Part III · Design Refinement and Implementation（30%）

依据 Assignment 3 第 1 页 §1–3、第 2 页 §3 续表及 §4。原文第 2 项跨页。表中内容要求来自任务书，主笔、复核与进度为本组建议和 2026-12-19 的工作树检查结果。课程允许按内容选用合适形式，九项可合并成主报告和附件。

以下 A（合同审查）、B（存证核算）、C（材料导出）是[待认领的职责](../IMPLEMENTATION/DIVISION-OF-LABOR.md)，不对应具体成员。每人提供自己的代码、实验和反思，主笔负责合并同类材料。

| # | 最终要交什么 | 主笔 / 复核 | 当前依据与待补内容 |
|---|---|---|---|
| 1 Summary | 约 500 词。做出了什么、学到了什么、从 Part II 起如何演变、现状如何 | A / B | [阶段评估](../IMPLEMENTATION/README.md)给出起点。等实测与反馈后再写结论 |
| 2 Refined Design | 更新逻辑、部署、技术三视角及图，给出关键决策、理由、备选和自 Part II 以来的变更日志 | B / C | [本机视图和取舍](../IMPLEMENTATION/evidence/2026-12-19-foundation.md)已记录。结合[原图](../DESIGN/models/puml/)继续核对部署与组件边界 |
| 3 Prototype and PoC | 代码与设计文件、可运行仓库链接、运行步骤、覆盖和排除范围。已部署时附地址和试用账号 | C / A | [仓库](https://github.com/wuche-2453198/leaseguard)已有[三种独立模式与联调说明](../IMPLEMENTATION/DEVELOPMENT.md)，已在干净目录复测。交付前请其他成员复核访问权限与正式版本 |
| 4 PoC Evaluation | 设计问题、假设、对照方法、结果、对最终方案的影响 | A / B | [旧版观测](../IMPLEMENTATION/validation.md)与[首轮结果](../IMPLEMENTATION/evidence/2026-12-19-foundation.md)可对照。三人分别补独立样本、失败分析和复测 |
| 5 Progress toward the Production System | 已完成、待设计、待开发、走向生产系统的可行计划 | B / C | [生产差距](../IMPLEMENTATION/README.md)已有建议顺序。按实际交付更新范围、依赖、下一步与验收条件 |
| 6 Agentic Development Reflection | 原型、实现、实验中如何用 AI 编程，如何人工审查和验证，迭代及成败。用过 harness 再写其设计与体验 | A / C | [工作记录](../IMPLEMENTATION/records.md)已含基线复现和框架迭代。待补三人实际开发差异、审查与验证记录 |
| 7 Open Issues and Risks | 尚存缺口、未决问题和潜在风险 | C / B | 对照[原风险清单](../DESIGN/src/sections/06-open-issues.md)逐项写已解、剩余影响、负责人和下一次验证 |
| 8 AI Tools Reflection | 各工具及贡献、优缺点，结合实例评价输出质量、可靠性与实用性 | C / A | 按工具汇总实际采用、修正或弃用的输出。用 #6 的证据支撑评价 |
| 9 Team member contributions | 逐人说明设计、开发、评估及整体方案贡献 | 各人填写，A 汇总 / 三人互核 | [分工表](../IMPLEMENTATION/DIVISION-OF-LABOR.md)为计划。最终版另附各人代码、评测和交叉复核依据 |

### 展示与提交检查

- [ ] 第 15 或 16 周，按 Canvas 公布的场次全员到场。每组 12 分钟含问答，约 10 分钟讲解与演示。组内按[三人计时表](../IMPLEMENTATION/DIVISION-OF-LABOR.md)彩排。
- [ ] 解释细化后的设计、备选与改变的理由，给出 PoC 问题和实际结果，现场演示可工作的系统或原型，说明 AI 编程、适用的 harness 实践和未决问题。准备短录屏备用。
- [ ] **本组场次开始前**，将幻灯片和演示视频均上传 Canvas，检查播放与版本。
- [ ] 记录问答及建议，落实到最终成果，保留修改位置和复核结果。
- [ ] **2027-01-01 19:00 前**，在 Canvas 提交全部九项、代码和设计文件，核对仓库可访问、运行说明可复现、提交回执可查。
