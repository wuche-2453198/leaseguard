# 附录 C 数据字典 Data Dictionary

本附录定义租安 LeaseGuard v1.0 的 21 个核心数据实体，作为用例规格、界面原型与后续设计阶段的数据契约。字段类型按 PostgreSQL 习惯书写，时间统一为带时区的 UTC 存储、展示时转本地时区；主键统一使用 UUID，业务编号另行给出；标注「加密」的字段静态加密（AES-256），标注「哈希」的字段只存不可逆摘要，任何日志不得写入 PII 明文（NFR-PR-04），静态加密采用 AES-256（NFR-S-03）。实体按六组组织：账户与案件（A）、合同与规则（B）、风险与缺失条款（C）、存证（D）、核算（E）、争议与运营（F）。字段中出现的 `rule_version`、`clause_anchor`、`confidence` 等与 5.4 节风险卡规格、附录 A 的 FR 编号保持一致。

## C.1 实体总览与关系说明

表 C-1 实体分组与主键

| 分组 | 实体 | 主键 | 一句话职责 |
|---|---|---|---|
| A 账户与案件 | `User`、`LeaseCase` | `user_id`、`case_id` | 主体身份与案件容器 |
| B 合同与规则 | `Contract`、`ContractPage`、`Clause`、`Rule`、`RuleVersion` | 各自 `*_id` | 合同原文、条款与版本化规则 |
| C 风险与缺失 | `RiskCard`、`MissingTerm` | `card_id`、`missing_id` | 审查产物 |
| D 存证 | `EvidencePack`、`EvidenceItem` | `pack_id`、`item_id` | 入住证据链 |
| E 核算 | `DepositClaim`、`DeductionItem`、`Reconciliation` | `claim_id`、`item_id`、`recon_id` | 押金主张与核算结果 |
| F 争议与运营 | `DisputePacket`、`Deadline`、`Handoff`、`Notification`、`AuditLog`、`EvaluationSet`、`EvaluationRun` | 各自 `*_id` | 材料、时效、交接、通知、审计与评测 |

**关系主线**：一个 `User`（租客）拥有多个 `LeaseCase`；一个 `LeaseCase` 通常对应一份 `Contract`，`Contract` 由多个 `ContractPage` 组成，页面切分出多个 `Clause`。审查时 `Rule` 的某个 `RuleVersion` 命中 `Clause`，生成若干 `RiskCard`（卡上冗余保存 `rule_version` 与 `clause_anchor`，保证规则更新后旧卡仍可解释）与 `MissingTerm`。入住阶段 `LeaseCase` 生成一个或多个 `EvidencePack`，包内为 `EvidenceItem`。退租阶段 `LeaseCase` 关联一个 `DepositClaim`，主张下有若干 `DeductionItem`，核算后形成一条 `Reconciliation`。争议阶段生成 `DisputePacket` 与多个 `Deadline`；触发阈值时生成 `Handoff`，复核意见写回 `Handoff.opinion`。所有写操作产生 `AuditLog`，提醒经 `Notification` 落地。规则发布由 `EvaluationSet` 与 `EvaluationRun` 支撑，`EvaluationRun` 同时关联 `RuleVersion` 与评测指标，作为发布门禁证据。

## C.2 A 组：账户与案件

### C.2.1 User 用户

- **用途**：系统主体（租客、法律顾问、运营标注员、系统管理员）的账户、角色与同意状态。
- **关系**：1:N `LeaseCase`（租客）；1:N `Handoff`（作为承办法律顾问）；1:N `AuditLog`；1:N `Notification`。

表 C-2 User 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `user_id` | UUID | PK | 主键 |
| `phone_hash` | VARCHAR(64) | UNIQUE, NOT NULL | 手机号哈希，不存明文 |
| `wechat_openid` | VARCHAR(64) | UNIQUE, NULL | 微信授权标识，可空 |
| `role` | VARCHAR(20) | NOT NULL, CHECK IN ('tenant','counsel','operator','admin') | RBAC 角色（四类） |
| `consent_version` | VARCHAR(20) | NOT NULL | 隐私政策与敏感信息单独同意版本 |
| `status` | VARCHAR(16) | NOT NULL, DEFAULT 'active' | active / suspended / deleted |
| `created_at` | TIMESTAMPTZ | NOT NULL | 注册时间 |

### C.2.2 LeaseCase 租约案件

- **用途**：一次租约全生命周期的案件容器，串起合同、存证、核算与材料。
- **关系**：N:1 `User`；1:N `Contract`、`EvidencePack`、`DepositClaim`、`DisputePacket`、`Deadline`、`Handoff`。

表 C-3 LeaseCase 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `case_id` | UUID | PK | 主键 |
| `user_id` | UUID | FK → `User.user_id`, NOT NULL | 归属租客 |
| `case_no` | VARCHAR(24) | UNIQUE, NOT NULL | 展示用案件编号 |
| `city` | VARCHAR(20) | NOT NULL, DEFAULT '上海' | 单城市规则库标识 |
| `stage` | VARCHAR(16) | NOT NULL, CHECK IN ('review','evidence','deposit','dispute','closed') | 生命周期阶段 |
| `status` | VARCHAR(16) | NOT NULL, DEFAULT 'active' | active / archived / deleted |
| `created_at` | TIMESTAMPTZ | NOT NULL | 创建时间 |
| `closed_at` | TIMESTAMPTZ | NULL | 关闭时间（保留策略起点） |

## C.3 B 组：合同与规则

### C.3.1 Contract 合同

- **用途**：合同文件与合同级要素（租金、押金、期限等）的载体。
- **关系**：N:1 `LeaseCase`；1:N `ContractPage`、`Clause`、`MissingTerm`；1:0..1 `EvidencePack`（关联交割清单）。

表 C-4 Contract 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `contract_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `file_key` | VARCHAR(255) | NOT NULL | 对象存储键（原图/PDF） |
| `page_count` | INT | NOT NULL, CHECK (page_count BETWEEN 1 AND 20) | 页数上限 20（FR-CR-02） |
| `source_hash` | VARCHAR(64) | NOT NULL | 源文件 SHA-256 |
| `deposit_amount` | NUMERIC(10,2) | NULL, CHECK (deposit_amount >= 0) | 押金数额（BR-01） |
| `return_deadline_text` | VARCHAR(255) | NULL | 合同约定的返还时间原文 |
| `ocr_engine_version` | VARCHAR(32) | NOT NULL | OCR 版本，便于回溯 |

### C.3.2 ContractPage 合同页

- **用途**：逐页保存图像、版式与 OCR 结果，支持风险卡回定位。
- **关系**：N:1 `Contract`；1:N `Clause`。

表 C-5 ContractPage 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `page_id` | UUID | PK | 主键 |
| `contract_id` | UUID | FK → `Contract.contract_id`, NOT NULL | 所属合同 |
| `page_no` | INT | NOT NULL, UNIQUE(contract_id, page_no) | 页码（从 1 开始） |
| `image_key` | VARCHAR(255) | NOT NULL | 页面图像存储键 |
| `layout_json` | JSONB | NULL | 版式块（段落/表格/坐标） |
| `ocr_text` | TEXT | 加密, NULL | 页面文本（仅内部使用） |
| `ocr_confidence` | NUMERIC(4,3) | CHECK (0 <= ocr_confidence <= 1) | OCR 置信度 |

### C.3.3 Clause 条款

- **用途**：切分后的条款单元，是规则匹配与风险卡的锚点。
- **关系**：N:1 `Contract`、`ContractPage`；1:N `RiskCard`；1:N `DeductionItem`（作为合同依据）。

表 C-6 Clause 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `clause_id` | UUID | PK | 主键 |
| `contract_id` | UUID | FK → `Contract.contract_id`, NOT NULL | 所属合同 |
| `page_id` | UUID | FK → `ContractPage.page_id`, NULL | 所在页 |
| `clause_no` | VARCHAR(16) | NULL | 合同中的条款序号 |
| `clause_type` | VARCHAR(32) | CHECK IN ('deposit','repair','sublease','penalty','term','rent_change','other') | 条款类型 |
| `original_text` | TEXT | NOT NULL, 加密 | 条款原文 |
| `anchor_start` | INT | NOT NULL | 页内起始偏移 |
| `anchor_end` | INT | NOT NULL, CHECK (anchor_end > anchor_start) | 页内结束偏移 |

### C.3.4 Rule 规则

- **用途**：把法规、示范文本与业务规则编码为可执行规则条目，规则本身只增不改，变更体现为版本。
- **关系**：1:N `RuleVersion`；1:N `RiskCard`。

表 C-7 Rule 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `rule_id` | UUID | PK | 主键 |
| `rule_code` | VARCHAR(32) | UNIQUE, NOT NULL | 规则编码（如 CR-DEP-01） |
| `title` | VARCHAR(200) | NOT NULL | 规则标题 |
| `category` | VARCHAR(32) | NOT NULL | deposit / repair / penalty / sublease 等 |
| `br_ref` | VARCHAR(16) | NULL, CHECK (br_ref ~ '^BR-[0-9]{2}$') | 对应业务规则编号（BR-01–BR-20） |
| `severity_default` | VARCHAR(8) | NOT NULL, CHECK IN ('high','medium','low') | 默认风险等级 |
| `source_type` | VARCHAR(16) | NOT NULL, CHECK IN ('regulation','model_contract','practice') | 依据类型 |
| `active_version_id` | UUID | FK → `RuleVersion.version_id`, NULL | 当前生效版本 |

### C.3.5 RuleVersion 规则版本

- **用途**：规则的可发布单位，绑定回归报告与生效区间，是「同一案件可解释、旧案件可追溯」的基础。
- **关系**：N:1 `Rule`；1:N `RiskCard`（通过 `rule_version` 字符串冗余关联）；1:N `EvaluationRun`。

表 C-8 RuleVersion 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `version_id` | UUID | PK | 主键 |
| `rule_id` | UUID | FK → `Rule.rule_id`, NOT NULL | 所属规则 |
| `version_no` | VARCHAR(20) | UNIQUE, NOT NULL | 语义化版本号（如 v0.3.2） |
| `yaml_content` | TEXT | NOT NULL, 加密 | 规则定义（YAML） |
| `status` | VARCHAR(16) | NOT NULL, CHECK IN ('draft','gray','active','rolled_back') | 发布状态 |
| `effective_from` | TIMESTAMPTZ | NOT NULL | 生效时间 |
| `effective_to` | TIMESTAMPTZ | NULL | 失效时间 |
| `regression_report_key` | VARCHAR(255) | NULL | 回归报告存储键 |
| `approved_by` | UUID | FK → `User.user_id`, NULL | 审批管理员 |

## C.4 C 组：风险与缺失条款

### C.4.1 RiskCard 风险卡

- **用途**：审查的核心输出，一条风险命中对应一张卡，包含条款锚点、依据、建议改法与应留证据。
- **关系**：N:1 `LeaseCase`、`Clause`、`Rule`；被 UC-05、UC-10、UC-11 引用。

表 C-9 RiskCard 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `card_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `clause_id` | UUID | FK → `Clause.clause_id`, NOT NULL | 命中条款 |
| `rule_id` | UUID | FK → `Rule.rule_id`, NOT NULL | 命中规则 |
| `rule_version` | VARCHAR(20) | NOT NULL | 生成时的规则版本（不可变） |
| `risk_level` | VARCHAR(8) | NOT NULL, CHECK IN ('high','medium','low') | 风险等级 |
| `risk_statement` | TEXT | NOT NULL | 风险说明（不下法律结论） |
| `legal_basis` | TEXT | NULL | 法规/示范文本依据 |
| `suggestion` | TEXT | NULL | 建议改法 |
| `evidence_needed` | TEXT | NULL | 应留证据提示 |
| `confidence` | NUMERIC(4,3) | NOT NULL, CHECK (0 <= confidence <= 1) | 模型/规则置信度 |
| `clause_anchor` | VARCHAR(64) | NOT NULL | 条款定位（页号+偏移） |
| `status` | VARCHAR(16) | NOT NULL, DEFAULT 'draft' | draft / confirmed / dismissed |

### C.4.2 MissingTerm 缺失条款

- **用途**：按示范文本比对出的缺失项，驱动「补全建议」，与风险卡并列展示。
- **关系**：N:1 `Contract`；由 UC-04 展示，UC-05 可引用。

表 C-10 MissingTerm 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `missing_id` | UUID | PK | 主键 |
| `contract_id` | UUID | FK → `Contract.contract_id`, NOT NULL | 所属合同 |
| `term_type` | VARCHAR(32) | NOT NULL, CHECK IN ('return_deadline','repair','early_termination','sublease','deposit_clause') | 缺失项类型 |
| `expected_basis` | VARCHAR(200) | NOT NULL | 示范文本/法规依据（BR-18） |
| `impact_note` | TEXT | NULL | 缺失可能带来的影响 |
| `severity` | VARCHAR(8) | NOT NULL, CHECK IN ('high','medium','low') | 严重程度 |
| `template_version` | VARCHAR(20) | NOT NULL | 比对所用示范文本版本 |

## C.5 D 组：存证

### C.5.1 EvidencePack 存证包

- **用途**：一次入住（或补拍批次）的不可变证据集合，提供整包哈希与清单。
- **关系**：N:1 `LeaseCase`、`Contract`（交割清单）；1:N `EvidenceItem`；被 UC-10 引用为证据目录来源。

表 C-11 EvidencePack 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `pack_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `contract_id` | UUID | FK → `Contract.contract_id`, NULL | 关联合同（交割清单） |
| `pack_no` | VARCHAR(24) | UNIQUE, NOT NULL | 存证包编号 |
| `item_count` | INT | NOT NULL, CHECK (item_count >= 0) | 证据项数量 |
| `pack_hash` | VARCHAR(64) | NOT NULL | 整包清单哈希 |
| `manifest_key` | VARCHAR(255) | NOT NULL | 清单文件存储键 |
| `status` | VARCHAR(16) | NOT NULL, CHECK IN ('draft','sealed') | 草稿/已封装 |
| `sealed_at` | TIMESTAMPTZ | NULL | 封装时间 |

### C.5.2 EvidenceItem 存证项

- **用途**：单张照片/视频与核验清单项的映射，记录哈希、时间戳类型与缺口状态。
- **关系**：N:1 `EvidencePack`；被 `DeductionItem.evidence_item_ids` 引用。

表 C-12 EvidenceItem 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `item_id` | UUID | PK | 主键 |
| `pack_id` | UUID | FK → `EvidencePack.pack_id`, NOT NULL | 所属存证包 |
| `checklist_code` | VARCHAR(32) | NOT NULL | 核验清单项编码 |
| `media_key` | VARCHAR(255) | NOT NULL | 媒体文件存储键 |
| `media_type` | VARCHAR(8) | NOT NULL, CHECK IN ('photo','video') | 媒体类型 |
| `file_hash` | VARCHAR(64) | NOT NULL | 文件 SHA-256 |
| `captured_at` | TIMESTAMPTZ | NOT NULL | 拍摄时间（设备时间） |
| `timestamp_type` | VARCHAR(16) | NOT NULL, CHECK IN ('local_hash','mock_tsa','tsa') | 时间戳类型（MVP 允许模拟） |
| `gap_status` | VARCHAR(20) | NOT NULL, DEFAULT 'covered' | covered / missing / unable_to_supply |
| `note` | TEXT | NULL | 无法补拍原因等说明 |

## C.6 E 组：核算

### C.6.1 DepositClaim 押金主张

- **用途**：一次退租核算的主张头，包含押金金额、返还约定与房东主张总额。
- **关系**：N:1 `LeaseCase`；1:N `DeductionItem`；1:0..1 `Reconciliation`。

表 C-13 DepositClaim 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `claim_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `deposit_amount` | NUMERIC(10,2) | NOT NULL, CHECK (deposit_amount >= 0) | 押金数额 |
| `return_due_text` | VARCHAR(255) | NULL | 合同约定返还时间原文 |
| `landlord_claimed_amount` | NUMERIC(10,2) | NULL, CHECK (landlord_claimed_amount >= 0) | 房东主张扣款总额 |
| `landlord_statement` | TEXT | NULL | 房东主张说明 |
| `claim_source` | VARCHAR(16) | NOT NULL, CHECK IN ('contract','landlord_notice','chat') | 主张来源 |
| `created_at` | TIMESTAMPTZ | NOT NULL | 创建时间 |

### C.6.2 DeductionItem 可扣项

- **用途**：房东主张的逐条拆分，保存金额、理由、合同依据与证据，是「三列对照」的行。
- **关系**：N:1 `DepositClaim`；N:1 `Clause`（依据）；N:N `EvidenceItem`（通过 ID 数组引用）。

表 C-14 DeductionItem 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `item_id` | UUID | PK | 主键 |
| `claim_id` | UUID | FK → `DepositClaim.claim_id`, NOT NULL | 所属主张 |
| `deduction_amount` | NUMERIC(10,2) | NOT NULL, CHECK (deduction_amount >= 0) | 扣款金额 |
| `reason_category` | VARCHAR(16) | NOT NULL, CHECK IN ('damage','arrears','cleaning','other') | 理由分类 |
| `landlord_note` | TEXT | NULL | 房东说明 |
| `contract_basis_clause_id` | UUID | FK → `Clause.clause_id`, NULL | 合同依据条款 |
| `evidence_item_ids` | JSONB | NULL | 引用存证项 ID 数组 |
| `assessment` | VARCHAR(24) | NOT NULL, CHECK IN ('supported','partially','unsupported','insufficient_evidence') | 核对结论（非责任认定） |

### C.6.3 Reconciliation 核算结果

- **用途**：三列对照后的应退金额区间与计算口径；金额超过 ¥5,000 时触发 `Handoff`。
- **关系**：1:1 `DepositClaim`；被 `DisputePacket` 引用。

表 C-15 Reconciliation 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `recon_id` | UUID | PK | 主键 |
| `claim_id` | UUID | UNIQUE, FK → `DepositClaim.claim_id`, NOT NULL | 所属主张 |
| `total_deposit` | NUMERIC(10,2) | NOT NULL | 押金总额 |
| `total_deduction_supported` | NUMERIC(10,2) | NOT NULL, CHECK (total_deduction_supported >= 0) | 有依据的扣款合计 |
| `refundable_min` | NUMERIC(10,2) | NOT NULL | 应退区间下限 |
| `refundable_max` | NUMERIC(10,2) | NOT NULL, CHECK (refundable_max >= refundable_min) | 应退区间上限 |
| `calc_basis` | TEXT | NOT NULL | 计算口径与假设说明 |
| `evidence_gap_count` | INT | NOT NULL, DEFAULT 0 | 证据缺口数量 |
| `status` | VARCHAR(16) | NOT NULL | draft / final / handoff |

## C.7 F 组：争议、时效、交接、通知、审计与评测

### C.7.1 DisputePacket 争议材料包

- **用途**：按通道生成的证据目录、事实时间线、文书草稿与提交清单，只导出不代提交。
- **关系**：N:1 `LeaseCase`、`Reconciliation`；1:N `Deadline`；可触发 `Handoff`。

表 C-16 DisputePacket 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `packet_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `recon_id` | UUID | FK → `Reconciliation.recon_id`, NULL | 关联核算 |
| `channel` | VARCHAR(16) | NOT NULL, CHECK IN ('12315','mediation','small_claim') | 争议通道 |
| `template_version` | VARCHAR(20) | NOT NULL | 通道模板版本 |
| `timeline_json` | JSONB | NOT NULL | 事实时间线 |
| `evidence_index_key` | VARCHAR(255) | NOT NULL | 证据目录存储键 |
| `draft_doc_key` | VARCHAR(255) | NOT NULL | 文书草稿存储键 |
| `status` | VARCHAR(16) | NOT NULL | draft / confirmed / exported |

### C.7.2 Deadline 时效

- **用途**：返还、调解、诉讼等关键期限与提醒配置，是 UC-12 的数据基础。
- **关系**：N:1 `LeaseCase`；N:0..1 `DisputePacket`、`DepositClaim`。

表 C-17 Deadline 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `deadline_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `packet_id` | UUID | FK → `DisputePacket.packet_id`, NULL | 来源材料包 |
| `claim_id` | UUID | FK → `DepositClaim.claim_id`, NULL | 来源核算 |
| `type` | VARCHAR(24) | NOT NULL, CHECK IN ('refund_return','mediation','litigation','export_reminder') | 期限类型 |
| `due_date` | DATE | NOT NULL | 到期日 |
| `basis_note` | TEXT | NOT NULL | 依据说明；法规未明确处标注为待用户/律师核实 |
| `remind_offsets` | JSONB | NULL | 提前提醒配置（如 [-7,-1,0] 天） |
| `status` | VARCHAR(16) | NOT NULL, DEFAULT 'active' | active / done / dismissed |

### C.7.3 Handoff 人工交接

- **用途**：记录转人工的原因、上下文快照、承办人与复核意见，是自主边界与责任链的关键证据。
- **关系**：N:1 `LeaseCase`；N:1 `User`（承办法律顾问）；被 UC-11、UC-16 使用。

表 C-18 Handoff 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `handoff_id` | UUID | PK | 主键 |
| `case_id` | UUID | FK → `LeaseCase.case_id`, NOT NULL | 所属案件 |
| `trigger_reason` | VARCHAR(32) | NOT NULL, CHECK IN ('amount_over_5000','litigation','user_request','low_confidence_high_risk') | 触发原因 |
| `snapshot_key` | VARCHAR(255) | NOT NULL | 上下文快照存储键（脱敏后） |
| `status` | VARCHAR(20) | NOT NULL, CHECK IN ('queued','accepted','completed','cancelled','escalated') | 状态 |
| `assigned_counsel` | UUID | FK → `User.user_id`, NULL | 承办法律顾问 |
| `due_at` | TIMESTAMPTZ | NOT NULL | 反馈时限（默认 48 h） |
| `opinion` | TEXT | NULL | 复核意见 |
| `opinion_scope_ok` | BOOLEAN | NOT NULL, DEFAULT FALSE | 是否通过边界校验（不得含法律结论） |
| `closed_at` | TIMESTAMPTZ | NULL | 关闭时间 |

### C.7.4 Notification 通知

- **用途**：站内信、短信、邮件的发送记录，载荷脱敏、可退订。
- **关系**：N:1 `User`；可关联任意业务实体（多态引用）。

表 C-19 Notification 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `notice_id` | UUID | PK | 主键 |
| `user_id` | UUID | FK → `User.user_id`, NOT NULL | 接收人 |
| `channel` | VARCHAR(8) | NOT NULL, CHECK IN ('inapp','sms','email') | 通道 |
| `template_code` | VARCHAR(32) | NOT NULL | 模板编码 |
| `payload_json` | JSONB | NOT NULL | 脱敏载荷（不含合同原文/金额明细） |
| `related_entity_type` | VARCHAR(32) | NULL | 关联实体类型 |
| `related_entity_id` | UUID | NULL | 关联实体主键 |
| `status` | VARCHAR(12) | NOT NULL | queued / sent / failed / cancelled |
| `unsubscribe_flag` | BOOLEAN | NOT NULL, DEFAULT FALSE | 是否退订 |

### C.7.5 AuditLog 审计日志

- **用途**：所有敏感操作的追加式审计，保留 ≥1 年，支撑安全与合规核查。
- **关系**：N:1 `User`（可空，含系统操作）。

表 C-20 AuditLog 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `audit_id` | BIGSERIAL | PK | 自增主键 |
| `user_id` | UUID | FK → `User.user_id`, NULL | 操作者（系统任务为空） |
| `action_code` | VARCHAR(48) | NOT NULL | 动作编码（如 REVIEW_CREATE、EXPORT_DATA） |
| `entity_type` | VARCHAR(32) | NOT NULL | 操作实体 |
| `entity_id` | UUID | NULL | 实体主键 |
| `result` | VARCHAR(12) | NOT NULL, CHECK IN ('success','failure','denied') | 结果 |
| `ip_hash` | VARCHAR(64) | NULL | IP 哈希（不存明文） |
| `trace_id` | VARCHAR(64) | NOT NULL | 链路追踪 ID |
| `created_at` | TIMESTAMPTZ | NOT NULL | 时间（不可修改） |

### C.7.6 EvaluationSet 标注回归集

- **用途**：规则发布前的评测样本集元数据，记录规模、分层与标注一致性。
- **关系**：1:N `EvaluationRun`。

表 C-21 EvaluationSet 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `set_id` | UUID | PK | 主键 |
| `name` | VARCHAR(64) | NOT NULL | 名称（如合成合同集 v1.0） |
| `version` | VARCHAR(20) | NOT NULL, UNIQUE(name, version) | 版本 |
| `sample_count` | INT | NOT NULL, CHECK (sample_count > 0) | 样本数（目标 ≥300 合成 + 30 脱敏真实） |
| `layout_types` | JSONB | NOT NULL | 5 类版式分层 |
| `city_scope` | VARCHAR(20) | NOT NULL | 城市范围（上海起步） |
| `kappa` | NUMERIC(4,3) | NULL | 3 人交叉标注 Cohen's κ（目标 ≥0.75） |

### C.7.7 EvaluationRun 评测运行

- **用途**：一次回归评测的指标与门禁结论，作为规则版本发布证据。
- **关系**：N:1 `EvaluationSet`、`RuleVersion`、`User`（执行人）。

表 C-22 EvaluationRun 关键字段

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| `run_id` | UUID | PK | 主键 |
| `set_id` | UUID | FK → `EvaluationSet.set_id`, NOT NULL | 评测集 |
| `rule_version_id` | UUID | FK → `RuleVersion.version_id`, NOT NULL | 被评规则版本 |
| `model_version` | VARCHAR(32) | NULL | 模型/提示版本 |
| `metrics_json` | JSONB | NOT NULL | recall / precision / macro-F1 / κ 等 |
| `gate_result` | BOOLEAN | NOT NULL | 是否达到发布门禁 |
| `report_key` | VARCHAR(255) | NULL | 报告存储键 |
| `executed_at` | TIMESTAMPTZ | NOT NULL | 执行时间 |

**一致性说明**：`RiskCard` 的 `rule_id`、`rule_version`、`confidence`、`clause_anchor`、`legal_basis` 与 5.4.2 节风险卡规格逐字段对应；`EvidenceItem.file_hash`/`timestamp_type` 与 5.4.3 节哈希归档流程对应；`Reconciliation` 的应退区间与 `DeductionItem.assessment` 与 5.4.4 节三列对照对应；`Handoff.trigger_reason` 的四个枚举值与 5.4.6 节的四个触发条件一一对应。若后续新增实体或字段，须同步更新本附录与附录 A 的 FR 验收标准。
