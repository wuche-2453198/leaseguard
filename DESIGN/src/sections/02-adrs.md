# 2 架构决策记录 Architecture Decision Records

本章 14 条 ADR 按编号顺序排列，全部 Accepted（D1–D4 于 2026-11-09 冻结）；每条含 Status/Context/Options/Decision/Consequences/Related。演进说明：ADR-05 早期默认为百炼 qwen-plus，D4 变更后默认改为 LiteLLM + DeepSeek V4.1 Flash，qwen-plus 降为备选与降级链一环，该演化保留、不新增编号。

表 2-1 ADR 索引（14 条）

| ADR | 决策 | Status |
|---|---|---|
| ADR-01 | 架构风格：模块化单体 + 六边形 + Web-Queue-Worker | Accepted |
| ADR-02 | Agent 编排：自研确定性状态机（LangGraph Plan B） | Accepted |
| ADR-03 | 决策分工：LLM 抽取 → 规则裁决 → LLM 解释 | Accepted |
| ADR-04 | 文档处理：PP-StructureV3 主 + Docling 备，统一条款契约 | Accepted |
| ADR-05 | 隐私出域与 LLM 网关：单收口 + 反向白名单 + LiteLLM | Accepted |
| ADR-06 | 证据链与时间戳：SHA-256 + 哈希链 + governance 对象锁 + TSA 接口 | Accepted |
| ADR-07 | 规则版本与评测门禁：案件冻结 + 灰度 + 条款级 eval | Accepted |
| ADR-08 | 权限：RBAC 四角色 + 案件级 ACL + 管理端 MFA | Accepted |
| ADR-09 | 人在回路：A2 自动建单 / A1 采纳 / 对外 A1 / A3 无路径 | Accepted |
| ADR-10 | 异步与幂等：分段队列 + 幂等键 + SSE 进度 | Accepted |
| ADR-11 | 部署与可靠性：单节点 Compose + 试点期显式降级 | Accepted |
| ADR-12 | 可观测：OTel 为唯一标准，trace 与 audit 分离 | Accepted |
| ADR-13 | 保留与删除：用户删除优先 + 分层 + 哈希留/原文删 | Accepted |
| ADR-14 | MVP 检索：不做向量检索 | Accepted |

## 2.1 ADR-01 架构风格：模块化单体 + 六边形 + Web-Queue-Worker

**Status**：Accepted（D2 已于 2026-11-09 确认）

**Context**：3 人 × 10 h/周、单节点约 30 名 beta 租客；四段共用同一 Case 聚合与审计链，证据链要求审计与业务同事务，隐私要求唯一出网边界。

**Options**：

- A) N-Tier 单体：最简，但业务与基础设施耦合、隐私边界难证明
- B) 模块化单体 + 六边形 + WQW：边界可证明、单节点可运维，代价是边界靠自律、无水平扩展
- C) 微服务 + k8s：可扩容，但 3 人运维不起、分布式一致性破坏同事务前提。

**Decision**：采用 B，重活经 Web-Queue-Worker 交给 Celery Worker，单节点 Docker Compose 部署。

**Consequences**：正面——隐私、证据、可测试三条边界各有结构载体；代价——需持续维护依赖方向检查；风险——边界腐化，用限界上下文与包结构对齐约束。

**Related**：图 C4-02/03、DEP-01；ADR-02/10/11；NFR-P-01、NFR-PR-01。

## 2.2 ADR-02 Agent 编排：自研确定性状态机

**Status**：Accepted（D2 已于 2026-11-09 确认）

**Context**：单任务硬上限 8 步 / 60k token，每步须能 pytest；流程含 48 h 人工等待与跨请求恢复；这不是开放对话。

**Options**：

- A) LangGraph：HITL 成熟，但约一周学习成本、单步隔离测试更难
- B) 自研确定性状态机：流程即代码、零锁定，代价是恢复与挂起需自研（约 2–3 人日）
- C) Temporal：Durable Execution 强，但对 48 h 等待属过度设计。

**Decision**：采用 B；LangGraph 为 Plan B，触发条件为「跨请求恢复 + 人工挂起」自研超过 3 人日。

**Consequences**：正面——控制力、可测试性、可审计、零锁定；代价——checkpoint 自研；风险——切换点收敛在 Orchestrator 内部，Step 不感知编排器。

**Related**：图 C4-03/04；ADR-10；FR-AG-01/06；NFR-A-12；OI-15。

## 2.3 ADR-03 决策分工：LLM 抽取 → 规则裁决 → LLM 解释

**Status**：Accepted（D2 已于 2026-11-09 确认）

**Context**：高风险 recall ≥95% 且要可归因；条号只能取自已核验规则库；precision 需可收紧；单次 ≤¥0.60。

**Options**：

- A) 全 LLM 判风险：开发快，但换模型即漂移、漏检难归因、条号会幻觉
- B) 全规则：确定可回归，但写法一变就漏、维护成本高
- C) 三段式混合：漏检等于规则缺失可补，条号只从规则库取并做存在性校验，代价是要养规则库。

**Decision**：采用 C：规则引擎负责「有无风险、依据哪条、给什么改法」，LLM 只负责结构化与自然语言化。

**Consequences**：正面——recall 可归因、条号 100% 可校验、成本可控；代价——规则库是长期资产；风险——首期覆盖不足，先做押金/违约金/维修/转租/返还时间五组规则。

**Related**：图 C4-03/04；ADR-07/14；NFR-A-01/A-11；UC-02/03/15。

## 2.4 ADR-04 文档处理：PP-StructureV3 主 + Docling 备 + 统一条款契约

**Status**：Accepted

**Context**：输入以中文扫描件与原生 PDF 为主，含印章与多栏；原件不得出域；条款要回链到页与 bbox；OCR 单页 P95 ≤3 s。

**Options**：

- A) 云 OCR：精度高，但违反本地 OCR 与原件不出域约束，直接排除
- B) PP-StructureV3 主 + Docling 备、统一契约：中文与印章强、可离线、换引擎不改业务，代价是占 CPU 需限流
- C) MinerU / unstructured：PDF 转 Markdown 友好，但条款级 bbox 定位弱。

**Decision**：采用 B，输出统一为 `clause_id / text / page / bbox / reading_order / engine / engine_version / ocr_conf`（表 CLAUSE-01，第 3 章）。

**Consequences**：正面——原件不出域、定位可归因；代价——OCR 独立进程并发限 1；风险——手机拍照件质量不足，用拍照引导 + 矫正 + 低置信转人工（OI-01）。

**Related**：图 C4-02；ADR-03；NFR-P-03、NFR-PR-01；表 CLAUSE-01。

## 2.5 ADR-05 隐私出域与 LLM 网关：单收口 + 反向白名单 + LiteLLM

**Status**：Accepted

**Context**：原件与证件出域为 0、日志 PII 为 0；供应商须零留存、不训练、境内；模型可替换；脱敏失败不得放行。默认已由 qwen-plus 改为 DeepSeek V4.1 Flash。

**Options**：

- A) 应用内直调 + 黑名单删除：实现快，但出网口分散无法证明、漏检即出域
- B) Egress Builder 单收口 + 反向字段白名单 + 代名化 + LiteLLM：唯一出口可被网络策略与抓包证明、白名单不依赖识别，代价是多一个组件
- C) 纯本地小模型：零出域，但中文质量与 P95、成本均不达标。

**Decision**：采用 B；默认 LiteLLM + DeepSeek V4.1 Flash（境内，零留存/不训练以签约条款固化），备选 qwen-plus，脱敏失败即阻断并自动创建交接任务（A2）。

**Consequences**：正面——隐私成为可验证边界、供应商可替换；代价——字段白名单需维护；风险——中文 PII 漏检，用双扫描 + 白名单兜底（OI-13）。

**Related**：图 EGR-01/C4-02；ADR-09/12；NFR-PR-01/02；UC-14；CHG-05。

## 2.6 ADR-06 证据链与时间戳

**Status**：Accepted

**Context**：存证项 100% 校验 SHA-256，失败阻断导出；六类审计不可篡改、≥1 年；同时存在删除 ≤15 个工作日与保留 3 年的义务。

**Options**：

- A) 普通表 + 应用层权限：最简，但管理员可改可删、无法自证未被篡改
- B) 哈希链 + governance 对象锁 + TSA 接口：篡改可发现、删除可执行，代价是要维护导出校验工具
- C) compliance 对象锁：连 root 都不能删，但会让删除义务无法执行。

**Decision**：采用 B；SHA-256 对原始上传字节计算；时间戳走 `TimestampProvider`，MVP 为本地哈希 + 模拟时间戳，正式版接 RFC 3161。

**Consequences**：正面——不可篡改与可删除同时成立；代价——导出前校验增加延迟；风险——模拟时间戳被误读为法律效力，文书与 UI 不得宣称。

**Related**：图 C4-02；ADR-13；NFR-R-03、NFR-S-04；CHG-07。

## 2.7 ADR-07 规则版本与评测门禁

**Status**：Accepted

**Context**：规则库 YAML + Git + semver；发布前跑标注回归集；回滚 ≤30 min；旧案件保留生成时版本；LLM-as-judge 不确定，不能判 recall/precision。

**Options**：

- A) 热加载最新规则：改完即生效，但历史结论漂移、无法复现
- B) 案件冻结快照 + 灰度 + 条款级 eval + 门禁：历史可复现、回滚可演练，代价是多版本治理复杂
- C) 纯 LLM judge 评所有指标：省人工，但判定口径不可复现。

**Decision**：采用 B；L1–L4（单测、条款级回归、端到端、安全注入）阻断发布，L5 解释质量与 L6 元指标只告警，报告绑定代码/规则/数据集三版本。

**Consequences**：正面——recall 门禁可复现、旧案件不漂移；代价——每次发布跑完整回归；风险——回归集太简单，用注入检出率做元指标。

**Related**：图 C4-02；ADR-03；NFR-M-01～03；UC-15；CHG-09。

## 2.8 ADR-08 权限模型：RBAC 四角色 + 案件级 ACL

**Status**：Accepted

**Context**：四角色 + 案件级 ACL + 管理端 MFA；顾问只能看被指派案件；越权 100% 拒绝并审计；部署是单节点单体。

**Options**：

- A) 仅 RBAC：最简，但无法表达「顾问只看被指派案件」
- B) RBAC + 案件级 ACL、执行点在应用服务层：满足可见域与审计，代价是每次访问多一次授权查询
- C) 纯 ABAC 或网关单点：表达强，但策略复杂、网关拿不到案件上下文。

**Decision**：采用 B，授权统一走应用服务层单一入口，网关只做认证与粗筛。

**Consequences**：正面——顾问可见域明确、越权可审计；代价——热点路径需缓存；风险——新接口漏挂授权，用统一装饰器 + 越权矩阵测试。

**Related**：NFR-S-03；UC-16；图 C4-02。

## 2.9 ADR-09 人在回路：A2 自动建单 / A1 采纳 / 对外 A1 / A3 无路径

**Status**：Accepted

**Context**：四阈值（>¥5,000、诉讼或仲裁、用户主动、低置信且高风险）任一命中即需人工；顾问 48 h 接单、可撤回；对外动作必须由租客确认；A3 永久禁用。

**Options**：

- A) 用户先确认再建单（A1）：掌控感强，但漏接单窗口、延误 48 h，与 canon 口径冲突
- B) 系统自动建单（A2）+ 顾问处理 A1 + 租客采纳 A1 + 对外 A1：阈值兜底不依赖用户操作、可撤回可审计，代价是通知与撤回的状态机更复杂
- C) 全人工触发：成本低，但违背阈值兜底目标。

**Decision**：采用 B；阈值判定是确定性代码，模型选择不影响该决策（默认 DeepSeek V4.1 Flash、备选 qwen-plus，统一经 LiteLLM）。

**Consequences**：正面——自动建单率 100%、对外零代发；代价——UX 与状态机更复杂；风险——误触发推高顾问成本，用阈值配置化 + 去重 + 撤回缓解。

**Related**：图 C4-01/04；ADR-05；NFR-A-09/A-10；UC-11/16；CHG-08。

## 2.10 ADR-10 异步与幂等：分段队列 + 幂等键 + SSE 进度

**Status**：Accepted（D2 已于 2026-11-09 确认）

**Context**：20 页合同端到端 P95 ≤180 s，OCR 是主导耗时；重复提交、断网、队列积压都要有语义；单机 OCR 满载会拖垮 P95。

**Options**：

- A) 同步请求完成全流程：最简，但长请求超时、无分阶段进度
- B) 分段队列 + 幂等键 + SSE：分段可重试、排队可见、重复提交不重复计费，代价是多一层任务状态
- C) Temporal / outbox：工作流能力强，但学习运维成本高、单体单库收益有限。

**Decision**：采用 B；幂等键 = `userId + fileSha256 + ruleVersion + 段类型`；OCR 独立队列、并发限 1。

**Consequences**：正面——长任务可恢复、进度可观察；代价——需维护任务状态与补偿；风险——积压伤体验，用排队位置与降级提示缓解。

**Related**：图 C4-02/04；ADR-02；NFR-P-01/P-04；CHG-01/02。

## 2.11 ADR-11 部署与可靠性：单节点 Compose + 试点期显式降级

**Status**：Accepted（D1 已于 2026-11-09 确认）

**Context**：SRS 承诺可用性 ≥99.5%、RPO ≤15 min、RTO ≤4 h；预算为单节点 Compose + 试点月 ≤¥300；单机加每日快照的真实 RPO 约 24 h，两个承诺不可兼得。

**Options**：

- A) 加钱买托管数据库：RPO 可到分钟级，但每月增量突破 ¥300
- B) 业务库可重建、把 RPO 收窄到证据与审计：不解决业务库恢复时间
- C) 显式降级：试点期 RPO 1 h（15 min WAL 归档 + 每小时对象增量）、可用性尽力而为、RTO ≤4 h，R1.0 按预算恢复 99.5% / 15 min
- D) 维持承诺：口径好看但与单机事实不符。

**Decision**：采用 C，以 B 为配套（证据与审计多副本），A 作为 R1.0 预算恢复路径。

**Consequences**：正面——预算内可行、承诺与能力一致、主动暴露冲突；代价——最多 1 h 数据损失；风险——评审认为退步，用 CHG-13/OI-11 说明这是有意取舍。

**Related**：图 DEP-01；ADR-01/06/13；NFR-R-01/02；CHG-13；OI-11。

## 2.12 ADR-12 可观测性：OTel 为唯一标准，trace 与 audit 分离

**Status**：Accepted

**Context**：输出要可还原规则/模型/提示词三版本；六类审计 ≥1 年不可篡改；调试需要 trace；日志与 trace 的 PII 必须为 0。

**Options**：

- A) 仅日志：零成本，但多步运行无法串联
- B) OTel + 可选自托管 Langfuse，trace 与 audit 分离：trace 可采样可丢、audit 追加写不可丢，代价是两套链路要维护
- C) SaaS 观测平台：开箱即用，但有出域风险。

**Decision**：采用 B；trace 只记 token、耗时、工具名、状态码，audit 记「谁在何时对哪个案件做了什么」。

**Consequences**：正面——调试与合规解耦；代价——需要埋点规范；风险——trace 误承载 PII，用 CI PII 扫描兜底。

**Related**：NFR-S-04；ADR-06；图 C4-03。

## 2.13 ADR-13 保留与删除：用户删除优先 + 分层保留

**Status**：Accepted

**Context**：删除 ≤15 个工作日、审计去标识化 ≥1 年、案件保留至关闭后 3 年三种时限并存，且证据要求不可篡改。

**Options**：

- A) 删除优先：合规最稳，但销毁证据、争议时不可举证
- B) 保留优先（含 compliance 锁）：证据最稳，但违反删除义务
- C) 分层：用户删除优先于 3 年保留、审计去标识化 ≥1 年、存证哈希留而原文删或墓碑化、争议保留须确认并记 legal hold。

**Decision**：采用 C；删除传播覆盖主库、对象存储、缓存与索引，完成时限 ≤15 个工作日。

**Consequences**：正面——三种时限各得其所；代价——删除编排覆盖四类存储；风险——用户不理解「哈希留存」，用 UX 明示与原型验证（OI-12）。

**Related**：ADR-06；NFR-PR-03；UC-13；CHG-04；OI-12。

## 2.14 ADR-14 MVP 检索：不做向量检索

**Status**：Accepted（D2 已于 2026-11-09 确认）

**Context**：规则库已结构化、可穷举且带版本与条号；单次成本 ≤¥0.60；需求中没有自然语言问法条的场景。

**Options**：

- A) RAG 法条库：能覆盖未结构化法规，但引入不可控召回与成本、条号仍要校验
- B) 不做向量检索：确定、便宜、可回归，代价是覆盖依赖规则库
- C) 纯关键词检索：轻量，但对规则命中无帮助。

**Decision**：采用 B；检索需求由规则库与条款定位契约承担，Part III 复核是否出现必须检索的场景。

**Consequences**：正面——成本与可控性最好；代价——覆盖依赖规则库质量；风险——被质疑技术不足，用 recall 可归因与成本可验证回答。

**Related**：ADR-03/07；NFR-A-07；UC-15；OI-05。
