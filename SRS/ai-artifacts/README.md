# AI 工件说明 AI Artifacts

本目录保存 SRS 阶段使用 AI 工具的可复现工件，配合第 11 章「AI 工具反思」使用。

| 类别 | 内容 | 位置 |
|---|---|---|
| 事实底座与规范 | v2.0 canon（事实、口径、图表编号、写作规范）、旧 brief/outline | `../_shared/v2-canon.md`、`../_shared/brief.md`、`../_shared/outline.md` |
| 提示词 / 任务书 | 共享事实底座、章节大纲、工作流任务书、评审清单 | `prompts/` |
| 图表源 | PlantUML、HTML/CSS 自制图 | `../models/puml/`、`../models/figs/` |
| 原型源 | 7 屏 HTML/CSS 与设计 token | `../mockups/html/`、`../mockups/DESIGN.md` |
| 构建脚本 | Markdown→Word→PDF、图表渲染、结构检查、打包 | `../../tools/` |

## 工作流结构 Workflow Structure

- **v1.0/v1.1**：Lead + 7 个专用工作流（strategist / modeller / spec / mockups / idea / reviewer / toolsmith），共享 `../_shared/brief.md` 与 `outline.md`。
- **v2.0 精简重构（2026-10-29）**：Lead + 4 个并行重写工作流（第 2–4 章、第 5 章与附录 A/B、第 6–8 章、建模与原型）＋ 1 个独立 QA 一致性审计；共享 `../_shared/v2-canon.md`。产出为当前 SRS v2.0 与《建模文件 v2.0》。

> 说明：以上为任务书整理版（保留角色、输入、交付物、硬性约束与质量门），不是逐字聊天记录。使用模型：deepseek-v4.1-flash（DeepSeek Harness）。

## 使用与核验 Use and Verification

- 复现方式：将 `prompts/` 任务书与 `../_shared/v2-canon.md` 一并提供给模型，可得到同类草稿；图表与文档需运行 `tools/` 下脚本重建。
- 核验方式：所有 AI 输出必须经「法条原文核对 + 数据来源核对 + 交叉评审 + 可执行构建检查」四层验证（见第 11.4 节）；v2.0 另设独立 QA 做跨章一致性审计（`../review/audit-v1-findings.md`、`audit-v2-report.md`）。
- 限制：提示词与工件不包含任何真实个人信息；示例合同与数据均为合成或脱敏。
