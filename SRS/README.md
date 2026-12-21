# 租安需求与设计

先看[实现状态](design/implementation-status.md)，了解原型现在能完成哪些操作。安装与启动见[运行指南](../app/README.md)。下列需求文档中的质量指标、正式部署方式和验收条件是产品目标。

## 业务需求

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

## 设计与实现

| 文档 | 内容 |
|---|---|
| [租安技术手册](design/technical-guide.md) | 技术选型与设计理由、[系统总图](assets/architecture/leaseguard.svg)、按功能划分的后端接口与 Agent 编排 |
| [系统架构](design/architecture.md) | 当前运行的组件、任务处理、权限边界和生产目标 |
| [架构图](design/architecture-diagrams.md) | 当前版本的上下文、容器、合同流程、部署、数据边界和业务职责图 |
| [领域模型](design/domain-model.md) | 案件、存证、核算、材料与交接对象的概念约束 |
| [领域模型图](design/domain-diagrams.md) | 概念类图、时序图与状态机，用来说明领域规则 |
| [当前软件版本与实现状态](design/implementation-status.md) | 已实现的流程、接口、数据表和限制 |
| [需求变更](design/requirement-changes.md) | 相对早期 SRS 的设计调整及追溯 |
| [界面设计](design/ui-design.md) | 页面状态、确认规则、配色和无障碍要求 |
| [商标与品牌图片](assets/brand/README.md) | 标识构成、图片尺寸、使用场景与概念稿状态 |
