# 领域模型图

本页用 Mermaid 保存概念类图、时序图和状态机，用来解释领域约束。图中的 `TaskRun`、outbox、SSE 和后台自动重算属于目标设计，不是当前数据库结构。当前原型用 `processing_jobs` 表、独立 Worker、接口轮询和确认失效实现相关流程，实际表与接口见[当前软件版本与实现状态](implementation-status.md)。对象职责说明见[领域模型](domain-model.md)。

## CLS-01 案件与存证

```mermaid
classDiagram
    direction LR
    class Case {
        <<AR>>
        +UUID caseId
        +CaseStage stage
        +RuleVersionId ruleVersionId
        +int reconInputRevision
        生命周期与版本冻结
    }
    class Contract {
        <<AR>>
        +UUID contractId
        +int pageCount
        +Money depositAmount
        页与条款归属
    }
    class ContractPage {
        <<Entity>>
        +int pageNo
        +Confidence ocrConfidence
        +boolean lowConfidence
        逐页文本与置信度
    }
    class Clause {
        <<Entity>>
        +UUID clauseId
        +ClauseCategory category
        +ClauseLocator locator
        可回链条款
    }
    class StructuredField {
        <<Entity>>
        +FieldName name
        +String value
        +FieldStatus status
        要素抽取与出处
    }
    class ClauseLocator {
        <<VO>>
        +int pageNo
        +String text
        +BoundingBox bbox
        +int reading_order
        +String engine
        +String engine_version
        +Confidence ocr_conf
        CLAUSE-01 定位字段
    }
    class Money {
        <<VO>>
        +int amountCents
        +RoundingRule roundingRule
        金额口径
    }
    class EvidencePack {
        <<AR>>
        +UUID packId
        +int version
        +EvidencePackState state
        +Instant sealedAt
        只追加证据容器
    }
    class EvidenceItem {
        <<Entity>>
        +UUID itemId
        +ObjectRef mediaRef
        +Instant capturedAt
        单项媒资与时间戳
    }
    class EvidenceGap {
        <<Entity>>
        +GapType gapType
        +Severity severity
        +Instant resolvedAt
        缺失、模糊或未覆盖
    }
    class HandoverChecklist {
        <<AR>>
        +UUID checklistId
        +ChecklistState state
        交割清单模板实例
    }
    class ChecklistItem {
        <<Entity>>
        +String area
        +boolean mandatory
        区域、物品、必拍
    }
    class Hash256 {
        <<VO>>
        +String algorithm
        +String digest
        原始字节摘要
    }
    class TimestampAttestation {
        <<VO>>
        +TimestampKind kind
        +boolean verified
        本地或可信时间戳
    }
    Case o-- Contract : 引用
    Contract *-- ContractPage
    Contract *-- Clause
    Contract *-- StructuredField
    Clause *-- ClauseLocator
    Contract --> Money : 金额口径
    Case o-- EvidencePack : 引用
    EvidencePack *-- EvidenceItem
    EvidencePack *-- EvidenceGap
    EvidencePack o-- HandoverChecklist : 按清单核验
    HandoverChecklist *-- ChecklistItem
    EvidenceGap ..> ChecklistItem : 指向必拍项
    EvidenceItem *-- Hash256 : 100% 哈希
    EvidenceItem *-- TimestampAttestation : 时间戳
```

INV-01：创建 TaskRun 的事务冻结 ruleVersionId，规则更新不改写历史结果。INV-05：存证包只追加，不重复计算哈希；完整性校验失败时置为 Blocked 并阻断导出。ClauseLocator 的 CLAUSE-01 定位字段以 clause_id 关联 Clause。

## CLS-02 审查与规则

```mermaid
classDiagram
    direction LR
    class RiskCard {
        <<AR>>
        +UUID cardId
        +RiskLevel riskLevel
        +Confidence confidence
        +RuleVersionId ruleVersionId
        风险结论与依据载体
    }
    class MissingTerm {
        <<Entity>>
        +String expectedType
        +RiskLevel riskLevel
        +String suggestedWording
        缺失条款与风险提示
    }
    class RevisionLetter {
        <<AR>>
        +UUID letterId
        +RevisionLetterState state
        逐条确认后才可导出
    }
    class RevisionItem {
        <<Entity>>
        +String originalText
        +String suggestedText
        +boolean confirmed
        原条款、建议、理由
    }
    class LegalBasisRef {
        <<VO>>
        +String regulation
        +String articleNo
        +boolean verified
        已核验条号引用
    }
    class RuleLibrary {
        <<AR>>
        +UUID libraryId
        +String gitRef
        规则库与变更入口
    }
    class RuleVersion {
        <<AR>>
        +RuleVersionId versionId
        +String semver
        +RuleVersionState state
        不可改写的发布版本
    }
    class Rule {
        <<Entity>>
        +UUID ruleId
        +RuleCategory category
        +RiskLevel riskLevel
        单条可执行规则
    }
    class RuleSetSnapshot {
        <<VO>>
        +UUID snapshotId
        +String contentHash
        运行时只读快照
    }
    class RuleChangeProposal {
        <<Entity>>
        +String branch
        +UserId author
        隔离分支上的变更
    }
    class LabeledRegressionSet {
        <<Entity>>
        +String datasetVersion
        冻结的标注回归集
    }
    class RegressionReport {
        <<Entity>>
        +UUID reportId
        +RegressionMetrics metrics
        +GateResult gateResult
        发布门禁证据
    }
    class RuleMatchingService {
        <<Service>>
        按冻结版本逐条比对
    }
    class RiskCardComposer {
        <<Service>>
        组装风险卡或缺依据降级
    }
    class LegalBasisValidator {
        <<Service>>
        条号存在性校验
    }
    RiskCard *-- "1..*" LegalBasisRef
    RiskCard ..> RuleVersion : 绑定生成时版本
    RiskCard ..> MissingTerm : 同批产出
    MissingTerm ..> LegalBasisRef : 依据
    RevisionLetter *-- "1..*" RevisionItem : 含条目
    RevisionItem ..> RiskCard : 勾选风险项
    RuleLibrary *-- "1..*" RuleVersion : 版本序列
    RuleLibrary *-- "0..*" RuleChangeProposal : 变更提案
    RuleVersion *-- "1..*" Rule : 含规则
    RuleVersion *-- "1" RuleSetSnapshot
    RuleVersion o-- "0..*" RegressionReport : 门禁证据
    RegressionReport ..> LabeledRegressionSet
    RuleChangeProposal ..> RuleVersion
    Rule *-- "0..*" LegalBasisRef : 规则依据
    RuleMatchingService ..> RuleSetSnapshot
    RuleMatchingService ..> Rule
    RiskCardComposer ..> RiskCard : 创建
    LegalBasisValidator ..> LegalBasisRef : 校验
```

INV-02：RuleVersion 从 Draft 到 Released 必须经过 RegressionPassed 门禁，发布后不可改写。INV-03：每张风险卡都要带定位、版本、已核验条号、改法和置信度；缺少依据时不得输出改法。

## CLS-03 核算与争议材料

```mermaid
classDiagram
    direction LR
    class DepositReconciliation {
        <<AR>>
        +UUID reconId
        +int version
        +int inputRevision
        +ReconState state
        +Money depositAmount
        +LocalDate moveOutDate
        核算三列对照的载体
    }
    class LandlordClaim {
        <<Entity>>
        +String itemName
        +Money amount
        +SupportLevel supportLevel
        +EvidenceRefOrGap[] evidenceRefsOrGap
        房东主张与支持程度
    }
    class DeductionItem {
        <<Entity>>
        +DeductionType type
        +Money amount
        +String condition
        合同约定的可扣项
    }
    class RefundEstimate {
        <<VO>>
        +Money low
        +Money high
        +RoundingRule roundingRule
        应退区间与计算口径
    }
    class DisputePacket {
        <<AR>>
        +UUID packetId
        +int version
        +ReconVersionRef confirmedReconRef
        +PacketState state
        +DisputeChannel channel
        只生成不代提交的材料包
    }
    class FactTimelineEntry {
        <<Entity>>
        +Instant occurredAt
        +FactType factType
        +int version
        事实时间线条目
    }
    class EvidenceCatalogEntry {
        <<Entity>>
        +String exhibitNo
        +boolean gapFlag
        +int version
        证据目录条目
    }
    class DocumentDraft {
        <<Entity>>
        +String channelTemplateId
        +String modelId
        +String promptVersion
        文书草稿与版本水印
    }
    class SubmissionChecklist {
        <<Entity>>
        +ChecklistState state
        +int itemCount
        提交清单，不代提交
    }
    class DeadlineCalendar {
        <<Entity>>
        +UUID caseId
        +UUID calendarId
        +CalendarState state
        案件内时效日历
    }
    class DeadlineItem {
        <<Entity>>
        +DeadlineType type
        +LocalDate dueDate
        +DeadlineSource source
        期限与可追溯依据
    }
    class DepositCalculator {
        <<Service>>
        +Comparison reconcile(claim, items, evidence)
        逐条核对与区间计算
    }
    class DocumentComposer {
        <<Service>>
        +DocumentDraft draft(channel, facts)
        模板、水印、免责声明
    }
    class DeadlineCalculator {
        <<Service>>
        +DeadlineItem[] derive(contract, facts)
        期限计算与依据标注
    }
    DepositReconciliation *-- "0..*" LandlordClaim
    DepositReconciliation *-- "0..*" DeductionItem
    DepositReconciliation *-- "0..1" RefundEstimate
    LandlordClaim ..> DeductionItem : 逐条对位
    DisputePacket *-- "1..*" FactTimelineEntry
    DisputePacket *-- "1..*" EvidenceCatalogEntry
    DisputePacket *-- "0..*" DocumentDraft
    DisputePacket *-- "1" SubmissionChecklist
    DisputePacket ..> "1" DeadlineCalendar : 生成
    DeadlineCalendar *-- "0..*" DeadlineItem
    DepositCalculator ..> DepositReconciliation : 计算
    DocumentComposer ..> DocumentDraft : 生成
    DeadlineCalculator ..> DeadlineItem : 计算
```

确认记录绑定材料包版本、核算版本、通道、去向与内容指纹，失效的材料包留作历史。材料包状态集合中没有 Submitted，系统不存在代提交状态。核算结果只供参考；写入材料前要复核当前输入修订号与确认记录。

## CLS-04 自治、交接与平台

```mermaid
classDiagram
    direction LR
    class Account {
        <<AR>>
        +UserId accountId
        +AccountState state
        账户与授权基线
    }
    class RoleAssignment {
        <<Entity>>
        +Role role
        +CaseAcl caseAcl
        RBAC + 案件级 ACL
    }
    class Consent {
        <<Entity>>
        +ConsentType type
        +String version
        +Hash256 contentFingerprint
        +String destination
        +String subjectVersion
        内容或去向变化后失效的确认记录
    }
    class AutonomyPolicy {
        <<Entity>>
        +UUID policyId
        +String version
        自主等级策略集
    }
    class ActionCatalog {
        <<Entity>>
        +String actionCode
        +boolean switchable
        +boolean immutable
        动作到等级的目录
    }
    class AutonomyLevel {
        <<enumeration>>
        仅建议
        确认后执行
        授权内自动
        永久禁用
    }
    class TaskRun {
        <<Entity>>
        +UUID runId
        +String goal
        +int toolCallCount
        +RuleVersionId ruleVersionId
        +String inputVersion
        +int reservedTokens
        +RunState state
        不超过 8 次工具调用、60k token 的计量
    }
    class HandoverTask {
        <<AR>>
        +UUID taskId
        +HandoffTrigger trigger
        +HandoverTaskState state
        +Instant slaDueAt
        自动创建可撤回的交接
    }
    class CaseSnapshot {
        <<VO>>
        +UUID snapshotId
        +RuleVersionId ruleVersionId
        最小必要脱敏快照
    }
    class ReviewOpinion {
        <<Entity>>
        +UserId counselorId
        +boolean containsLegalConclusionFlag
        +String returnedReason
        顾问结构化回填
    }
    class AdoptionDecision {
        <<Entity>>
        +boolean adopted
        +String reason
        租客采纳或拒绝，确认后执行
    }
    class AuditEvent {
        <<Entity>>
        +UUID eventId
        +AuditActionType actionType
        +String hashChainPrev
        +LocalDate retentionUntil
        六类事件不可篡改
    }
    class OutboundDataRecord {
        <<Entity>>
        +String destination
        +String fieldList
        出域字段与脱敏版本
    }
    class Notification {
        <<Entity>>
        +Channel channel
        +String templateId
        +DeliveryStatus deliveryStatus
        通知与不超过 3 次重试
    }
    class DeletionRequest {
        <<AR>>
        +UUID requestId
        +DeletionState state
        +LocalDate dueBy
        15 个工作日内完成删除
    }
    Account *-- "1..*" RoleAssignment
    Account *-- "0..*" Consent
    Account *-- "1" AutonomyPolicy
    AutonomyPolicy o-- "1..*" ActionCatalog
    ActionCatalog --> "1" AutonomyLevel
    TaskRun ..> HandoverTask : 超预算触发
    HandoverTask *-- "1" CaseSnapshot
    HandoverTask *-- "0..1" ReviewOpinion
    HandoverTask *-- "0..1" AdoptionDecision
    HandoverTask ..> AuditEvent
    HandoverTask ..> Notification
    Notification ..> AuditEvent
    OutboundDataRecord ..> AuditEvent
    DeletionRequest ..> AuditEvent
    Account ..> DeletionRequest
```

INV-07：四类阈值任一命中就自动创建 HandoverTask 并立即通知，建单前不得要求用户确认。永久禁用等级没有开启入口，也没有对应的可执行状态。

## SEQ-01 合同审查用例实现

```mermaid
sequenceDiagram
    autonumber
    actor T as 租客
    participant CASEAPP as CaseApp
    participant GUARD as Guardrail
    participant ORCH as 编排器
    participant TOOLS as 工具注册表
    participant OCR as 本地 OCR
    participant EGRESS as 出域网关
    participant LLM as LLM 网关
    participant RULE as 规则匹配
    participant COMPOSER as 风险卡组装
    participant REPO as 仓储
    T->>CASEAPP: 提交审查（file, consentId）
    CASEAPP->>GUARD: check（授权、格式、注入）
    GUARD-->>CASEAPP: ALLOW
    CASEAPP->>REPO: 事务创建或复用 TaskRun，冻结 ruleVersionId 并写 outbox
    CASEAPP->>ORCH: outbox 可靠投递，可重投
    ORCH->>TOOLS: ocr_extract
    TOOLS->>OCR: 本机 OCR 与版式
    OCR-->>TOOLS: pages + 置信度
    TOOLS-->>ORCH: pages，低置信页加标记
    opt 单页低置信
        TOOLS-->>ORCH: 标为需人工确认
    end
    ORCH->>TOOLS: clause_extract（预算 / 授权）
    TOOLS->>EGRESS: 脱敏文本与策略版本
    EGRESS->>LLM: clause_extract
    LLM-->>EGRESS: Clause / Field
    EGRESS-->>TOOLS: 抽取结果
    TOOLS-->>ORCH: 字段、置信度、完整度
    ORCH->>TOOLS: rule_match（已冻结版本）
    TOOLS->>RULE: 结构化输入
    RULE-->>TOOLS: MatchResult
    TOOLS-->>ORCH: 命中与完整度
    ORCH->>COMPOSER: compose
    COMPOSER->>COMPOSER: 条号校验与降级
    COMPOSER-->>ORCH: RiskCard / MissingTerm
    ORCH->>REPO: 事务提交结果、checkpoint、审计，沿用冻结版本
    ORCH-->>CASEAPP: SSE 进度
    CASEAPP-->>T: 风险清单（仅建议）
    Note over ORCH,REPO: 每次调用共用授权、预算、审计。不超过 8 次白名单工具调用，预留交接调用，累计 token 不超过 60k。OCR 或抽取失败只给局部结果；只有解释失败且输入完整时才标为 AI 解释缺失。
```

CaseApp 在创建或复用 TaskRun 时冻结规则版本，并通过 outbox 把投递意图写入同一事务。编排器调用每个工具都经过预算和授权包装，低置信页只影响本页覆盖范围。

## SEQ-02 补录入住证据并重新核算

```mermaid
sequenceDiagram
    actor T as 租客
    participant E as 存证服务
    participant D as 核算服务
    participant C as 核算工具
    participant R as 案件仓储
    T->>D: 查看已确认核算 v1
    D-->>T: 地板划痕 ¥1,500 缺入住对照，标为依据不足，暂不计扣减
    T->>E: 暂存入住旧照，关联地板
    E-->>T: 校验文件并计算哈希，待确认归档
    T->>E: 核对照片来源、位置并归档（确认后执行）
    E->>E: 复核权限、照片指纹与哈希
    break 校验失败
        E-->>T: 未补录，说明原因并可重试
    end
    E->>R: 追加存证版本、推进输入修订号并登记重算；旧确认和材料停止执行，保留历史
    E-->>T: 已补录，待重算和确认
    R-->>D: 经 outbox 调度重算（授权内自动）
    D->>R: 读取条款、主张、证据与输入修订号
    D->>C: 使用已核对的证据关联与支持状态计算
    C-->>D: 返回区间与口径，样例 ¥1,500 暂不纳入扣减
    D->>R: 核对输入修订号后保存核算 v2
    T->>D: 查看更新后的核算
    D-->>T: 依据已更新，区间仍为 ¥4,200–5,000（仅建议）
    T->>D: 确认核算 v2（确认后执行）
    alt v2 仍为当前结果
        D->>R: 核对权限与版本，记录确认
        D-->>T: 当前结果已确认，可组装争议材料
    else 已有更新输入
        D-->>T: 拒绝旧确认，返回重新核算
    end
```

补录归档会追加存证版本、推进核算输入修订号并登记重算意图，这几步在同一个事务内完成。旧确认和依赖它的材料保留在历史里，但不能继续执行。核算 v2 的参考区间与 v1 相同，确认仍须针对新依据重新进行。

## SEQ-03 现行材料组装、导出与人工交接

```mermaid
sequenceDiagram
    actor T as 租客
    participant D as 争议材料服务
    participant G as 材料组装工具
    participant R as 案件仓储
    participant H as 交接服务
    par 材料组装与导出
        T->>D: 选择通道，按 v2 组装
        D->>R: 校验现行核算及确认记录
        alt 现行核算已确认
            D->>G: 当前核算、证据和缺口
            G-->>D: 返回材料草稿
            D->>R: 版本仍匹配才保存材料
            D-->>T: 展示当前草稿
            T->>D: 逐项确认并申请导出（确认后执行），包括事实、金额、诉求和去向
            D->>R: 校验当前版本、权限与确认，绑定指纹并保存审计
            D->>D: 核对引用证据的哈希
            alt 仍符合导出条件
                D-->>T: 下载材料包，租客自行提交
            else 版本变化或证据校验失败
                D-->>T: 阻断导出，提示重算、确认或复核
            end
        else 无现行核算确认
            D-->>T: 阻断组装，返回核算确认
        end
    and 并行交接：争议金额大于 ¥5,000
        R-->>H: 持久化阈值事件，经 outbox 投递
        H->>R: 去重建单（授权内自动），保留投递意图
        H-->>T: 显示接单进度；通知失败仍保留请求
        Note over R,H: 从建单起 48 h 未接单则升级，接单前可撤回。状态细节见 STM-02。
    end
```

材料服务在组装、保存和导出三个阶段核对当前核算与确认记录。任何版本变化或证据哈希不符都会阻断导出。并行交接使用 outbox 持久投递，通知失败不删除请求，也不阻塞材料工作。

## SEQ-04 规则发布与回归

```mermaid
sequenceDiagram
    autonumber
    actor OP as 运营标注员
    actor ADMIN as 系统管理员
    participant ADMINWEB as 管理端
    participant RELAPP as ReleaseApp
    participant PROPOSAL as 提案（Git 分支）
    participant RUNNER as 回归执行
    participant DATASET as 冻结回归集
    participant GATE as 发布门禁
    participant LIB as 规则库
    participant RESOLVER as 运行时解析
    OP->>ADMINWEB: 提交 YAML 规则变更
    ADMINWEB->>RELAPP: createProposal(branch)
    RELAPP->>PROPOSAL: 写隔离分支
    RELAPP->>RELAPP: 结构或操作符白名单校验
    RELAPP->>LIB: create RuleVersion（Draft 到 Validated）
    ADMINWEB->>RUNNER: runRegression（版本 / 数据集）
    RUNNER->>DATASET: loadFrozenSet
    DATASET-->>RUNNER: 载入冻结回归集
    RUNNER->>RUNNER: 条款级指标；LLM judge 只判解释
    RUNNER-->>RELAPP: RegressionReport
    RELAPP->>GATE: evaluate(report)
    alt 未过门禁
        GATE-->>ADMINWEB: 阻止发布并列出退化样例
    else 通过
        GATE-->>RELAPP: RegressionPassed
        RELAPP-->>ADMINWEB: 提交灰度审批
        ADMIN->>ADMINWEB: 审批灰度发布（确认后执行）
        ADMINWEB->>RELAPP: approveGray
        RELAPP->>LIB: mark Gray（按已确认范围启动灰度）
        LIB->>RESOLVER: 灰度快照（部分流量）
        ADMIN->>ADMINWEB: 灰度正常后确认全量发布（确认后执行）
        ADMINWEB->>RELAPP: approveRelease
        RELAPP->>LIB: mark Released（确认后执行）
        LIB->>RESOLVER: 切换只读快照
    end
    opt 线上异常
        RELAPP->>LIB: rollback（不超过 30 min，授权内自动）
        LIB->>RESOLVER: 回滚至上一版本
    end
    Note over LIB,RESOLVER: 旧案保留生成时的 ruleVersion（INV-01）
```

规则改在隔离分支进行，校验、回归与审批分别留痕。未过门禁不能发布；管理员先确认灰度范围，灰度正常后再确认全量发布。回滚按授权内自动执行。旧案件继续引用生成时的规则版本。

## STM-01 案件生命周期

```mermaid
stateDiagram-v2
    [*] --> Active
    state "活动案件 Active" as Active {
        [*] --> Draft
        Draft --> Reviewing : 文件与授权通过，建 TaskRun 事务，冻结 ruleVersionId 并写 outbox
        Draft --> Evidence : 直接开始入住存证
        Draft --> DepositReview : 直接开始核算，缺失条款与证据明确标注
        Reviewing --> ReviewDone : 保存完整或局部结果，沿用冻结规则版本
        ReviewDone --> Evidence : 入住存证
        ReviewDone --> DepositReview : 押金条款可用
        Evidence --> DepositReview : 核算时关联存证版本及缺口
        DepositReview --> Dispute : 确认后组装
        Dispute --> DepositReview : 输入有变，待重算
    }
    Active --> Closed : 租客关闭，取消运行任务并撤销访问
    Active --> Deleting : A1 删除请求，停止任务并撤销 ACL 和链接
    Closed --> Deleting : A1 删除请求
    Deleting --> Deleting : 副本清理失败，保留请求、重试并告警
    Deleting --> Deleted : 全部原文副本、历史版本和备份清理通过，不超过 15 个工作日，仅留去标识最小证明
    Deleted --> [*]
```

HandoverTask 由 STM-02 独立管理，任一活动阶段都可以创建。撤回、拒绝或采纳不强制关闭案件，租客可以继续原来的业务阶段；回到核算时，旧确认和材料只供历史追溯。恢复 checkpoint 前要检查案件状态和授权版本。

Closed 默认在关闭后保留 3 年，但保留规则不能阻止用户删除。清理完成前只加墓碑不算删除成功，恢复备份时先重放删除台账。清理范围包括对象的全部 versionId、交接快照、映射、缓存、索引和备份链。

## STM-02 人工交接任务

```mermaid
stateDiagram-v2
    [*] --> Pending : 命中阈值，事务持久建单（授权内自动），保存触发原因、脱敏快照、创建时间与投递意图
    state "待接单 Pending" as Pending {
        [*] --> Created
        Created --> Notified : 通知成功
        Created --> Failed : 通知或指派投递失败
        Failed --> Notified : 恢复投递成功
    }
    state "已超时升级 Escalated" as Escalated
    state "已撤回 Withdrawn" as Withdrawn
    state "已改为自行咨询 Expired" as Expired
    state "已接单 Accepted" as Accepted
    state "复核中 InReview" as InReview
    state "退回重写 Returned" as Returned
    state "待采纳 AwaitingAdoption" as AwaitingAdoption
    state "已采纳 Adopted" as Adopted
    state "未采纳 Rejected" as Rejected
    Pending --> Accepted : 已指派顾问接单
    Pending --> Escalated : 自持久建单起满 48 h 未接单，标记超时并通知运营和租客
    Pending --> Withdrawn : 租客撤回
    Pending --> Expired : 租客选择自行咨询
    Escalated --> Accepted : 改派后接单
    Escalated --> Withdrawn : 租客撤回
    Escalated --> Expired : 租客选择自行咨询
    Accepted --> InReview : 顾问开始复核
    InReview --> Returned : 意见越界，退回
    Returned --> InReview : 改写复核意见
    InReview --> AwaitingAdoption : 结构化回填（顾问人工处理）
    AwaitingAdoption --> Adopted : 租客采纳（确认后执行）
    AwaitingAdoption --> Rejected : 租客不采纳（确认后执行）
    Adopted --> [*]
    Rejected --> [*]
    Withdrawn --> [*]
    Expired --> [*]
```

通知失败时保留原任务并回退站内信；失败、重试或重启都沿用原期限。升级后租客可以继续等待，状态仍为已升级；顾问接单后才显示已受理。待采纳阶段由租客决定是否采纳，采纳后才更新材料。

## STM-03 规则版本生命周期

```mermaid
stateDiagram-v2
    [*] --> Draft : 建立隔离分支（YAML 变更）
    Draft --> Validated : 结构或操作符白名单校验通过
    Validated --> RegressionPassed : 标注回归集过门禁
    Validated --> Draft : 校验失败或未过门禁，列出退化样例
    state "待灰度审批 GrayApproved" as GrayApproved
    RegressionPassed --> GrayApproved : 管理员审批灰度（确认后执行）
    GrayApproved --> Gray : 启动灰度
    Gray --> Released : 灰度指标达标且管理员确认全量发布（确认后执行）
    Gray --> RolledBack : 灰度异常（授权内自动）
    Released --> Deprecated : 被新版本替代
    Released --> RolledBack : 线上异常，30 min 内授权内自动回滚
    RolledBack --> Deprecated : 登记并归档
    Deprecated --> [*]
```

INV-02：RuleVersion 必须经过 RegressionPassed 才能进入 Released，门禁依据是 RegressionReport。运行时只读已发布快照，已发布版本不可改写。旧案件保留生成时的 ruleVersion，这是 INV-01。
