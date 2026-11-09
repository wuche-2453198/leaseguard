# 3 设计模型 Design Models

本章用 7 张图把架构决策落成可检查的模型：3 张类图切片（CLS-01/02/04）、2 张用例实现顺序图（SEQ-01/02）、2 张状态机（STM-02/03），并给出 16 条领域不变量与契约接缝。完整 11 图版本与源文件见独立《设计模型文件》；图源在 `models/puml/domain/`，PNG 在 `models/png/domain/`。

## 3.1 领域模型总览

设计以 **Case 为一致性边界**：聚合内保证不变量与事务一致性，聚合间只以聚合根 ID、不可变快照或域事件引用。12 个聚合根见表 3-1；`DeadlineCalendar` 按本版口径建模为 Case 内实体，避免时效日历脱离案件单独变更。

表 3-1 12 个聚合根与模型归属

| 聚合根 | 切片 | 生命周期与核心边界 |
|---|---|---|
| Case 案件 | CLS-01 | 十态闭环；进入审查即冻结规则版本 |
| Contract 合同 | CLS-01 | 页/条款/要素归属；原件不出域 |
| EvidencePack 存证包 | CLS-01 | 只追加，100% 哈希，失败阻断导出 |
| HandoverChecklist 交割清单 | CLS-01 | 清单项与存证项一一对应 |
| RiskCard 风险卡 | CLS-02 | 含定位/依据/改法/置信度 |
| RevisionLetter 修订函 | CLS-02 | 逐条确认后才可导出 |
| RuleLibrary/RuleVersion 规则库/版本 | CLS-02 | 发布后不可改写，可灰度与回滚 |
| DepositReconciliation 押金核算 | CLS-03 | 三列对照，结果为 A0 仅建议 |
| DisputePacket 争议材料包 | CLS-03 | 只生成不代提交（无 Submitted） |
| HandoverTask 人工交接任务 | CLS-04 | 四阈值自动建单，48 h 接单 |
| Account 账户 | CLS-04 | RBAC + 案件级 ACL，同意与自主策略 |
| DeletionRequest 删除请求 | CLS-04 | ≤15 个工作日删除，争议保留例外 |

**记法约定**：`«AR»` 聚合根、`«Entity»` 聚合内实体、`«VO»` 值对象、`«EN»` 枚举、`«Service»` 无状态服务；组合表示随根校验，聚合表示引用不级联删除，虚线为依赖。类图只列关键属性，不画 getter/setter，不作数据库 DDL 承诺。

## 3.2 结构模型：3 张类图切片

主文档保留 CLS-01、CLS-02、CLS-04（分别含 14、15、15 个类），覆盖案件与存证、审查与规则、自治与平台；CLS-03 核算与材料切片及另外 4 张图见独立《设计模型文件》。

### 3.2.1 CLS-01 案件与存证链

![图 CLS-01 案件与存证链类图](models/png/domain/CLS-01-case-evidence.png)

图 CLS-01 回答「案件与证据的权威边界在哪」。Case 是生命周期、权限与规则版本冻结的根，Contract 连同页面、条款与要素归入合同聚合，ClauseLocator 保证「页 + 片段」可回链。EvidencePack 只追加，每个证据项 100% 绑定 Hash256 与 TimestampAttestation，EvidenceGap 通过 ChecklistItem 指回必拍项；跨切片只用聚合根 ID 引用，原图仅以本地 ObjectRef 表示（INV-01/04/05）。切片不画风险卡与核算对象，因为它们各有独立生命周期，跨切片只用根 ID 引用。

### 3.2.2 CLS-02 审查与规则

![图 CLS-02 审查与规则类图](models/png/domain/CLS-02-review-rule.png)

图 CLS-02 回答「风险结论凭什么可信」。RiskCard 组合已核验的 LegalBasisRef 并回指生成时的 RuleVersion；RuleLibrary 管理版本序列与隔离提案，RuleVersion 组合 Rule 与不可变 RuleSetSnapshot，发布前必须关联 RegressionReport 与冻结回归集。RuleMatchingService 只读快照比对，RiskCardComposer 负责缺依据降级，LegalBasisValidator 拒绝幻觉条号（INV-02/03）。规则发布后不可改写，旧案件继续引用旧版本，因此规则库是唯一事实源。

### 3.2.3 CLS-04 自治、交接与平台

![图 CLS-04 自治、交接与平台类图](models/png/domain/CLS-04-autonomy-platform.png)

图 CLS-04 回答「自治与治理如何被约束」。Account 组合角色、同意与自主策略，ActionCatalog 把动作映射到 AutonomyLevel，A3 项 `immutable=true` 且 `switchable=false`，因此无开启入口；HandoverTask 组合不可变 CaseSnapshot、ReviewOpinion 与 AdoptionDecision，创建由阈值评估自动完成，状态与耗时写 AuditEvent，TaskRun 记录 ≤8 步 / ≤60k 的计量，超限触发交接；DeletionRequest 绑定 15 个工作日删除与审计去标识化（INV-06/07/12/13）。切片边界：CostRecord 等可观测台账见第 1 章。

## 3.3 交互模型：2 张用例实现顺序图

主文档保留 SEQ-01、SEQ-02（审查与核算），SEQ-03 争议交接与 SEQ-04 规则发布见独立《设计模型文件》。

### 3.3.1 SEQ-01 合同审查（UC-02/03/04）

![图 SEQ-01 合同审查用例实现顺序图](models/png/domain/SEQ-01-contract-review.png)

图 SEQ-01 把合同审查实现为可审计管线。参与对象为 CaseApp、GuardrailChain、Orchestrator、ToolRegistry 与各工具服务；职责上应用服务管事务与幂等，编排器只持引用与预算，工具经 ToolRegistry 统一调用。消息顺序为 createReviewCase→check→ocr_extract→clause_extract→rule_match→compose→save；处理上本地 OCR 后才出域，低置信页只标「需人工确认」，每步写 TaskRun 与审计并受 ≤8 步、≤60k token 预算约束；类关系为 Case◆—Contract、RiskCard◆—LegalBasisRef、规则版本只读引用（INV-01/09/10/15）。

### 3.3.2 SEQ-02 退租押金核算（UC-08/09）

![图 SEQ-02 退租押金核算用例实现顺序图](models/png/domain/SEQ-02-deposit-reconciliation.png)

图 SEQ-02 把退租核算实现为「提取—比对—核算—确认」。参与对象为 DepositApp、Orchestrator、LLM 网关、RuleMatchingService、DepositCalculator、HandoffTriggerEvaluator 与仓储；消息为 startRecon→run→clause_extract→rule_match→deposit_calc→queryEvidence→evaluate→confirm。处理上核算服务只读存证、缺依据只标「依据不足」，应退金额为 A0 仅建议、未确认不写入材料；¥5,000 等阈值命中即自动创建交接（A2），对应 STM-02 的 Created；缺件与金额冲突并列展示，金额确认（A1）后才允许进入材料包。

## 3.4 行为模型：2 张状态机

Case 的十态迁移（Draft→…→Closed→Deleting→Deleted，即 STM-01）在表 3-1 与 CLS-01 中说明；主文档只保留最易写错的 HandoverTask 与 RuleVersion。

### 3.4.1 STM-02 HandoverTask 状态机

![图 STM-02 HandoverTask 状态机](models/png/domain/STM-02-handover-task.png)

图 STM-02 覆盖人工交接全周期：四阈值（>¥5,000、诉讼或仲裁、用户主动、低置信且高风险）任一命中即 Created 并立即 Notified（A2 授权内自动、可撤回，创建前不得要求确认）；接单前可 Withdrawn，超 48 h 未接单 Escalated，队列不可用则 Failed 但保留请求。顾问接单后 InReview，越界意见退回 Returned，回填完成进入 AwaitingAdoption，租客采纳或拒绝为 A1 确认后执行（INV-07/12）。

### 3.4.2 STM-03 RuleVersion 状态机

![图 STM-03 RuleVersion 状态机](models/png/domain/STM-03-rule-version.png)

图 STM-03 约束规则版本单向前进：Draft→Validated→RegressionPassed→Gray→Released，未过门禁（高风险 recall ≥95%、macro-F1 ≥0.85）不得进入 Gray；Released 后不可改写，只能被新版本 Deprecated 或因异常 RolledBack（≤30 min，A2）。灰度与回滚为 A2、审批与发布为 A1；运行时只读已发布快照，旧案件保留生成时版本（INV-01/02）；灰度快照只替换部分流量，回滚以版本为单位，任何「先发布后补评测」的实现都会被状态挡住。

### 3.4.3 DisputePacket 无 Submitted 状态 = A3 的架构级证明

表 3-2 列出 DisputePacket 的全部状态与允许动作：集合中没有 Submitted、Adjudicated、Paid，也没有代提交动作，导出只返回文件。这正是 NFR-A-09 / INV-06「A3 永久禁用、无 API、无 UI、无状态」最省力的证明——评审只要检查状态机与接口清单，就能确认 A3 不存在可达路径；它与 CLS-04 中 ActionCatalog 的 A3 不可开启互证。

表 3-2 DisputePacket 状态集合与动作边界

| 状态 | 允许动作 | 对外副作用 |
|---|---|---|
| Draft | 选通道、汇总时间线 | 无 |
| Assembling | 生成目录、草稿、清单 | 无（仅草稿） |
| CompletenessChecked | 标缺口、列缺件 | 无 |
| Confirmed | 租客逐项确认（A1） | 无 |
| Exported | 导出下载材料包 | 文件落盘，由租客自行提交 |

## 3.5 领域不变量 INV-01～16

表 3-3 给出编号、可验证表述与模型落点；测试口径与验收方法见第 4 章与第 6 章。

表 3-3 领域不变量与模型落点

| ID | 不变量（≤20 字） | 模型落点 |
|---|---|---|
| INV-01 | 结果只依赖生成时冻结的规则版本 | CLS-01、STM-03 |
| INV-02 | 未过回归门禁的规则版本不得发布 | STM-03 |
| INV-03 | 风险卡须含定位/条号/改法；缺依据不改 | CLS-02、SEQ-01 |
| INV-04 | 原件永不出域，脱敏失败即阻断 | CLS-01、SEQ-01 |
| INV-05 | 存证项 100% 校验哈希，失败阻断导出 | CLS-01 |
| INV-06 | 对外动作逐项确认；A3 执行次数为零 | CLS-04、3.4.3 |
| INV-07 | 四阈值任一命中即自动建单并通知 | STM-02 |
| INV-08 | 单任务 ≤8 步/≤60k token，超限降级 | SEQ-01 |
| INV-09 | 外部文本指令不改变提示、白名单与流程 | SEQ-01 |
| INV-10 | 仅 8 个白名单工具可产生副作用 | TOOL-01 |
| INV-11 | 越权访问 100% 拒绝并写审计 | CLS-04 |
| INV-12 | 六类事件不可篡改审计，保存 ≥1 年 | CLS-04 |
| INV-13 | 删除 ≤15 个工作日；默认保留 3 年 | CLS-04、STM-02 |
| INV-14 | 未约定返还时间只提示补全，不称法定 | SEQ-02 |
| INV-15 | 重复提交复用结果或返回进行中 | SEQ-01 |
| INV-16 | 通知失败重试 ≤3 次后回退站内信 | CLS-04 |

## 3.6 模型与契约接缝

8 个工具的 schema、副作用与失败降级见第 1 章表 1-6（TOOL-01），本节只给工具→领域对象映射（表 3-4）。条款定位契约 CLAUSE-01 的 8 个字段见表 3-5：上层 8 步只认这些字段，换 OCR 引擎不改业务。

表 3-4 8 工具与领域对象映射

| 工具 | 作用对象 | 等级 |
|---|---|---|
| `ocr_extract` | ContractPage、ClauseLocator（CLS-01） | A2 |
| `clause_extract` | Clause、StructuredField（CLS-01） | A2 |
| `rule_match` | Rule、RuleSetSnapshot、RiskCard（CLS-02） | A2 |
| `evidence_hash` | EvidenceItem、Hash256、TimestampAttestation（CLS-01） | A2 |
| `deposit_calc` | DepositReconciliation、RefundEstimate（CLS-03） | A2（结果 A0） |
| `doc_generate` | RevisionLetter、DocumentDraft（CLS-02/03） | A2（导出 A1） |
| `notice_send` | Notification、DeadlineItem | A2（首次 A1） |
| `human_handoff` | HandoverTask、CaseSnapshot（CLS-04） | A2 |

表 3-5 条款定位契约 CLAUSE-01

| 字段 | 含义与约束 |
|---|---|
| `clause_id` | 条款唯一标识，案件内稳定 |
| `text` | 条款文本；脱敏后进入抽取 |
| `page` | 页码，与 ContractPage 对应 |
| `bbox` | 版式位置框；失败降级为页码 + 片段 |
| `reading_order` | 阅读顺序，处理双栏/表格排版 |
| `engine` | OCR 引擎：PP-StructureV3 主、Docling 备 |
| `engine_version` | 引擎版本，用于归因与回归基线 |
| `ocr_conf` | 页/块置信度，低于阈值标人工确认 |

## 3.7 模型—需求追溯

表 3-6 把保留的 7 张图追溯到用例与关键需求，作为第 4 章变更追溯与第 6 章验证矩阵的模型侧依据。

表 3-6 模型—用例—需求追溯

| 图号 | 主要 UC | 关键 FR/NFR |
|---|---|---|
| CLS-01 | UC-02、06、07 | FR-CR-01–04、FR-EV-01–06、NFR-R-03 |
| CLS-02 | UC-03、04、05、15 | FR-CR-05–08、FR-RL-01–05、NFR-A-11 |
| CLS-04 | UC-11、13、14、16 | FR-AC-02–06、NFR-A-09/10 |
| SEQ-01 | UC-02/03/04 | FR-AG-01/06/07、NFR-P-01 |
| SEQ-02 | UC-08/09 | FR-DR-02–05、NFR-A-10 |
| STM-02 | UC-11/16 | NFR-A-10、NFR-S-04 |
| STM-03 | UC-15 | FR-RL-01–05、NFR-M-02 |

## 3.8 本章不建模的内容

- **不重复 SRS 活动图**：SRS 图 5-5～5-8 描述业务流程，本章顺序图只表达对象消息与守卫插入点。
- **不画 UI 与交互稿**：屏幕、375 px 规则与 A1 确认组件见第 5 章。
- **不写 DDL 与接口 schema**：类图属性是设计建议，不作建表脚本；工具契约见第 1 章 TOOL-01，定位契约见 3.6。
