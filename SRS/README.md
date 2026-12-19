# LeaseGuard 原型开发文档

这个分支保存实现租安 LeaseGuard 原型所需的文档，只有一个顶层目录 `SRS/`。文档来自原仓库的需求规格和后续设计说明，旧实现、课程材料、评审与决策过程没有带过来。原仓库的 `main` 分支仍保留完整历史，需要查旧图、旧实现或交付材料时可以切回去。

本分支的提交没有父提交。除 `assets/brand/` 下的商标图片外，其余文件均为 Markdown；原有流程图已改成文档内的 Mermaid 代码。SRS 中的界面截图没有带入，界面要求和合成文案已用文字保留。

## 先看什么

如果刚开始实现，可以先读[范围与目标](requirements/01_scope-and-goals.md)，了解产品处理哪四类租房任务。随后对照[用例](requirements/02_use-cases.md)和[功能需求](requirements/06_functional-requirements.md)划出首个版本的范围。

确定页面和交互时，阅读[界面设计](design/ui-design.md)、[界面参考](design/interface-reference.md)与[合成案件数据](design/sample-case.md)。需要核对前后端的状态与版本流转时，直接看[领域模型](design/domain-model.md)和[领域模型图](design/domain-diagrams.md)。

## 文档索引

| 文档 | 内容 |
|---|---|
| [范围与目标](requirements/01_scope-and-goals.md) | 产品问题、MVP 边界、用户、运行约束与假设 |
| [用例与业务流程](requirements/02_use-cases.md) | 16 个用例、7 组详细规格、异常流与需求追溯 |
| [业务流程与用例图](requirements/03_workflow-diagrams.md) | 12 张 Mermaid 业务图，覆盖上下文、用例、活动流程、交接和规则发布 |
| [术语表](requirements/04_glossary.md) | 押金、存证、核算、规则版本、自主等级等术语 |
| [质量与约束](requirements/05_quality-and-constraints.md) | 可用性、性能、可靠性、安全、隐私与 Agent 专项约束 |
| [功能需求](requirements/06_functional-requirements.md) | 48 条 EARS 功能需求及优先级、关联用例 |
| [授权记录](requirements/07_agency-record.md) | A0 至 A3 的定义与 13 条委托动作的监督、降级要求 |
| [界面需求](requirements/08_ui-requirements.md) | 七屏界面的职责、风险卡、存证、核算、交接和文案规则 |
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
