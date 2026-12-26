# 租安 LeaseGuard SRS

2026-11-16 完成全文可读性修订：主 PDF **80 页**，15 张图、49 张表，保留 11 个规定章节与附录 A。此前的 37 页精简版和 74 页基线保留在 git 历史与 `.local/archive/`；本次以完整句子与可检验说明为主，篇幅由内容决定。

修订记录见 [本次可读性修订](review/readability-revision-2026-11-16.md)。结构检查 PASS 17 / WARN 1 / FAIL 0；WARN 是中文引言与原文 400–800 words 的计数口径。

## 交付件

| 文件 | 内容 |
|---|---|
| LeaseGuard-SRS-v2.0.pdf、.docx | 80 页 PDF 阅读版；15 张图、49 张表；16 个用例、7 组详规、22 个术语、48 条 FR、7 屏 LeaseLine 界面 |
| LeaseGuard-建模文件-v2.0.pdf | 独立建模文件，22 图及来源索引；其中 15 图进入主文档，其余作补充 |
| 本目录（`SRS/`） | PDF 与 DOCX 随仓库入库；源包与提交说明在本机 `.local/dist-srs/` |
| supporting/agency-record.md | 原附录 B 的授权理由记录，移出主文档，保留追溯 |

甘特图与旅程图保留在建模文件作补充；SRS 正文只用上下文、用例、活动、定位与界面图。历史评审保留原记录。

## 作业覆盖

| 章 | 内容 |
|---|---|
| 1–2 | 目录；问题、范围、用户、约束与反馈变化 |
| 3–4 | 目标与举措、SWOT/TOWS；发布、迭代与里程碑 |
| 5 | 全部 UC 简述、七组详规、两张用例图、四段活动图、输入和工具、人工交接 |
| 6–7 | 22 个术语；常规与 AI 专项 NFR、测量和验证计划 |
| 8 | 七屏 LeaseLine 界面与简述、用例映射；完整十屏见 Design |
| 9 | 两篇论文及两部法规，逐条 30–60 words 注释 |
| 10–11 | 成员职责归纳；AI 六项披露与核验 |
| A | 48 条 FR 及关联 UC，保留 Part II 追溯 |

课程未规定总页数、48 条 FR、13 条授权记录或固定图表数量。内部旧篇幅预算不再控制主文档。

## 唯一行为口径

- 四类业务阈值命中即自动创建内部任务（A2），无需先确认；顾问接单、处理、租客采纳分别记录。48 h 是接单目标。
- 当前内容确认后才可导出，租客自行发送和提交；确认不能开启代发、代提交、付款等禁止动作。
- 输入处理失败须标注未审查范围；只有解释失败且规则输入完整时才可保留规则结果。
- 需求数值均为规划目标。供应商条件未落实前只用合成数据；模拟时间记录不是第三方可信时间戳。
- Part II 的需求调整仍以 2026-10-29 SRS 归档为原始对照，本次不改动 Design 或 PPT。

## 构建

```bash
python3 tools/build_fallback.py
python3 tools/check_srs.py
bash tools/render_puml.sh
bash tools/make_submission_zip.sh
```

依赖 Python（python-docx）、LibreOffice、Poppler；PlantUML 渲染另需 Java。主构建器使用 tools/design-fontconfig.conf 的共享字体配置，保留真实 HOME，并通过独立 UserInstallation 隔离 LibreOffice，避免中文字体丢失。

独立模型的生成方法见 [模型源说明](models/MODELLING.md) 第四节。当前源包中的源文件和 PNG 均已更新；重新截图时须确认浏览器进程成功，不以旧 PNG 存在判断截图成功。

---

# 应用需求与设计（app/）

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
