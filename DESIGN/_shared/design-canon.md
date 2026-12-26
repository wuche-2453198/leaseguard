# Design Canon v1.0 —— Part II 唯一事实底座

> 2026-11-09 · 维护：Lead · 适用：`DESIGN/src/**` 全部章节、模型、图、幻灯片
> **优先级**：数字/需求/口径以 `SRS/_shared/v2-canon.md` 为准（本文件只搬运，不改写）；设计决策以本文件 + `DECISIONS.md` + `02-adrs.md` 为准。冲突时先停下问 Lead，**不得自行发明**。

---

## 0. 一句话与边界

租安 LeaseGuard —— 面向个人租客的租房合同风险审查与押金维权 agent。Part II 把 Part I 的 SRS 转成可指导 Part III 实现的设计：三视角架构 + 关键决策（ADR）+ 设计模型 + 需求精化 + UI/UX + 开放问题 + AI 反思 + 参考文献 + 贡献。

**本阶段不做**：法律意见、真实供应商合同、多城市规则、自动提交流程、完整多租户 SaaS、Part III 之外的实现细节。

---

## 1. 设计决策定版（D1–D10，详见 DECISIONS.md）

| ID | 决策 | 定版 | 状态 |
|---|---|---|---|
| D1 | 试点期可靠性 | RPO 1 h、可用性「尽力而为」，R1.0 按预算恢复 | ✅ 已确认 |
| D2 | 架构方向 | 模块化单体 + 六边形 + 异步队列；确定性状态机；规则裁决 + LLM 抽取/解释；不做 RAG/多 agent/微服务/k8s | ✅ 已确认 |
| D3 | UI 设计 | LeaseLine 已定稿：10 屏 + 5 移动样张；A/C 与上一轮方案已删除，只保留 B；界面与确认规则见 05 §5.1–5.4 | ✅ |
| D4 | 技术默认 | LiteLLM+**DeepSeek V4.1 Flash**；PP-StructureV3+Docling；PostgreSQL 16+MinIO；REST+OpenAPI+SSE；自研受限 YAML DSL；pytest+自研 runner | ✅ 已确认（LLM 偏好 DeepSeek） |
| D5 | 交付形态 | 主文档 + 独立设计模型 PDF + 完整可复现源文件 + slides；按交付覆盖、正确性、一致性与可读性验收 | 2026-11-13 修订 |
| D6 | 语言/字数 | 中文正文 + 英文术语；Design Summary ≈900 中文字 | 默认 |
| D7 | 需求变更 | CHG-01 至 CHG-14，保留 SRS 原文和编号 | 2026-11-19 修订 |
| D8 | 分工 | 成员1=展示/Summary/需求/贡献；成员2=Agent/架构/ADR/开放问题；成员3=前段模型/UI/参考统筹 | 默认 |
| D9 | AI 披露 | SRS 第 11 章六项 + Part II 新增（含纠错实例） | 默认 |
| D10 | 编号 | 图/表用设计 ID，不沿用 SRS 图号 | 默认 |

---

## 2. 技术栈定版（写进 01-architecture 的技术架构表；每行需给备选）

| 层 | 选择 | 备选（必须写进文档） | 关联 ADR |
|---|---|---|---|
| 架构风格 | 模块化单体 + 六边形 + Web-Queue-Worker | N-Tier / 微服务 / Serverless | ADR-01 |
| Agent 编排 | 自研确定性状态机 + 工具注册表 + 预算守卫 | LangGraph（Plan B，3 人日阈值）/ Temporal / Dify / Agents SDK | ADR-02 |
| 决策分工 | LLM 抽取 → 规则裁决 → LLM 解释；条号只读规则库 | 全 LLM / 全规则 | ADR-03 |
| 文档处理 | PaddleOCR PP-StructureV3 主 + Docling 备；统一 clause 契约 | 云 OCR / MinerU / unstructured | ADR-04 |
| 后端 | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2.x | Django / Node/NestJS | — |
| 前端 | React 18 + TypeScript + Vite；沿用 Part I 设计系统 | SSR/Next.js、多页 H5 | — |
| 数据 | PostgreSQL 16 + MinIO（S3 兼容） | 单库单桶 / NoSQL / 云 OSS | ADR-05/13 |
| 异步 | Redis 7 + Celery 5（分段队列 + 幂等键 + SSE 进度） | Temporal / 自研队列 / outbox | ADR-10 |
| 规则 | 自研受限 YAML DSL + Git + semver + 只读快照 | Drools / JSONLogic / CEL / 纯 LLM | ADR-03/07 |
| LLM 网关 | LiteLLM（统一端点、per-key 预算、逐请求成本）+ **DeepSeek V4.1 Flash**（默认） | 阿里云百炼 qwen-plus / 单供应商硬编码 / 自建模型 | ADR-05 |
| 出域 | Egress Builder 单收口 + 反向字段/内容/目的地校验 + Presidio/自建中文 recognizer | 应用内直调 / 黑名单删除 | ADR-05 |
| 证据/审计 | SHA-256（原始字节）+ 哈希链审计 + governance 对象锁 + TSA 接口 | 普通表 / compliance 锁 / 第三方公证 | ADR-06 |
| 权限 | RBAC 四角色 + 案件级 ACL + 管理端 MFA；执行点在应用服务层 | 仅 RBAC / ABAC / 网关单点 | ADR-08 |
| 检索 | MVP 不做向量检索 | RAG 法条库 / 纯关键词 | ADR-14 |
| 评测 | pytest + 自研条款级 eval runner；LLM-as-judge 只判解释 | 纯 LLM judge / 纯人工 | ADR-07 |
| 可观测 | OpenTelemetry + 可选自托管 Langfuse；trace 与 audit 分离 | 仅日志 / SaaS | ADR-12 |
| 部署 | 单节点 Docker Compose（2C4G 起，推荐 u2a；WAL + 对象快照） | 托管 RDS/OSS / k8s / Serverless | ADR-11 |

> 版本号只写主版本（设计基线），不在文档里写未核实的精确小版本。

> **LLM 计费口径**：DeepSeek V4.1 Flash 的单价/零留存契约**待核实**；成本估算只在 Part III 实测后更新，设计文档引用「≤¥0.60/次」的 SRS 上限，不写具体单价。

---

## 3. 编号与图号规则

| 前缀 | 用途 | 数量 |
|---|---|---|
| ADR-01…14 | 架构决策记录 | 14 |
| C4-01 / C4-02 / C4-03 / C4-04 | L1 上下文 / L2 容器 / L3 组件 / 动态视图 | 4 |
| EGR-01 | 出域数据流图（DFD） | 1 |
| LOG-01 | 租赁案件业务逻辑架构 | 1 |
| DEP-01 | 部署图 | 1 |
| CLS-01…04 | 类图切片（案件与存证 / 审查与规则 / 核算与材料 / 自治交接与平台） | 4 |
| SEQ-01…04 | 顺序图（审查 / 核算 / 争议交接 / 规则发布） | 4 |
| STM-01…03 | 状态机（Case / HandoverTask / RuleVersion） | 3 |
| TOOL-01…08 | 8 工具接口契约表 | 8 |
| QAS-01…10 | 质量属性场景 | 10 |
| CHG-01…14 | 需求变更日志 | 14 |
| OI-01…15 | 开放问题与 Part III 验证 | 15 |
| INV-01…16 | 领域不变量 | 16 |
| REF-01…10 | 注释参考文献 | 10 |
| FR/NFR/UC/A-JR | 沿用 SRS 编号，不改 | — |

**图号规则**：正文引用「见图 C4-02」；图题 `图 C4-02 容器图`。**不沿用 SRS 的图 5-1/8-1 编号**（已占用）。

**章号规则（统稿定版）**：**文件号 = 章号**。`00-summary` 为第 0 章（设计摘要）；`01-architecture` 第 1 章；`02-adrs` 第 2 章；`03-models` 第 3 章；`04-requirements` 第 4 章；`05-uiux` 第 5 章；`06-open-issues` 第 6 章；`07-references` 第 7 章；`08-ai-reflection` 第 8 章；`09-contributions` 第 9 章。

**表号规则**：表按所在章顺序编号（`表 1-1`、`表 4-1`、`表 5-1`…）；设计 ID（TOOL-01、QAS-01、CHG-01、OI-01、REF-01）用于跨章追溯与表内条目，**不替代章序表号**。引用写「见表 4-1」「见 CHG-13」。

**引用 SRS 的图表必须加 `SRS` 前缀**（如 `SRS 表 7-5`、`SRS 图 5-1`），避免与 Part II 本章表号混淆。

### 3.1 新增需求编号登记（SRS 编号不变，仅新增以下 7 个）

| 新编号 | 含义 | 来源 CHG | 状态 |
|---|---|---|---|
| FR-AG-09 | 审查任务分阶段进度事件与失败恢复（重试/续跑/部分结果） | CHG-01 | Accepted |
| FR-AG-10 | 幂等键与并发口径（复用结果，不重复建案与计费） | CHG-02 | Accepted |
| FR-AC-07 | 保留与删除优先级（用户删除 > 争议保留 > 3 年；哈希留、原文删） | CHG-04 | Accepted |
| FR-AC-08 | 出域网关唯一出口、反向字段/内容/目的地校验、失败阻断与出域台账 | CHG-05 | Accepted |
| FR-EV-07 | 时间戳 Provider 抽象与法律效力标注 | CHG-07 | Accepted |
| NFR-M-04 | 评测报告绑定代码/规则/数据集三版本；退化样例可复现 | CHG-09 | Accepted |
| NFR-M-05 | 低置信阈值/灰度比例/费用区间版本化配置 | CHG-12 | Accepted |


---

## 4. 关键数字（写进文档必须与 SRS canon 一致）

| 指标 | 数值 |
|---|---|
| 端到端审查 | P95 ≤ **180 s**（≤20 页合同 / ≤30 张照片） |
| 首屏进度 | ≤ **3 s**；页面交互 P95 ≤1 s；OCR 单页 P95 ≤3 s |
| 高风险 recall | ≥ **95%**；全量 recall ≥90%；precision ≥85% |
| macro-F1 / 字段 F1 / OCR 字符 | ≥0.85 / ≥0.95 / ≥98% |
| 评测集 | ≥300 合成 + 30 真实脱敏；κ ≥0.75 |
| 单次审查 / 完整案件 / 月预算 | ≤¥0.60 / ≤¥1.50 / ≤¥300（Part III实测核验） |
| 单任务预算 | ≤8 步 / ≤60k token |
| 可用性 / RPO / RTO | ≥99.5% / ≤15 min / ≤4 h —— **试点期显式降级 RPO 1 h、可用性尽力而为（CHG-13）** |
| 存证校验 | SHA-256 **100%**；失败阻断导出 |
| 审计 | 六类事件、不可篡改、≥1 年 |
| 隐私 | 原件出域 **0**；日志 PII **0**；供应商零留存/不训练/境内；删除 ≤15 工作日；默认保留至关闭后 3 年 |
| 人工交接 | 阈值 **>¥5,000** / 诉讼或仲裁 / 用户主动 / 低置信+高风险；**48 h** 接单；接单前可撤回 |
| 自主等级 | A0 仅建议 / A1 确认后执行 / A2 授权内自动 / **A3 永久禁用** |
| 工具白名单 | 8 个（`ocr_extract`/`clause_extract`/`rule_match`/`evidence_hash`/`deposit_calc`/`doc_generate`/`notice_send`/`human_handoff`） |
| 合规 | OWASP ASVS L2（版本待核，不写具体版本号）；TLS 1.3；静态 AES-256；RBAC 四角色 + 案件级 ACL；管理端 MFA |

---

## 5. 统一口径（逐字复用，不得改写）

**人工交接一句话**：
> 转人工 = 系统在四类阈值任一命中时**自动创建**交接任务（A2，可撤回）；顾问处理与用户采纳为 A1；对外动作由用户确认；A3 永久禁用。

**四类阈值**：争议金额 > ¥5,000、进入诉讼或仲裁、用户主动要求、模型置信度低于阈值且命中高风险。

**A0–A3**：A0 仅建议；A1 确认后执行；A2 授权内自动（可逆/内部/低影响）；A3 高影响自动，**永久禁用且无 API/无 UI/无状态**。

> 2026-11-19 表述约定：交付文档正文用中文等级名（仅建议、确认后执行、授权内自动、永久禁用），首次出现处以表 1-3 给出 A0–A3 对照；原型界面与 SRS 仍用 A0–A3 简写。内部决策记录（ADR）编号不进入交付文档，改按主题叙述。

**法律口径**：只写「可能/高风险/建议复核/需人工确认」；禁止「违法/必退/胜诉/一定能要回」；不宣称统一法定押金返还期限。

---

## 6. 术语（写作用，完整 18 条见 SRS 第 6 章）

租客 Tenant / 房东 Landlord / 押金 Deposit / 定金 Earnest Money / 交割清单 Handover Checklist / 自然损耗 Fair Wear and Tear / 维修义务 Repair Obligation / 转租 Sublease / 二房东 Sub-landlord / 风险卡 Risk Card / 缺失条款 Missing Term / 证据缺口 Evidence Gap / 存证包 Evidence Pack / 可信时间戳 Trusted Timestamp / 可扣项 Deduction Item / 押金核算 Deposit Reconciliation / 争议材料包 Dispute Packet / 时效日历 Deadline Calendar / 规则库 Rule Library / 规则版本 Rule Version / 人工交接 Human Handoff / 自主边界 Autonomy Boundary / 授权记录 Agency Justification Record。

---

## 7. 写作规范（所有 writer 必须遵守）

1. **结论先行**：每节第一句给结论或用途；不写「本章将……」「下面我们……」「我们计划……」。
2. 每段 ≤4 句；能用列表/表格就不用长段；每张表 ≤12 行（清单表除外）。
3. **每个架构决策必须写**：Context → Options（≥2）→ Decision → Consequences → Related。
4. **每张设计图必须配 150–250 字叙述**，说明「这张图回答什么问题、关键边界在哪、为什么这么切」。
5. 不写实现细节到需求条目里；不写未核实的数字/条号/版本号；不出现 TODO/待定/大概。
6. 英文术语首次出现给英文；术语按 §6 统一。
7. 图/表引用用设计 ID；正文不写页码。
8. AI 生成文本必须经人复核；writer 需在交付消息里列出「用了哪些来源、哪些是推断」。

---

## 8. 构建与检查

```bash
# 图（PlantUML 源 → PNG）
bash tools/render_puml.sh   # 或按 SRS/models/README.md 的方式指定目录

# 文档（Markdown → DOCX → PDF）——待 Design 版构建器
python3 tools/build_design.py

# 机检（待写）
python3 tools/check_design.py
```

- 所有图源入库（`DESIGN/models/puml`、`DESIGN/models/png`、`DESIGN/models/figs`）。
- `tools/check_design.py` 检查：九项齐全、图号连续且文件存在、ADR 必填字段、CHG 四要素、QAS 度量、OI 验证方法、REF 字数 200–300、数字白名单、禁用词、术语一致。

---

## 9. 文件所有权（写入边界）

| 角色 | 独占写入 |
|---|---|
| Lead | `DESIGN/README.md`、`DECISIONS.md`、`_shared/design-canon.md`、`status.md`、`src/sections/00-cover.md`、`00-summary.md`、构建/检查脚本、`dist/` |
| arch-writer | `src/sections/01-architecture.md`、`02-adrs.md` |
| models-writer | `src/sections/03-models.md`、`models/puml/**`、`models/png/**`、`models/figs/**` |
| req-writer | `src/sections/04-requirements.md`、`06-open-issues.md` |
| ux-refs-writer | `src/sections/05-uiux.md`、`07-references.md`、`08-ai-reflection.md`、`09-contributions.md` |

只写自己名下文件；需要他人内容时引用 ID，不复制段落。不要运行最终整体构建（Lead 统一构建）。

## 10. 本轮有效设计边界（2026-11-13）

- §1.7为执行契约：字段/内容/目的地联合检查；真实数据接入须取得供应商合同证据。
- Case在创建TaskRun的数据库事务冻结规则版本并写outbox；结果保存不重新冻结。
- 单次执行含续跑≤8步，重试/交接计步，预留交接步；累计输入/输出/计费推理token≤60k。
- 案件阶段与交接独立；任一活动阶段可关闭/删除，清理全部历史版本与副本、备份后才标Deleted。
- 只有解释失败且规则输入完整时可标AI解释缺失；OCR/抽取失败必须标结果不完整。
- A1绑定当前内容、核算版本、去向与指纹；变化后失效，取消不执行。原型记录为演示，后端仍须校验。
- RPO 1 h/RTO 4 h为目标，独立故障域、基础备份/WAL/对象/删除台账恢复须在Part III验证。

## 11. 按原作业精简后的有效写作口径（2026-11-13）

本节优先于上述旧写作配额：课程要求九项内容、三视角与关键决策理由、系统级图及叙述、结构/交互模型、Agent关注点、需求变更、UI/UX、PoC风险、AI反思、注释参考和成员贡献。未规定ADR/OI/QAS/图/参考条目数量，也未规定每图150–250中文字或ADR六问。§3的数量仅登记已有资产，不强制全部重复进入正文；模型、不变量及需求标识仍可追溯。

## 12. PRE 反馈修订口径（2026-11-19）

- 合成场景复用沪租 2026-03-018。房东主张地板划痕修复费 ¥1,500，核算 v1 缺少入住对照。租客补录入住时已拍的合成照片，照片显示地板当时已有划痕。核算 v2 更新判断依据，参考返还区间仍为 ¥4,200–5,000，原确认按输入版本失效。
- 案件阶段、正在浏览的线路和顾问交接分别展示。无入住存证可按 UC-08/09 带缺口核算。材料模板可预览，组装本案材料须已有当前核算确认。补证导致已确认材料成为历史版本，确认当前核算后再组装，逐项确认后导出。
- 交接金额阈值使用案件的争议金额。押金总额、房东分项主张与参考返还区间各有业务含义。48 h 未接单升级从任务持久创建起算，包括通知失败的情形。
- CHG-14 追溯 SRS 已有用例和编号。Part II 证据来自合成数据、设计模型和原型走查。持久化、并发时序及可用性目标由 Part III 实测。

主文档保留六组关键决策、两张架构图、两张核心UML、两张UI图；六条参考注释正文各200–300英文词。变更单表记录，开放问题按五组实验组织；§1.7与§5.3分别为执行边界与确认规则。旧detail底稿不再视为当前主文档，只有detail/03用于完整模型文件。成员职责见第9章，实际贡献须本人核对；旧贡献比例不是本轮事实统计。
