# AI 工件说明 AI Artifacts

本目录保存 SRS 阶段使用 AI 工具的可复现工件，配合第 11 章「AI 工具反思」使用。工件分为四类：

| 类别 | 内容 | 位置 |
|---|---|---|
| 提示词 / 任务书 | 共享事实底座、章节大纲、7 个工作流的任务书、评审清单 | `prompts/` |
| 图表源 | PlantUML 用例图、活动图、时序图 | `../models/puml/` |
| 原型源 | 7 屏 HTML/CSS 与设计 token | `../mockups/html/`、`../mockups/DESIGN.md` |
| 构建脚本 | Markdown→Word→PDF、图表渲染、结构检查 | `../../tools/` |

## 工作流结构 Workflow Structure

SRS 阶段采用「Lead + 7 个专用工作流」的多智能体协作方式，所有工作流共享同一份事实底座（`../_shared/brief.md`）与章节方案（`../_shared/outline.md`），以避免术语、编号与指标漂移：

| 工作流 | 职责 | 主要产出 | 提示词 |
|---|---|---|---|
| Lead（主线） | 事实底座、封面/说明/文献/贡献/AI 反思/风险登记册/反馈日志、统稿与构建、审核报告 | 第 0、1、9、10、11 章、附录 E/H、最终 docx/pdf | `prompts/02-lead.md` |
| toolsmith | 文档与图表构建管线 | `tools/*` | `prompts/03-toolsmith.md` |
| strategist | 第 2/3/4 章与附录 G | 引言、战略、路线图、人物志/旅程图 | `prompts/04-strategist.md` |
| modeller | 第 5 章与附录 C/F | 用例与流程模型、数据字典、敏捷工件 | `prompts/05-modeller.md` |
| spec | 第 6/7 章与附录 A/B/D | 术语、NFR、EARS 需求、授权记录、业务规则 | `prompts/06-spec.md` |
| mockups | 第 8 章与 7 屏原型 | UI 原型 HTML/PNG、设计说明、可用性计划 | `prompts/07-mockups.md` |
| idea | IDEA v2（第 4 页 AI 工具使用） | 4 页 PDF、page4.svg、提示词记录 | `prompts/08-idea.md` |
| reviewer | 独立评审 | 合规清单、rubric、问题清单 | `prompts/09-reviewer.md` |

> 说明：以上为任务书整理版（保留角色、输入、交付物、硬性约束与质量门），不是逐字聊天记录；实际执行中的多轮修正未逐条收录。使用模型：deepseek-v4.1-flash（DeepSeek Harness）。

## 使用与核验 Use and Verification

- 复现方式：将 `prompts/` 中的任务书与 `../_shared/brief.md`、`../_shared/outline.md` 一并提供给模型，即可得到同类草稿；图表与文档需运行 `tools/` 下脚本重建。
- 核验方式：所有 AI 输出必须经「法条原文核对 + 数据来源核对 + 三人交叉评审 + 可执行构建检查」四层验证（见第 11.4 节）。
- 限制：提示词与工件不包含任何真实个人信息；示例合同与数据均为合成或脱敏。
