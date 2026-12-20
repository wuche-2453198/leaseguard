# LeaseGuard 原型开发文档

仓库的 `SRS/` 保存需求、设计、示例和品牌说明，`app/` 保存可运行的 LeaseGuard 原型。`prototype` 分支保留了实现原型需要的内容；旧实现、课程材料、评审与决策过程留在原仓库历史中，需要查旧图或历史交付材料时可以从 `main` 查阅。

除 `SRS/assets/brand/` 下的商标概念图片外，文档和软件仓库以文本文件为主；`app/public/media/` 另有进入页、登录页与空状态使用的 Pexels 装饰示意图（来源、许可与「装饰示意图 · 非案件证据／非案件材料」说明见 [`app/public/media/CREDITS.md`](../app/public/media/CREDITS.md)）。原有流程图已改成 Mermaid 代码，界面截图没有带入，界面要求和合成文案已用文字保留。

## 先看什么

先读[使用场景](requirements/01_scenario.md)和[业务与角色概览](requirements/02_business-and-roles.md)，了解租客从签约前到争议处理会经历什么。随后按需要查看合同审查、入住存证、退租押金核算、争议材料、人工交接和规则运营文档。

要了解当前软件到底实现了什么，直接读[当前软件版本与实现状态](design/implementation-status.md)。这份文档列出当前依赖版本、运行结构、数据库表、接口范围、命令和未实现项。运行与安装步骤见 [`app/README.md`](../app/README.md)。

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
| [系统架构](design/architecture.md) | 当前运行的组件、任务处理、权限边界和生产目标 |
| [架构图](design/architecture-diagrams.md) | 当前版本的上下文、容器、合同流程、部署、数据边界和业务职责图 |
| [领域模型](design/domain-model.md) | 案件、存证、核算、材料与交接对象的概念约束 |
| [领域模型图](design/domain-diagrams.md) | 概念类图、时序图与状态机，用来说明领域规则 |
| [当前软件版本与实现状态](design/implementation-status.md) | 实际版本、接口、数据表、流程、命令、测试与未实现项 |
| [需求变更](design/requirement-changes.md) | 相对早期 SRS 的设计调整及追溯 |
| [界面设计](design/ui-design.md) | 线路状态、确认失效规则、失败恢复与移动端要求 |
| [界面参考](design/interface-reference.md) | 视觉基线、页面职责、确认规则和无障碍要求 |
| [合成案件数据](design/sample-case.md) | 统一示例案件、确认文案、状态文案与补证回放数据 |
| [商标与品牌图片](assets/brand/README.md) | 标识构成、图片尺寸、使用场景与概念稿状态 |

## 文档关系

`requirements/` 是产品需求基线，保留 Must、Should 目标、质量指标和生产边界。`design/requirement-changes.md` 记录对早期口径的调整，已经解决的分歧直接反映在需求和设计正文中。

`design/architecture.md` 与 `design/architecture-diagrams.md` 描述当前原型，并把尚未实现的生产方案单列。`design/domain-model.md` 和 `design/domain-diagrams.md` 说明领域对象应满足的约束，实际数据库映射以 `design/implementation-status.md` 为准。

## 历史资料

界面截图、旧 HTML 原型、PlantUML 源文件、PNG 模型图、PDF、DOCX 和 PPT 等交付材料保留在原仓库的 `main` 分支。当前 `prototype` 分支只保留文本口径、Mermaid 图、商标图片和现版软件。
