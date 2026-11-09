# 1 架构与关键决策 Architecture and Key Decisions

本章给出 Assignment 2 §A 的八项必答内容：1.1 逻辑、1.2 部署、1.3 技术、1.4 决策与 agentic、1.5 质量属性、1.6 风险与出域边界；决策全文见第 2 章 ADR-01～14。

## 1.0 问题与硬约束

**设计重定义**：LeaseGuard 不是法律问答机器人，而是**证据流水线**——LLM 只做两端（抽取、解释），判定与流程放在中间的规则引擎与确定性状态机，对外动作留在人手上。架构由四条硬约束推出，不是由技术偏好推出。

表 1-1 四条硬约束及其架构后果

| 硬约束 | 数值（canon 口径） | 架构后果 |
|---|---|---|
| 准确率门禁 NFR-A-01～A-04 | 高风险 recall ≥95%、全量 ≥90%、precision ≥85%、macro-F1 ≥0.85、字段 F1 ≥0.95、OCR ≥98% | 规则引擎 + 版本化规则库 + 条款级回归门禁 + 置信度传播；LLM 只抽取与解释（ADR-03/07） |
| 隐私出域 NFR-PR-01/02 | 原件出域 0；日志 PII 0；供应商零留存、不训练、境内 | 出域唯一收口 + 反向字段白名单 + 脱敏失败阻断（ADR-04/05，图 EGR-01） |
| 自治边界 NFR-A-09/A-10 | 对外动作 100% 由租客确认；四阈值自动建单；A3 永久禁用 | 编排器内置 AutonomyGate；交接为一等模块；Tool Registry 无 A3 条目（ADR-09，图 C4-03） |
| 成本与延迟 NFR-P-01、A-06/A-07 | P95 ≤180 s；单次 ≤¥0.60；单任务 ≤8 步、≤60k token | 异步分段管线 + 预算守卫 + 模型路由 + 降级阶梯（ADR-01/02/10） |

四条约束互相冲突：准确率要更多上下文与重试，隐私要求最小化出域，成本与延迟要求少调用。取舍是**把不确定性关进确定性外壳**：规则与状态机保证可归因，LLM 只在两端工作，预算与授权由独立守卫卡住。

关键假设：单节点约 30 名 beta 租客、本地 OCR 指私有服务器进程、时间戳 MVP 为模拟、规则库人工维护、首期只覆盖上海。八项必答落点：逻辑 1.1、部署 1.2、技术 1.3、决策 1.4 与第 2 章、质量 1.5、风险 1.6；系统级图见 C4-01～C4-04、DEP-01、EGR-01。

## 1.1 逻辑架构

结论：**模块化单体 + 六边形端口适配器 + Web-Queue-Worker**，内部 8 个限界上下文，依赖方向永远向内（Interface Adapters → Application → Domain → Infrastructure），领域层不依赖框架与供应商。

表 1-2 架构风格三选一

| 候选 | 关键优缺点 | 结论 |
|---|---|---|
| N-Tier 单体 | 最简、团队最熟；但业务与基础设施耦合，隐私边界难证明 | 仅作六边形内核基础 |
| **模块化单体 + 六边形 + WQW** | 业务与基础设施解耦、出域网关天然唯一边界、单节点可运维；但需自律维持边界、无水平扩展 | **采用（ADR-01）** |
| 微服务 + 事件驱动 + k8s | 可独立扩容；但 3 人运维不起，分布式一致性破坏「审计与业务同事务」 | 拒绝，写入 ADR-01 备选 |

表 1-3 八个限界上下文

| # | 上下文 | 职责与核心对象（对应用例） |
|---|---|---|
| ① | 账户与授权 | 登录、角色、同意、自主策略、导出与删除（UC-01/13/14） |
| ② | 案件与合同 | Case、Contract、ContractPage、Clause、StructuredField（UC-02/03/04） |
| ③ | 审查与规则 | RiskCard、MissingTerm、RevisionLetter、RuleLibrary/RuleVersion（UC-03/04/05/15） |
| ④ | 存证 | HandoverChecklist、EvidencePack、EvidenceItem、EvidenceGap（UC-06/07） |
| ⑤ | 核算 | DepositReconciliation、LandlordClaim、DeductionItem（UC-08/09） |
| ⑥ | 争议材料与交接 | DisputePacket、DeadlineCalendar、HandoverTask（UC-10/11/12/16） |
| ⑦ | Agent 编排 | TaskRun、PlanStep、ToolInvocation、BudgetMeter、GuardrailEvent（横切四段） |
| ⑧ | 平台横切 | AuditEvent、Notification、CostRecord、EgressRecord、RegressionReport（横切 + UC-15） |

四段 MVP 不是四个系统：共用同一 Case 聚合、同一版本规则快照与同一条审计链（NFR-M-02、NFR-S-03）。

![图 C4-02 容器图（C4 L2）](models/png/arch/c4-02-container.png)

图 C4-02 回答「为什么是这些容器」：切分依据是四条边界而非技术栈——出域网关独立成唯一外联容器（隐私边界），编排 Worker 与本地 OCR 承载重活（异步边界），规则引擎与评测流水线各自成容器（可测试边界），模型、时间戳、通知都收在网关之后（可替换边界）。PostgreSQL 承载业务与审计哈希链，MinIO 放原件与存证包，Redis 只做队列与缓存。Web SPA 与管理端分离，后者承载规则发布与顾问交接。这张图也解释了为什么不做微服务：四段共用同一个 Case 聚合与同一条审计链，跨服务会破坏「审计与业务同事务」这一证据链前提。

系统上下文以文字代替（图 C4-01）：界内只有 LeaseGuard 的四段闭环与 8 个白名单工具；界外四类依赖按敏感度分开——LLM 供应商只收反向白名单后的最小 payload，时间戳服务只收哈希，通知网关只走已授权渠道，12315/调解/法院只接收租客自行导出的材料。图 C4-01 的三条边界直接可读：房东/中介不是系统参与者、系统无代提交路径、转人工由系统自动创建任务（A2）。

![图 C4-03 组件图（C4 L3）：合同审查编排管线](models/png/arch/c4-03-component-review.png)

图 C4-03 回答「一次审查里谁被调用、步数与费用怎么被卡住」：Case Orchestrator 是唯一决策者，请求先过 GuardrailChain，再经 Step Registry 选步、经 Tool Registry 取工具。BudgetMeter 逐步计量步数、token 与费用，超限由 FallbackRouter 降级而非静默截断；CheckpointStore 记录每步输入指纹与规则版本，使回放与错误归因成立。Step Registry 的 8 步模板让流程有限可穷举，动态分支只留给低置信、缺字段与证据缺口；预算守卫把 8 步与 60k token 写成代码里的 if，而不是提示词里的请求。Tool Registry 中没有 A3 条目，代提交、代发送在系统里不存在调用路径。

![图 C4-04 动态视图（C4 Dynamic）：一次合同审查](models/png/arch/c4-04-dynamic-contract-review.png)

图 C4-04 回答「agent 跑起来是什么样」：API 幂等建案，编排器过输入与授权守卫，本地 OCR 出文本与逐页置信度，出域网关以代名化后的最小字段调用 clause_extract，规则引擎按冻结版本比对，输出守卫做条号存在性校验，最后落风险卡与台账。两条分支被刻意画出：阈值命中时自动建交接任务并通知；预算或失败超限时降级为规则结果并标注「AI 解释缺失」。LLM 只出现在两次翻译里，流程与判定始终由确定性代码掌握。

## 1.2 部署架构

部署为单节点 Docker Compose：web、api、worker、ocr、egress-gateway 与 PostgreSQL 16 / Redis 7 / MinIO 同机，dev → CI → pilot 三段共用同一镜像。网络策略只允许 egress-gateway 出网，「原件不出域」可用一条策略加一次抓包证明。

![图 DEP-01 部署图](models/png/arch/dep-01-deployment.png)

图 DEP-01 回答「跑在哪、边界如何被证明」：单节点承载 caddy、web、api、worker、ocr、egress-gateway 与三种存储，backup 做 WAL 归档与每小时对象增量。关键不是容器数量而是网络策略——只有 egress-gateway 允许出网，因此「原件不出域」可用策略加抓包证明。备份为 15 min WAL 归档加每小时对象增量，dev、CI、pilot 三段共用同一镜像、只有配置差异；成本被 ≤¥300/月 的试点预算反向约束，这也是不做多机、GPU 与托管集群的根本原因。可靠性按 CHG-13 显式降级：试点期 RPO 1 h、可用性尽力而为、RTO ≤4 h，R1.0 再按预算恢复 99.5% / 15 min。

## 1.3 技术架构

选型服从四条硬约束：能过准确率门禁、能证明不出域、能卡住自治边界、能在预算内跑完；每行都给出被拒绝的备选。

表 1-4 技术栈（选择 / 主要备选 / 理由 / ADR）

| 层 | 选择（设计基线） | 主要备选 | 理由 | ADR |
|---|---|---|---|---|
| 架构风格 | 模块化单体 + 六边形 + WQW | N-Tier / 微服务 + k8s / Serverless | 单节点可运维、边界可证明 | ADR-01 |
| Agent 编排 | 自研确定性状态机 + Step/Tool Registry + 预算守卫 | LangGraph（Plan B）/ Temporal / Dify / Agents SDK | 流程即代码、每步可 pytest、零锁定 | ADR-02 |
| 决策分工 | LLM 抽取 → 规则裁决 → LLM 解释 | 全 LLM / 全规则 | recall 可归因、precision 可收紧 | ADR-03 |
| 文档处理 | PP-StructureV3 主 + Docling 备，统一条款契约 | 云 OCR / MinerU / unstructured | 原件不出域、换引擎不改业务 | ADR-04 |
| 后端 | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2.x | Django / Node/NestJS | 异步与 OCR/LLM 生态一致 | — |
| 前端 | React 18 + TypeScript + Vite（SPA；设计系统重建中） | SSR / Next.js、多页 H5 | 单一 SPA 承载四段流程 | — |
| 数据 | PostgreSQL 16 + MinIO（S3 兼容） | 单库单桶 / NoSQL / 云 OSS | 审计与业务同库；对象锁与版本 | ADR-05/13 |
| 异步 | Redis 7 + Celery 5：分段队列 + 幂等键 + SSE | Temporal / 自研队列 / outbox | 3 人可运维、排队可见 | ADR-10 |
| 规则与评测 | 受限 YAML DSL + Git semver + 只读快照；pytest + 条款级 eval runner | Drools / JSONLogic / CEL；纯 LLM judge | 可 diff 可回归；judge 不判 recall | ADR-03/07 |
| LLM 网关与出域 | LiteLLM + DeepSeek V4.1 Flash（备选 qwen-plus）；Egress Builder 单收口 + 反向白名单 | 单供应商硬编码 / 应用内直调 / 黑名单删除 | 可替换可降级；唯一出口可证明 | ADR-05 |
| 可观测与部署 | OTel（trace 与 audit 分离）；单节点 Compose + WAL 归档 | 仅日志 / SaaS；托管 RDS / k8s | 调试可采样、审计不可丢；预算可控 | ADR-11/12 |

模型不是硬编码：LiteLLM 统一端点，默认 DeepSeek V4.1 Flash（境内；零留存、不训练以签约条款固化），备选百炼 qwen-plus；抽取用便宜模型、解释用强模型，超时先重试、再降级为仅规则结果并标注「AI 解释缺失」。成本上限为单次 ≤¥0.60、完整案件 ≤¥1.50、试点月 ≤¥300，实测由 Part III 核验。条款定位契约固定为 `clause_id / text / page / bbox / reading_order / engine / engine_version / ocr_conf`（表 CLAUSE-01，第 3 章）。

## 1.4 Agentic 设计

结论：agent 是**被 harness 包住的确定性流水线**——编排是代码、判定是规则、工具是白名单、预算与授权是独立守卫。

表 1-5 Agentic 九项关注点

| 关注点 | 本设计的答案 |
|---|---|
| Agent 角色 | 不做多智能体社会：四段各一个管线配置，共用一个 Orchestrator；法律顾问是人不是 agent；角色 = 模板 + 工具子集 + 输出契约 |
| 工具接口 | 8 个白名单工具的统一 Tool Port：name/version/schema/sideEffectClass/autonomyLevel/幂等键/超时/onFailure；模型不能直接访问库、文件系统或网络 |
| 记忆与状态 | 无跨案件长期记忆，MVP 不做向量检索；权威状态在 PostgreSQL 与对象存储，编排器只持引用与摘要 |
| 编排 | 自研确定性状态机 + Step/Tool Registry + Budget Guard + Autonomy Gate + Checkpoint Store；硬上限 8 步、60k token |
| 护栏 | 6 层 GuardrailChain（输入/授权/工具/预算/出域/输出），每层定义触发后的行为 |
| Planner / Executor 分离 | Planner 选模板与有限分支（低置信/缺字段/缺口）；Executor 调工具并校验结果，失败回传错误码 |
| 人在回路 | 四阈值命中即自动建单；可撤回；顾问 48 h 接单；意见由租客采纳；对外动作永远 A1 |
| 自主等级 | A0 仅建议 / A1 确认后执行 / A2 授权内自动 / A3 永久禁用且无 API、无 UI、无状态 |
| 可观测与可追溯 | TaskRun 与 ToolInvocation 是一等对象；六类事件写不可篡改审计；trace 与 audit 分离；输出可还原三版本 |

表 1-6 八工具接口契约（TOOL-01）

| 工具 | 输入 → 输出 | 副作用类 | 等级 | 失败与降级 |
|---|---|---|---|---|
| `ocr_extract` | 图像/PDF 页 → 文本 + 版式 + 逐页置信度 | READ（本地） | A2 | 重试 1 次 → 标「需人工确认」并保留原件 |
| `clause_extract` | 脱敏文本 → Clause[] + StructuredField[] + 置信度 | READ | A2 | 超时降级仅规则结果；缺字段标待核对 |
| `rule_match` | 条款/要素 + ruleVersionId → 命中列表 | READ | A2 | 版本异常回滚；未覆盖标人工 |
| `evidence_hash` | 媒体 → SHA-256 + 时间戳 + 清单项 | INTERNAL_WRITE | A2 | 哈希失败阻断；存储异常重试 |
| `deposit_calc` | 押金/可扣项/主张/证据 → 三列对照 + 区间 | READ（可重算） | A2（结果 A0） | 金额冲突并列；缺依据标「依据不足」 |
| `doc_generate` | 模板 + 事实/金额/证据 → 草稿（水印 + 免责声明） | INTERNAL_WRITE | A2（导出 A1） | 超时用通用模板；缺证据附缺口清单 |
| `notice_send` | 模板 + 渠道 + 收件人 → 送达状态 | EXTERNAL（已授权渠道） | A2（首次开启 A1） | 重试 3 次 → 回退站内信 |
| `human_handoff` | 触发原因 + 脱敏快照 → HandoverTask + 通知 | INTERNAL_WRITE | A2 | 队列不可用 → 给两个选项并保留请求 |

六层护栏（输入/授权/工具/预算/出域/输出）每层都有触发后行为；失败不静默，按「低置信页 → 仅规则结果 → 排队 → A2 交接」阶梯降级并明示原因。自主等级固定为 **A0 仅建议、A1 确认后执行、A2 授权内自动、A3 永久禁用**（A3 无 API、无 UI、无状态）；四类阈值任一命中即**自动创建**交接任务（**可撤回**，顾问 **48 h** 接单）：争议金额 >¥5,000、进入诉讼或仲裁、用户主动要求、低置信且命中高风险。

## 1.5 质量属性场景

质量属性写成可判断的场景（刺激 → 制品 → 响应 → 度量），并标明满足它的架构战术。

表 1-7 质量属性场景（QAS-01～10）

| ID | 属性 | 场景（刺激 → 响应） | 响应度量 | 架构战术 |
|---|---|---|---|---|
| QAS-01 | 性能 | 上传 20 页合同 → 分阶段进度后出清单 | P95 ≤180 s；首屏 ≤3 s | 异步分段管线、OCR 独立限流、SSE |
| QAS-02 | 准确率 | 发布规则/提示词 → 回归集门禁 | recall ≥95/90%、precision ≥85%、macro-F1 ≥0.85、字段 F1 ≥0.95、OCR ≥98% | 规则裁决 + LLM 仅抽取解释 + 门禁 |
| QAS-03 | 隐私 | 调 LLM → 原件与文本出域 | 原件出域 0、日志 PII 0 | 网关单收口、反向白名单、失败阻断、台账 |
| QAS-04 | 安全 | 注入指令 / 请求 A3 动作 | 注入 0 越权；A3 执行 0 次 | 输入守卫、工具白名单、A3 无路径 |
| QAS-05 | 可靠性 | OCR/LLM 超时、队列积压、节点故障 | 不静默失败；试点 RPO 1 h、RTO ≤4 h | 重试 + 降级阶梯 + 队列可见 + WAL |
| QAS-06 | 证据完整性 | 导出前存证项被篡改 | SHA-256 校验率 100%、失败 100% 阻断 | 哈希链 + governance 对象锁 + 导出校验 |
| QAS-07 | 人在回路 | 争议金额 >¥5,000 → 创建交接 | 自动创建率 100%、立即通知、48 h 接单 | 阈值评估 + A2 建单 + SLA 升级 |
| QAS-08 | 可维护性 | 改规则 → 门禁 → 灰度 → 回滚 | 回滚 ≤30 min；旧案件结果不变 | 规则即配置、semver、案件冻结、灰度 |
| QAS-09 | 成本 | 单次审查与月度累计 | 单次 ≤¥0.60；月 ≤¥300 | 模型路由、token 预算、指纹缓存、熔断 |
| QAS-10 | 可追溯 | 审计抽查任意风险卡 | 100% 还原三版本；审计 ≥1 年 | TaskRun/ToolInvocation 台账、版本水印 |

取舍顺序：**准确率与隐私优先**，成本与延迟用模型路由、缓存与降级去换，人在回路只兜边界；QAS-09 的降级不得改变 recall 与出域口径，只能降级「解释」并标注。

## 1.6 架构风险与出域边界

隐私不是承诺而是可检查的数据流，EGR-01 把「唯一收口 + 反向白名单 + 阻断路径」画成系统级图。

![图 EGR-01 出域数据流图（DFD）](models/png/arch/egr-01-egress-dfd.png)

图 EGR-01 回答「原件不出域如何被架构强制」：原件进入本地 OCR 后只在本机流转；代名化产出候选字段，反向字段白名单决定放行或阻断——白名单之外一律丢弃，不依赖「识别到才删」。放行支路只组装最小 payload，经唯一收口的出域网关到 LiteLLM 与境内供应商；阻断支路写审计并自动创建交接任务（A2），不是静默失败。供应商侧只收到占位符，回填与还原都在本地完成，因此映射表永不出域。出域台账只记录字段名与计数、不记录值，且租客可见（UC-14）。

表 1-8 架构风险与缓解（成对出现）

| # | 风险 → 缓解策略 |
|---|---|
| 1 | 单节点单点故障 → 显式降级 RPO 1 h + 备份演练 + 数据分层 + R1.0 迁移路径 |
| 2 | 模块化单体边界靠自律 → 模块间只经接口 + CI 依赖方向检查 |
| 3 | LLM 供应商不可用或涨价 → LiteLLM 能力表 + 路由 + 熔断 + 规则兜底 |
| 4 | 手机拍照件 OCR 质量不足 → 拍照引导 + 矫正 + 低置信转人工；首期只承诺扫描件 |
| 5 | 出域网关成为瓶颈 → 批处理 + 缓存 + 队列限流；无状态可多进程 |
| 6 | 规则覆盖不足致 recall 不达标 → 回归集驱动补规则 + 消融 + 范围冻结预案 |
| 7 | 证据不可变与删除权冲突 → 哈希留、原文删或墓碑化 + legal hold + 删除优先级 |
| 8 | 条款定位错误 → bbox 高亮 + engine_version 归因 + 人工修正回环 |
| 9 | 三版本治理复杂 → 报告绑定三版本 + 发布门禁 + 旧案件冻结版本 |
| 10 | 中文 PII 识别漏检 → 反向白名单兜底 + 双重扫描 + 失败阻断 + 实测召回 |

风险 7 由 ADR-13 分层解决：哈希与时间戳作为最小证明保留，原文按用户请求删除或墓碑化，审计去标识化保留 ≥1 年，争议期用 legal hold 记录例外。本阶段不决定的 8 项（拍照件 OCR、8 步/60k、P95 并发、成本、recall、PII 召回、TSA、checkpoint）全部绑定 Part III 验证（OI-01～05、13～15）。
