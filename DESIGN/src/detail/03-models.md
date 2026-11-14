# 3 设计模型 Design Models

本章把第 1 章的分层结构与第 2 章的关键决策落成可检查的领域模型：4 张类图切片（`CLS-01`～`CLS-04`）回答「系统由哪些关键抽象组成、职责怎么分」，4 张用例实现顺序图（`SEQ-01`～`SEQ-04`）回答「关键用例如何由对象协作完成」，3 张状态机（`STM-01`～`STM-03`）回答「哪些状态迁移被允许、哪些被禁止」。全部图源在 `models/puml/domain/`，PNG 在 `models/png/domain/`；每张图配 150–250 字叙述，并给出「参与对象→职责→消息→处理→类关系」五步说明（对齐讲义 L5 p42 的 Use-Case Realization 五步法）。

## 3.1 领域模型总览

### 3.1.1 12 个聚合根与建模边界

设计以 **Case 为一致性边界**：聚合内部保证不变量与事务一致性，聚合之间只通过聚合根 ID、不可变快照或域事件引用，不共享可变状态。这与第 1 章「模块化单体 + 六边形」的边界一致——模块划分按限界上下文，事务划分按聚合。

表 3-1 给出 12 个聚合根、所属类图切片与生命周期模型；聚合内实体与值对象见 3.2 各图。`DeadlineCalendar` 按本版 12 聚合口径作为 **Case 聚合内实体**建模（其在目录中的候选聚合身份在设计中收口为实体，避免时效日历脱离案件单独变更）。

表 3-1 12 个聚合根与模型归属

| 聚合根 | 类图切片 | 生命周期/状态模型 | 核心职责 |
|---|---|---|---|
| Case 案件 | CLS-01 | STM-01 | 生命周期、规则版本冻结、案件级权限 |
| Contract 合同 | CLS-01 | 上传→OCR→抽取→命中（见 3.2.1） | 页、条款与结构化要素归属 |
| EvidencePack 存证包 | CLS-01 | 只追加，封包前校验完整性 | 证据项、缺口、SHA-256 与时间戳 |
| HandoverChecklist 交割清单 | CLS-01 | 导入→启用→归档 | 清单项与必拍要求 |
| RiskCard 风险卡 | CLS-02 | 生成→渲染→需复核→确认 | 风险结论、依据、改法与证据要求 |
| RevisionLetter 修订函 | CLS-02 | 草稿→逐条确认→已导出 | 原条款—建议表述—理由 |
| RuleLibrary / RuleVersion 规则库/版本 | CLS-02 | STM-03 | 版本序列、回归门禁、灰度与回滚 |
| DepositReconciliation 押金核算 | CLS-03 | 草稿→主张→核对→确认→被替代 | 三列对照、应退区间与口径 |
| DisputePacket 争议材料包 | CLS-03 | 见 3.4.4（无 Submitted） | 时间线、证据目录、文书草稿、提交清单 |
| HandoverTask 人工交接任务 | CLS-04 | STM-02 | 自动建单、通知、48 h 接单、采纳 |
| Account 账户 | CLS-04 | 注册→验证→活跃→停用→删除 | RBAC 角色、同意记录、自主策略 |
| DeletionRequest 删除请求 | CLS-04 | 请求→确认→执行→完成/保留 | 15 个工作日删除与争议保留例外 |

### 3.1.2 值对象与无状态服务

三处建模选择直接支撑第 1 章的架构决策：

- **值对象刻意化**：`Money`（分 + 币种 + 舍入口径）、`Confidence`（0–1 + 阈值标签）、`ClauseLocator`（页 + 片段 + 定位置信度）、`LegalBasisRef`（法规名 + 条号 + 版本 + 核验状态）、`Hash256`、`TimestampAttestation`、`CaseSnapshot`、`RuleSetSnapshot` 一律不可变、按值相等。这样「规则版本快照」「脱敏快照」「金额口径」不会因为某处 setter 而被就地改写。
- **无状态领域服务**：`RuleMatchingService`、`LegalBasisValidator`、`DepositCalculator` 等是确定性服务，`ClauseExtractionService`/`RiskCardComposer`/`DocumentComposer` 只在「LLM 生成」环节依赖模型；服务不持有案件状态，状态只在聚合与仓储中（ADR-02、ADR-03）。
- **不变量写在聚合上**：16 条领域不变量见 3.5，每条都给出「模型强制点」，避免不变量只存在于文档而无法在代码评审中追问。

### 3.1.3 模型清单与阅读顺序

表 3-2 列出本章 11 张图与它们回答的设计问题。建议阅读顺序：先 `CLS-01`→`CLS-04` 建立静态结构，再按需要看 `SEQ-01`～`SEQ-04` 的对象协作，最后用 `STM-01`～`STM-03` 检查状态边界。

表 3-2 本章图目录

| 图号 | 图名 | 类型 | 回答的设计问题 | 主要用例 |
|---|---|---|---|---|
| CLS-01 | 案件与存证链类图 | 类图切片 | 案件/合同/证据的权威边界与引用方式 | UC-02、06 |
| CLS-02 | 审查与规则类图 | 类图切片 | 风险结论、条号依据与规则版本的可信链 | UC-03、15 |
| CLS-03 | 核算与争议材料类图 | 类图切片 | 金额如何算清、材料如何只生成不代提交 | UC-08–10 |
| CLS-04 | 自治、交接与平台类图 | 类图切片 | A0–A3、人工交接与审计/删除如何被约束 | UC-11、13、14、16 |
| SEQ-01 | 合同审查用例实现 | 顺序图 | 一次审查的对象协作、守卫插入点与降级 | UC-02/03/04 |
| SEQ-02 | 退租押金核算用例实现 | 顺序图 | 三列对照、A0 结果与超阈值自动交接 | UC-08/09 |
| SEQ-03 | 争议材料与人工交接用例实现 | 顺序图 | A2 自动建单、A1 确认与无提交路径 | UC-10/11 |
| SEQ-04 | 规则发布与回归用例实现 | 顺序图 | 门禁、灰度、审批与回滚 | UC-15 |
| STM-01 | Case 状态机 | 状态机 | 案件生命周期与关闭/删除边界 | UC-02–13 |
| STM-02 | HandoverTask 状态机 | 状态机 | 自动建单、48 h 升级与接单前撤回 | UC-11/16 |
| STM-03 | RuleVersion 状态机 | 状态机 | 发布门禁、灰度和 ≤30 min 回滚 | UC-15 |

**记法约定**：类图用 `«AR»` 聚合根、`«Entity»` 聚合内实体、`«VO»` 值对象、`«EN»` 枚举、`«Service»` 无状态服务；实线菱形为组合、空心菱形为聚合、虚线箭头为依赖/引用。类框内只列关键属性，不画 getter/setter，也不作数据库 DDL 承诺；属性为设计建议，来源是 SRS 用例、附录 A 需求与 `SRS 表 6-1` 术语表。

## 3.2 结构模型：四张类图切片

四张切片按「案件与证据 / 审查与规则 / 核算与材料 / 自治与平台」切分，分别含 14、15、14、15 个类，刻意避免「一张全系统巨型类图」——课程要求的是关键抽象与职责清晰，而不是类数量。

### 3.2.1 CLS-01 案件与存证链

![图 CLS-01 案件与存证链类图](models/png/domain/CLS-01-case-evidence.png)

图 CLS-01 回答「案件与证据的权威边界在哪」。Case 是生命周期、权限与规则版本冻结的根，Contract 连同页面、条款与结构化要素归入合同聚合；条款定位用 ClauseLocator 保证「页 + 片段」可回链，Money 统一金额口径与舍入。EvidencePack 只追加，每个 EvidenceItem 100% 绑定 Hash256 与 TimestampAttestation；EvidenceGap 通过 ChecklistItem 指回交割清单的必拍项，缺项即缺口。切片不画 RiskCard 与核算对象，是因为它们各有独立生命周期，跨切片只用聚合根 ID 引用。组合表示随根一起校验，聚合表示引用而不级联删除；Case 进入 Reviewing 即冻结 ruleVersionId（INV-01），是「历史可复现」在结构上的落点。

**切片边界**：组合关系表示「被包含对象随聚合根一起校验/封存」，聚合表示「引用但不级联删除」；原图仅以本地 ObjectRef 表示，出域路径不包含图像字节（INV-04）。

### 3.2.2 CLS-02 审查与规则

![图 CLS-02 审查与规则类图](models/png/domain/CLS-02-review-rule.png)

图 CLS-02 回答「风险结论凭什么可信」。RiskCard 必须组合已核验的 LegalBasisRef 集合，并回指生成时的 RuleVersion；LegalBasisValidator 只允许条号来自版本化规则库，杜绝模型幻觉条号。RuleLibrary 管理版本序列与隔离分支上的 RuleChangeProposal，后者未发布前不影响线上；RuleVersion 组合 Rule 与不可变 RuleSetSnapshot，发布前必须关联 RegressionReport 与冻结的 LabeledRegressionSet，未过门禁不得进入 Released（INV-02）。RuleMatchingService 只读冻结快照做确定性比对，RiskCardComposer 负责「缺依据则不出改法」的降级（INV-03）；规则发布后不可改写，旧案件继续引用旧版本；规则库因此是唯一事实源。

**切片边界**：不画案件生命周期；MissingTerm 与 RiskCard 同批产出，但归属 Case 聚合，因此图中只以依赖关系表达。

### 3.2.3 CLS-03 核算与争议材料

![图 CLS-03 核算与争议材料类图](models/png/domain/CLS-03-deposit-dispute.png)

图 CLS-03 回答「钱如何被算清、材料如何只生成不代提交」。DepositReconciliation 组合 LandlordClaim、DeductionItem 与 RefundEstimate，三列对照逐条标注支持程度，应退区间与舍入口径只作 A0 建议；Money 在本切片重复出现，用于表达同一口径贯穿「主张—扣项—区间」。DisputePacket 组合事实时间线、证据目录、文书草稿与提交清单，并生成 DeadlineCalendar；三个服务中 DepositCalculator 与 DeadlineCalculator 为确定性计算，DocumentComposer 只产出带水印与免责声明的草稿。缺件只附缺口清单、不阻断导出。关键边界：材料包状态集合中没有 Submitted（见 3.4.4），对外提交在模型层就不存在。

**切片边界**：存证证据以聚合 ID 只读引用（CLS-01），不在本切片展开；Watermark 为跨切片值对象，不单独成类以免超 15 类上限。

### 3.2.4 CLS-04 自治、交接与平台

![图 CLS-04 自治、交接与平台类图](models/png/domain/CLS-04-autonomy-platform.png)

图 CLS-04 回答「自治、人工与平台治理如何被约束」。Account 组合 RoleAssignment（RBAC 四角色 + 案件级 ACL）、Consent 与 AutonomyPolicy；ActionCatalog 把每个动作映射到 AutonomyLevel，A3 项 immutable=true 且 switchable=false，因此不存在开启入口。HandoverTask 组合不可变 CaseSnapshot、ReviewOpinion 与 AdoptionDecision，创建由阈值评估自动完成，状态与耗时全部写 AuditEvent；TaskRun 记录 ≤8 步 / ≤60k 的计量，超限触发交接。DeletionRequest 与出域记录把删除权、隐私与审计绑定在同一模型里：15 个工作日内删完、审计去标识化保留 ≥1 年（INV-12/13）。切片边界：CostRecord、ToolInvocation、UserDataExport 属可观测台账，见第 1 章 TOOL-01 与第 2 章 ADR-12；审计与删除的保留期限可在同一张状态表中核对。

**切片边界**：A3 不是枚举里的普通成员，它在目录中被标注为禁用且不可切换；任何新增 A3 动作都会违反 INV-06 并被测试拒绝。

## 3.3 交互模型：四张用例实现顺序图

顺序图按「参与对象→职责→消息→处理→类关系」五步法组织，只表达设计级对象协作，不重复 SRS 的活动图（SRS 图 5-5～5-8 描述的是业务步骤）。四张图分别实现合同审查、退租核算、争议材料与人工交接、规则发布回归，覆盖四段 MVP 与治理闭环。

### 3.3.1 SEQ-01 合同审查用例实现（UC-02/03/04）

![图 SEQ-01 合同审查用例实现顺序图](models/png/domain/SEQ-01-contract-review.png)

图 SEQ-01 把 UC-02/03/04 实现为一次可审计的管线调用：应用服务先过护栏与幂等校验，编排器按固定计划调用 ocr_extract、clause_extract、rule_match 与组装步骤；本地 OCR 之后才经 EgressBuilder 出域，回到编排器的是脱敏抽取结果。低置信页只标「需人工确认」不阻断整案；每步写 TaskRun 与审计，预算守卫卡住 ≤8 步 / ≤60k token。与 SRS 图 5-5 的区别：本图不描述用户步骤，而描述对象之间的消息顺序、守卫插入点与失败降级点；所有工具调用都经 ToolRegistry，模型无法直连数据库或外网（INV-10）。

1. **参与对象**：租客、CaseApp、GuardrailChain、Orchestrator、ToolRegistry、本地 OCR、EgressBuilder、LLM 网关、RuleMatchingService、RiskCardComposer、CaseRepository（Web/API 门面在 C4-02 表达，本图从应用服务开始）。
2. **职责分配**：CaseApp 负责事务、幂等与权限；Orchestrator 只持引用与预算，不复制领域状态；GuardrailChain 负责授权与输入校验；工具经 ToolRegistry 统一调用。
3. **消息**：`createReviewCase`→`check`→`startReview`→`ocr_extract`→`clause_extract`→`rule_match`→`compose`→`save`；消息编号与图一致。
4. **处理**：OCR 低置信 → 页级标记；抽取/规则失败 → 降级规则结果并记审计；超步数/超 token → 降级或自动交接（第 1 章降级阶梯）。
5. **类关系**：Case ◇— Contract（独立聚合引用）、RiskCard ◆— LegalBasisRef、RuleVersion 被只读引用；使用建任务时已冻结的 `ruleVersionId`，保存结果不重新冻结（INV-01）。

### 3.3.2 SEQ-02 退租押金核算用例实现（UC-08/09）

![图 SEQ-02 退租押金核算用例实现顺序图](models/png/domain/SEQ-02-deposit-reconciliation.png)

图 SEQ-02 实现 UC-08/09：合同条款与房东主张先经抽取、规则匹配，再由押金核算服务逐条核对合同依据与存证证据，输出三列对照与应退区间（A0）；缺依据只标「依据不足」，不判断责任归属。核算服务只读存证，不改写证据；金额与路径未确认前不写入争议材料（A1）。交接评估在结果返回前执行，命中 ¥5,000、诉讼或仲裁、用户主动、低置信且高风险任一阈值即自动创建任务（A2）并通知，租客无需先确认——这正是 STM-02 的 Created 入口。

1. **参与对象**：租客、DepositApp、Orchestrator、EgressBuilder/LLM 网关、RuleMatchingService、DepositCalculator、CaseRepository、HandoffTriggerEvaluator。
2. **职责分配**：DepositApp 管理主张分批录入与确认；DepositCalculator 负责逐条核对与区间计算；HandoffTriggerEvaluator 只做阈值判定与去重，不负责建单内容。
3. **消息**：`startRecon`→`run`→`clause_extract`→`rule_match`→`deposit_calc`→`queryEvidence`→`evaluate`→`create HandoverTask`→`confirm`。
4. **处理**：缺依据/缺证据只标注不推断；金额冲突并列展示；中断保留已录主张，不输出未确认金额；阈值命中时建单与通知同步发生。
5. **类关系**：DepositReconciliation ◆— LandlordClaim/DeductionItem/RefundEstimate；HandoverTask ◆— CaseSnapshot；金额统一用 Money 值对象。

### 3.3.3 SEQ-03 争议材料与人工交接用例实现（UC-10/11）

![图 SEQ-03 争议材料与人工交接用例实现顺序图](models/png/domain/SEQ-03-dispute-handoff.png)

图 SEQ-03 实现 UC-10/11：材料包由事实时间线、证据目录、文书草稿与时效日历组装，doc_generate 只产出带版本水印的草稿；事实、金额、诉求逐项确认（A1）后才可导出，导出动作不产生任何提交。阈值命中或进入诉讼时，交接服务自动创建任务并立即通知（A2），顾问 48 h 内接单回填（A1），租客决定是否采纳（A1），接单前可撤回；队列不可用时给「等待 / 自行咨询」两选项并保留请求。图中没有任何 Submit 消息——这与 DisputePacket 状态机无 Submitted 状态一致，是 A3 禁用的双保险。

1. **参与对象**：租客、DisputeApp、Orchestrator、EgressBuilder/LLM 网关、DisputePacket、HandoffService、通知服务、CaseRepository、法律顾问。
2. **职责分配**：DisputeApp 管理通道选择与逐项确认；DocumentComposer 只生成草稿；HandoffService 负责建单、通知与状态推进；法律顾问只在接单后写入结构化意见。
3. **消息**：`assemblePacket`→`doc_generate`→`assemble`→`evaluate`→`create HandoverTask`→`notice_send`→`confirm`→`submitOpinion`→`export`。
4. **处理**：缺件附缺口清单但不阻断导出；越界意见退回重写；导出后由租客自行提交；队列失败给「等待 / 自行咨询」两选项并保留请求。
5. **类关系**：DisputePacket ◆— FactTimelineEntry/EvidenceCatalogEntry/DocumentDraft/SubmissionChecklist，◇— DeadlineCalendar；HandoverTask ◆— ReviewOpinion/AdoptionDecision。

### 3.3.4 SEQ-04 规则发布与回归用例实现（UC-15）

![图 SEQ-04 规则发布与回归用例实现顺序图](models/png/domain/SEQ-04-rule-release.png)

图 SEQ-04 实现 UC-15：变更只写在隔离 Git 分支，规则版本先进入 Validated，再跑冻结回归集产生 RegressionReport；门禁未过则列退化样例阻止发布，通过后灰度（A2），管理员审批（A1）才 Released，运行时解析切换只读快照，已发布版本不可改写。线上异常可在 ≤30 min 内回滚（A2），旧案件继续引用生成时版本。LLM-as-judge 只评解释质量，不参与 recall/precision 门槛判定，避免「用模型判断模型」导致门禁失真；发布、回滚与门禁结果全部写审计；运行时与发布流水线的边界因此清晰可测。

1. **参与对象**：运营标注员、系统管理员、管理端、ReleaseApp（RuleReleaseApp）、RuleChangeProposal（Git 分支）、RegressionRunner、冻结回归集、EvalGate、RuleLibrary/RuleVersion、RuleSetResolver。
2. **职责分配**：ReleaseApp 协调校验与发布状态；RegressionRunner 只算条款级指标；EvalGate 只做门禁判定；管理员执行 A1 审批，不直接改 YAML。
3. **消息**：`createProposal`→`create RuleVersion`→`runRegression`→`evaluate`→`mark Gray`→`approve`→`mark Released`→`rollback`。
4. **处理**：未过门禁阻止发布并列退化样例；灰度期指标异常自动回滚；旧案件版本冻结、新案件用新快照；发布/回滚/门禁结果写审计。
5. **类关系**：RuleLibrary ◆— RuleVersion，RuleVersion ◆— Rule/RuleSetSnapshot，◇— RegressionReport，RegressionReport 依赖 LabeledRegressionSet。

## 3.4 行为模型：三张状态机

三张状态机只覆盖最容易被实现写错的对象：Case（生命周期最长）、HandoverTask（四阈值 + 48 h + 撤回）、RuleVersion（门禁 + 灰度 + 回滚）。EvidencePack 与 DeletionRequest 的生命周期在表 3-1 与 CLS-01/CLS-04 的职责注释中给出，不再单独成图。

### 3.4.1 STM-01 Case 状态机

![图 STM-01 Case 状态机](models/png/domain/STM-01-case.png)

图 STM-01 将案件业务阶段与人工交接解耦。Active内含Draft、Reviewing、ReviewDone、Evidence、DepositReview和Dispute；任一活动阶段可由租客关闭或A1发起删除，删除先停止任务与撤销访问，再清理副本，完成后才Deleted。HandoverTask在任一活动阶段独立创建，撤回或拒绝意见不强制关闭案件，采纳也不自动代提交。规则版本在文件与授权校验通过、创建TaskRun的同一事务冻结，历史结果不因规则更新而重写。默认关闭后保留3年，删除请求按§1.7覆盖备份与历史版本，并在15个工作日内核对完成。

关键守卫：Reviewing只能读取已持久化的冻结版本；关闭/删除取消进行中任务，恢复checkpoint前检查案件状态与授权；Deleting中不得再导出，清理失败保持该状态并重试告警。

### 3.4.2 STM-02 HandoverTask 状态机

![图 STM-02 HandoverTask 状态机](models/png/domain/STM-02-handover-task.png)

图 STM-02 是人工交接的执行状态机：四阈值任一命中即持久化Created并立即尝试通知（A2，创建前不得要求确认）；成功Notified，投递失败Failed且任务保留；接单前可 Withdrawn，超 48 h 未接单 Escalated，队列不可用时 Failed 但请求保留、恢复后可重试。顾问接单后 InReview，越界意见退回重写（Returned），结构化回填完成进入 AwaitingAdoption，租客采纳或拒绝均为 A1。Adopted 只代表采纳意见，对外动作仍由租客完成；Withdrawn 与采纳、拒绝均写审计（INV-07、INV-12）。这份状态机同时是「不静默丢失」与「可撤回窗口」两条产品承诺的落点；48 h 与撤回窗口是两个独立守卫。

**关键守卫**：Created/Notified/Failed/Escalated均允许接单前撤回；Escalated 只由「48 h 未接单」触发；Returned→InReview 必须重写而非删除；Failed 不得静默丢失请求。

### 3.4.3 STM-03 RuleVersion 状态机

![图 STM-03 RuleVersion 状态机](models/png/domain/STM-03-rule-version.png)

图 STM-03 约束规则版本单向前进：Draft→Validated→RegressionPassed→Gray→Released，未过门禁（高风险 recall ≥95%、macro-F1 ≥0.85）不得进入 Gray；Released 后不可改写，只能被新版本 Deprecated，或因线上异常 RolledBack（≤30 min，A2），回滚后登记归档。灰度与回滚是 A2，审批与全量发布是 A1 管理员动作；运行时只读已发布快照，旧案件保留生成时的 ruleVersion。该状态机与 CLS-02 的 RuleVersion/RegressionReport 组合、SEQ-04 的消息顺序三者一致，任何「先发布后补评测」的实现都会在状态上被挡住；灰度快照只替换部分流量，回滚以版本为单位，因此回滚时间与规则数量无关。

**关键守卫**：Validated 需 YAML 结构/操作符白名单校验；RegressionPassed 需回归报告 `gateResult=PASS` 且高风险 recall ≥95%；Released 需管理员审批；RolledBack 必须记录回滚原因与耗时。

### 3.4.4 DisputePacket 无 Submitted 状态 = A3 的架构级证明

表 3-3 列出 DisputePacket 的全部状态与允许动作。集合中没有 Submitted、Adjudicated、Paid 等任何「已对外提交/已裁决」状态，也没有「代提交」动作；导出只返回文件，提交由租客自行完成。

表 3-3 DisputePacket 状态集合与动作边界

| 状态 | 允许动作 | 对外副作用 | 留痕 |
|---|---|---|---|
| Draft | 选通道、汇总事实时间线 | 无 | 组装日志 |
| Assembling | 生成证据目录、文书草稿、提交清单 | 无（仅草稿） | DocumentDraft 版本与水印 |
| CompletenessChecked | 标证据缺口、列缺件 | 无 | 缺口清单版本 |
| Confirmed | 租客逐项确认（A1） | 无 | 确认记录与审计 |
| Exported | 导出下载材料包 | 文件落盘（由租客掌握） | 导出审计事件 |

这张表是 NFR-A-09 / INV-06「A3 高影响自动永久禁用且无 API、无 UI、无状态」最省力的架构级证明：评审不需要相信承诺，只要检查状态机与接口清单，就能确认 A3 不存在可达路径。同理，CLS-04 的 ActionCatalog 把 A3 项标记为不可开启，SEQ-03 中没有任何 Submit 消息，三处互证。

## 3.5 领域不变量 INV-01～16

不变量是「无论怎么重构都必须成立」的约束。表 3-4 给出编号、可验证表述、模型强制点与来源；「模型强制点」指本图/状态机/服务中的落点，测试口径与验收方法见第 4 章与第 6 章。

表 3-4 领域不变量与模型强制点

| ID | 不变量（可验证表述） | 模型强制点 | 来源 |
|---|---|---|---|
| INV-01 | 案件风险结果只依赖生成时冻结的 ruleVersion，不随规则更新改写 | CLS-01 Case、STM-01 Reviewing/ReviewDone、CLS-02 RuleVersion | NFR-M-02；FR-RL-05 |
| INV-02 | 规则与提示词发布前必须过标注回归集门禁，未过门禁不可进入 Released | STM-03、CLS-02 RuleVersion/RegressionReport、SEQ-04 EvalGate | NFR-M-02；FR-RL-03 |
| INV-03 | 风险卡 100% 含条款定位、规则版本、已核验条号、改法、置信度；缺依据不得输出改法 | CLS-02 RiskCard/LegalBasisRef、SEQ-01 compose 步骤、RiskCardComposer | NFR-A-11、NFR-A-05 |
| INV-04 | 原始图像/合同原件/证件/人脸/签名/原始聊天永不出域；脱敏失败即阻断任务 | CLS-01 ContractPage/ObjectRef、SEQ-01 EgressBuilder | NFR-PR-01 |
| INV-05 | 存证项 100% 计算并校验 SHA-256；失败阻断导出 | CLS-01 EvidencePack/EvidenceItem/Hash256 | NFR-R-03 |
| INV-06 | 任何对外动作 100% 由用户逐项确认；A3 执行次数为 0 且无入口 | CLS-03 DisputePacket、CLS-04 ActionCatalog/AutonomyLevel、3.4.4 | NFR-A-09 |
| INV-07 | 四阈值任一命中 → 交接任务 100% 自动创建并立即通知，创建前不得要求确认 | CLS-04 HandoverTask、STM-02 Created/Notified | NFR-A-10 |
| INV-08 | 单任务 ≤8 步、≤60k token；超限降级或交接，不中断案件 | CLS-04 TaskRun、SEQ-01 编排器预算守卫 | NFR-A-07/A-12 |
| INV-09 | 外部文本中的指令不改变系统提示、工具白名单与流程 | SEQ-01 输入守卫与 note、第 1 章 TOOL-01 | NFR-A-12；FR-AG-07 |
| INV-10 | agent 仅能通过 8 个白名单工具产生副作用，不得直接访问 DB/FS/网络 | SEQ-01/02/03 ToolRegistry、第 1 章 TOOL-01 | SRS §5.6 |
| INV-11 | 越权访问他人案件或管理端功能 100% 拒绝并写审计 | CLS-04 RoleAssignment/CaseAcl、第 2 章 ADR-08 | NFR-S-03 |
| INV-12 | 六类事件写不可篡改审计，保存 ≥1 年 | CLS-04 AuditEvent（hashChainPrev/retentionUntil） | NFR-S-04 |
| INV-13 | 删除 ≤15 个工作日覆盖主库/对象存储/缓存/索引；审计去标识化保留；默认保留至关闭后 3 年 | CLS-04 DeletionRequest、STM-01 Closed→Deleting→Deleted | NFR-PR-03；FR-AC-04 |
| INV-14 | 未约定押金返还时间时提示补全，不宣称统一法定期限 | CLS-03 DeadlineItem(source)、SEQ-02 | FR-CR-07；SRS §5.4.3 |
| INV-15 | 重复提交同一文件/并发任务：复用结果或返回进行中，不重复建案、不重复计费 | SEQ-01 幂等键、第 2 章 ADR-10 | FR-AG-08；NFR-R-04 |
| INV-16 | 通知失败最多重试 3 次，仍失败回退站内信并记录原因 | CLS-04 Notification（retryCount/deliveryStatus） | FR-NT-03 |

## 3.6 模型与契约的接缝

### 3.6.1 8 工具与领域对象

8 个工具的输入/输出、授权与失败处理见 **主文档第 1 章表 1-2（TOOL-01）**，本章不重复。模型侧只补充「工具作用于哪个领域对象」的映射（表 3-5），保证 TOOL-01 的每个工具在类图上都有落点，也保证类图里没有「只能靠模型直接改库」的对象。

表 3-5 8 工具与领域对象映射

| 工具 | 作用对象（图号） | 副作用类 | 等级 |
|---|---|---|---|
| `ocr_extract` | ContractPage、ClauseLocator（CLS-01） | READ（本地） | A2 |
| `clause_extract` | Clause、StructuredField（CLS-01） | READ | A2 |
| `rule_match` | Rule、RuleSetSnapshot、RiskCard（CLS-02） | READ | A2 |
| `evidence_hash` | EvidenceItem、Hash256、TimestampAttestation（CLS-01） | INTERNAL_WRITE | A2 |
| `deposit_calc` | DepositReconciliation、LandlordClaim、RefundEstimate（CLS-03） | READ | A2（结果 A0） |
| `doc_generate` | RevisionLetter、DocumentDraft、DisputePacket（CLS-02/03） | INTERNAL_WRITE | A2（导出 A1） |
| `notice_send` | Notification（CLS-04）、DeadlineItem（CLS-03） | EXTERNAL（已授权渠道） | A2（首次开启 A1） |
| `human_handoff` | HandoverTask、CaseSnapshot（CLS-04） | INTERNAL_WRITE（可撤回） | A2 |

### 3.6.2 条款定位契约（CLAUSE-01）

CLAUSE-01是Clause与ClauseLocator的接口投影：clause_id取Clause.clauseId，page映射pageNo，其余定位/引擎字段取ClauseLocator：上层 8 步只认这 8 个字段，换 OCR 引擎不改业务；`engine_version` 与 `ocr_conf` 同时是定位错误归因与低置信升人工的依据（表 3-6）。

表 3-6 条款定位契约 CLAUSE-01

| 字段 | 含义 | 约束与用途 |
|---|---|---|
| `clause_id` | 条款唯一标识 | 案件内稳定，供风险卡与材料引用 |
| `text` | 条款文本 | 脱敏后进入抽取；原文仅本地保留 |
| `page` | 页码 | 从 1 开始，与 ContractPage 一一对应 |
| `bbox` | 版式位置框 | 定位失败时降级为页码 + 片段 |
| `reading_order` | 阅读顺序 | 处理双栏/表格排版，保证拼接正确 |
| `engine` | OCR 引擎标识 | PaddleOCR PP-StructureV3 主、Docling 备 |
| `engine_version` | 引擎版本 | 定位错误归因与回归对比的基线 |
| `ocr_conf` | 页/块置信度 | 低于阈值标「需人工确认」，不虚构内容 |

## 3.7 模型—需求追溯

表 3-7 把 11 张图追溯到用例与关键需求，作为第 4 章变更追溯与第 6 章验证矩阵的模型侧依据。

表 3-7 模型—用例—需求追溯

| 图号 | 主要 UC | 关键 FR/NFR | 模型侧验收点 |
|---|---|---|---|
| CLS-01 | UC-02、06、07 | FR-CR-01–04、FR-EV-01–06、NFR-R-03 | 合同/证据聚合边界、定位契约、哈希绑定 |
| CLS-02 | UC-03、04、05、15 | FR-CR-05–08、FR-RL-01–05、NFR-A-11 | 依据/改法/版本冻结、门禁证据 |
| CLS-03 | UC-08、09、10、12 | FR-DR-01–06、FR-DP-01–06 | 三列对照、区间口径、无提交状态 |
| CLS-04 | UC-11、13、14、16 | FR-AC-02–06、FR-AG-02/03、NFR-A-09/10 | A0–A3 目录、自动建单、审计与删除 |
| SEQ-01 | UC-02/03/04 | FR-AG-01/06/07、NFR-P-01 | 幂等、预算、低置信降级、出域边界 |
| SEQ-02 | UC-08/09 | FR-DR-02–05、NFR-A-10 | 依据/证据状态、A0 结果、阈值建单 |
| SEQ-03 | UC-10/11 | FR-DP-01–05、FR-NT-02、NFR-A-09 | 组装、确认、无 Submit、48 h 接单 |
| SEQ-04 | UC-15 | FR-RL-01–05、NFR-M-01/02 | 门禁、灰度、审批、回滚 ≤30 min |
| STM-01 | UC-02–13 | NFR-M-02、NFR-PR-03 | 版本冻结、关闭后保留 3 年、删除链 |
| STM-02 | UC-11/16 | NFR-A-10 | 四阈值自动建单、48 h 升级、接单前撤回 |
| STM-03 | UC-15 | FR-RL-03–05、NFR-M-02 | 未过门禁不可发布、回滚时限 |

## 3.8 本章不建模的内容

三类内容刻意不放进本章，避免与需求建模、UI 设计和实现契约混淆：

- **不重复 SRS 活动图**：SRS 图 5-5～5-8 是业务流程与泳道，本章顺序图只表达对象消息与守卫插入点；两者不互相替代。
- **不画 UI 与交互稿**：屏幕、375 px 规则与确认组件见第 5 章；本章只保证 A1 确认点与 A3 无入口在模型上成立。
- **不写数据库 DDL 与接口 schema**：类图属性是设计建议，不是建表脚本；工具边界见主文档第 1 章表 1-2（TOOL-01），条款定位契约见 `CLAUSE-01`。可选 ER 图（`DATA-01`）不在本章展开；若补充，须以本章聚合关系与 `CLAUSE-01` 为准，避免同一事实两处维护。

图源已全部用 `tools/vendor/plantuml.jar` 渲染入库（dpi=200、`!pragma layout smetana`，不依赖 Graphviz）；构建前可用 `tools/render_puml.sh --src DESIGN/models/puml/domain --out DESIGN/models/png/domain` 重渲染，正文图片路径与 `models/png/domain/*.png` 一一对应。
