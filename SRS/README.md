# LeaseGuard 原型开发文档

这个分支保存实现租安 LeaseGuard 原型所需的文档，只有一个顶层目录 `SRS/`。文档来自原仓库的需求规格和后续设计说明，旧实现、课程材料、评审与决策过程没有带过来。原仓库的 `main` 分支仍保留完整历史，需要查旧图、旧实现或交付材料时可以切回去。

本分支的提交没有父提交。除 `assets/brand/` 下的商标图片外，其余文件均为 Markdown；原有流程图已改成文档内的 Mermaid 代码。SRS 中的界面截图没有带入，界面要求和合成文案已用文字保留。

## 先看什么

刚开始实现时，先读[使用场景](requirements/01_scenario.md)和[业务与角色概览](requirements/02_business-and-roles.md)，了解租客从签约前到争议处理会经历什么。随后按要实现的业务阅读合同审查、入住存证、退租押金核算或争议材料文档。每份业务文档已经把流程、用例、功能要求、界面交互和例外放在一起。

共同界面规则、账户与数据、通知以及 Agent 边界见[跨业务规则与系统控制](requirements/09_shared-behaviors-and-controls.md)。确定页面和交互时，还可以对照[界面设计](design/ui-design.md)、[界面参考](design/interface-reference.md)与[合成案件数据](design/sample-case.md)。需要核对前后端的状态与版本流转时，直接看[领域模型](design/domain-model.md)和[领域模型图](design/domain-diagrams.md)。

## 文档索引

| 文档 | 内容 |
|---|---|
| [使用场景](requirements/01_scenario.md) | 租客问题、租赁各阶段、MVP 边界与运行前提 |
| [业务与角色概览](requirements/02_business-and-roles.md) | 四项主要业务、支撑活动、参与者和外部对象 |
| [合同审查](requirements/03_contract-review.md) | 风险识别、风险卡、条款解释、修订函与相关界面 |
| [入住存证](requirements/04_move-in-evidence.md) | 核验清单、媒体处理、哈希归档、缺口补拍与导出 |
| [退租押金核算](requirements/05_deposit-reconciliation.md) | 房东主张、合同与证据对照、参考返还区间及人工复核入口 |
| [争议材料](requirements/06_dispute-materials.md) | 通道材料、事实时间线、时效日历、确认导出与提交边界 |
| [人工复核与交接](requirements/07_legal-review-and-handoff.md) | 复核触发、任务状态、顾问工作台与租客采纳 |
| [规则库运营](requirements/08_rule-operations.md) | 规则编辑、标注回归、审批、灰度与回滚 |
| [跨业务规则与系统控制](requirements/09_shared-behaviors-and-controls.md) | 账户权限、个人数据、通知、Agent 边界、授权记录与共同界面 |
| [质量属性与运行约束](requirements/10_quality-and-constraints.md) | 可用性、性能、可靠性、安全、隐私、可维护性与 AI 质量目标 |
| [术语表](requirements/11_glossary.md) | 押金、存证、核算、规则版本、自主等级等固定称呼 |
| [系统架构](design/architecture.md) | 逻辑、部署、技术、Agent 边界、质量目标与执行约束 |
| [架构图](design/architecture-diagrams.md) | 7 张 Mermaid 架构图，覆盖 C4、部署、出域与业务职责 |
| [领域模型](design/domain-model.md) | 案件、存证、核算、材料与交接对象的职责及生命周期约束 |
| [领域模型图](design/domain-diagrams.md) | 11 张 Mermaid 图，包括类图、时序图和状态机 |
| [需求变更](design/requirement-changes.md) | 后续设计相对 SRS 的 14 条需求变更及追溯 |
| [界面设计](design/ui-design.md) | 线路状态、确认失效规则、失败恢复与移动端要求 |
| [界面参考](design/interface-reference.md) | 视觉基线、十屏职责、闸机式确认和无障碍要求 |
| [合成案件数据](design/sample-case.md) | 统一示例案件、六条风险、确认文案、状态文案与补证回放数据 |
| [商标与品牌图片](assets/brand/README.md) | 标识构成、图片尺寸、使用场景与概念稿状态 |

SRS 是较早的需求基线，[需求变更](design/requirement-changes.md)记录了后续设计中的调整和要求精化。例如可用性、预算口径、删除优先级、规则版本与补证后的确认失效在不同文档中的表述不完全相同。这些差异按原稿保留，本文档不替它们选定实现口径。动手实现前，应把受影响的条目列出来，由团队确认以哪一条为准。

## 文档之外的资料

界面截图、旧 HTML 原型、PlantUML 源文件、PNG 模型图、PDF、DOCX、PPT 和现有代码都在 `main`。本分支只保留文字口径与 Mermaid 表达。如需查看旧样张或历史交付材料，请从 `main` 取出，不要把它们直接拷回本分支。
