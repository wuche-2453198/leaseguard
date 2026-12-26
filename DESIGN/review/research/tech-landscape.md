# Agent 应用技术架构：备选方案调研与推荐

> 队友：tech-landscape ｜ 任务：`task-4` ｜ 日期：2026-11-09
> 项目：租安 LeaseGuard（租房合同风险审查与押金维权 agent）｜ Part II: Design
> 唯一事实底座：`SRS/_shared/v2-canon.md`（§4.6/§4.7/§4.9）、`SRS/src/sections/07-supplementary-spec.md`
> 本文只服务 Lead 做架构决策与排期，不复述 SRS 全文。

---

## 0. 结论先行（Lead 可直接摘用）

| # | 决策点 | 推荐 | 置信度 | 是否 ADR |
|---|---|---|---|---|
| D1 | Agent 编排 | **自研「确定性状态机 + 工具注册表 + 预算守卫」**；LangGraph 为 Plan B，Temporal/Dify 不采用 | 高 | ✅ ADR-01 |
| D2 | 规则 vs LLM | **三段式：LLM 只抽取与解释，规则引擎做风险裁决**；条号只允许取自已版本化规则库 | 高 | ✅ ADR-02 |
| D3 | 文档处理 | **PaddleOCR PP-StructureV3 为主路径**，Docling 为 PDF 快路径/降级备选；输出 `clause_id ↔ page ↔ bbox` 契约 | 中高 | ✅ ADR-03 |
| D4 | 证据链与审计 | SHA-256（对原始字节）+ 哈希链审计日志 + WORM（**governance 域，不用 compliance**）；时间戳走 `TimestampProvider` 接口（MVP 本地 mock → 生产 RFC 3161） | 中高 | ✅ ADR-04/05 |
| D5 | 隐私与出域 | **单一出域收口网关**（脱敏 → 白名单 → LiteLLM）+ Presidio 中文自定义 recognizer + 代名化映射表本地加密 | 高 | ✅ ADR-06 |
| D6 | 评测与门禁 | pytest + 自研条款级 eval runner 为主；LLM-as-judge **只判解释质量，不判 recall/precision** | 高 | ✅ ADR-07 |
| D7 | 部署与成本 | 单机 Docker Compose + 云对象存储 + 每日快照。**¥300/月「可行但无余量」**，且与 SRS 的 RPO≤15min / 99.5% 有显性冲突，必须在 ADR 里写降级 | 中 | ✅ ADR-08 |
| D8 | 可观测性 | **OTel 为唯一标准**；Langfuse 自托管为可选增强；Trace 与审计日志**两条独立链路**，审计不可依赖 trace | 高 | ADR-09（可合并） |

**三条最需要在答辩里讲清的 trade-off**（评审最可能追问）：
1. **为什么不用现成 agent 框架** → 因为本项目是 workflow 而非 agent（Anthropic 的定义），8 步/白名单/预算三个约束本身就把「动态规划」的价值抹掉了，而框架的抽象层会让 pytest 无法直接单测每一步。
2. **recall≥95% 凭什么可达** → 只能靠「可穷举的规则 checklist + 条款级回归集」，而不是靠换更强的模型；LLM 只负责把合同变成结构，不负责判定「有没有风险」。
3. **¥300/月 够不够** → LLM 成本不是瓶颈（单次约 ¥0.07–0.15，余量 4–8 倍），**基础设施才是**；单机方案在可靠性指标上必须显式降级。

---

## 1. 方法与证据等级

### 1.1 调研方式
- 外部：`web_search` 定位 → `web_fetch` 直取**一手文档**（厂商官方文档 / RFC / 云厂商定价页 / 论文页）。搜索引擎返回的聚合站（respan、panoply、securecodinghub 等）**只作线索，不作引用**。
- 本地：`SRS/_shared/v2-canon.md` §4.6/§4.7/§4.9、`SRS/src/sections/07-supplementary-spec.md`（全文 157 行，已逐条核对指标口径）。
- 讲义必读两篇：`arxiv 2601.01743`（合成综述）与 Fowler《Harness engineering》(2026-04-02)，提炼见 §3。

### 1.2 标注约定（全文一致，答辩时可直接念）

| 标记 | 含义 |
|---|---|
| 🅐 | **稳定通用模式**（1 年以上、跨厂商成立，如「workflow 优先于 agent」） |
| 🅑 | **2026 年当前状态**（版本/价格/功能处于变动期，引用时须写日期） |
| ❓ | **需核实**（未拿到一手页面 / 价格随活动浮动 / 条号只来自检索摘要），一律进 §13 清单 |

### 1.3 本项目硬约束 → 技术含义（把 SRS 指标翻译成设计约束）

| 约束（来源） | 数值 | 对架构的硬性含义 |
|---|---|---|
| 工具白名单（§4.6） | 8 个 | 工具注册表必须**封闭枚举**；运行时校验「不在表内的调用即失败」，而不是靠提示词约束 |
| 单任务步数（§4.6） | ≤8 步 | 流程必须是**有向、可枚举**的；否则 8 步无法保证覆盖四段 MVP |
| token 预算（§4.7） | ≤60k / 任务 | 必须在编排层硬拦截；超限降级为「仅规则结果」而非静默截断 |
| 高风险 recall（§4.7） | ≥95% | 判定逻辑必须**可复现、可 diff**，否则回归集只能证明「这次运气好」 |
| precision（§4.7） | ≥85% | 需要**可收紧的阈值**，规则可调；LLM 温度不可控 |
| 单次 LLM 成本（§4.7） | ≤¥0.60 | 允许 4–8 倍重试/校验余量（算式见 §8.2） |
| P95 端到端（§4.7） | ≤180 s | OCR 是主导项；CPU 推理需实测（§5.4） |
| 本地 OCR 后脱敏才出域（07 章 NFR-PR-01） | 硬门禁 | 出域必须是**唯一收口**，不能散落在业务代码里 |
| 审计日志（NFR-S-04） | ≥1 年、不可篡改 | 追加写 + 哈希链 + WORM；**不能**用 trace 系统充当审计 |
| 案件级 ACL（NFR-S-03） | 100% 拒绝越权 | 授权检查必须在**数据访问层**，不能靠 API 层 if |
| 人在回路 A0–A3（§7） | A3 永久禁用 | 需要一个**动作等级注册表**，与工具注册表一一映射 |
| 团队产能（§4.8） | 3 人 × 10h = 30h/周 | 任何引入「新基础设施」的方案都要按「周」计价学习成本 |

> **一句话**：本项目是一个**有 8 个固定步骤的确定性流水线**，LLM 在其中承担「非结构化→结构化」和「结构化→自然语言」两次翻译，不承担流程控制。

---

## 2. 两篇必读阅读的提炼（可直接进 Part II 的 agentic 专章）

### 2.1 `arxiv 2601.01743` — AI Agent Systems: Architectures, Applications, and Evaluation（2026-01-05，cs.AI，Bin Xu）

来源：[arxiv.org/abs/2601.01743](https://arxiv.org/abs/2601.01743)（🅑 综述，47 MB v1）

**它给了什么**：一个统一的 agent 分类学——组件层（policy/LLM core、memory、world models、planner、tool router、critic）、编排层（单/多 agent、集中/去中心）、部署层（离线分析 vs 在线交互；安全关键 vs 开放任务）。

**可复用到本项目的 7 条原则：**

| # | 综述中的判断 | 本项目的落地做法 |
|---|---|---|
| 1 | 核心 trade-off 是 **autonomy vs controllability** | 我们主动选 controllability：A3 永久禁用不是「保守」，是有意的架构选择 |
| 2 | 另一 trade-off 是 **capability vs reliability** | capability 交给模型升级（供应商可替换），reliability 交给规则与门禁；两者解耦 |
| 3 | 隐藏成本来自 **retries 与 context growth** | 60k token 预算必须含重试；编排层对「同一工具重复调用」计数，≥2 次即降级 |
| 4 | 评测被 **non-determinism** 与 **long-horizon credit assignment** 复杂化 | 所以评测单位是「**条款级**」而非「整篇回答」；每一步单独断言，失败可定位到 step |
| 5 | 工具与环境变异性是评测难点 | 8 个工具全部本地可控；OCR 版本、规则版本、提示词版本三者写入评测报告头 |
| 6 | planner 的价值在「步数不可预知」时 | 本任务步数已知（≤8）→ **不需要 planner**，这是 D1 推荐的理论依据 |
| 7 | 安全关键任务需要 **verification & guardrails for tool actions** | 每个工具「写操作」前做 schema 校验与授权检查；工具调用审计是质量指标 |

**对答辩的用法**：这张表就是 SRS 第 7 章「AI 与 Agent 专项」从「抄指标」升级为「有理论依据」的抓手。

### 2.2 Fowler / Birgitta Böckeler — *Harness engineering for coding agent users*（2026-04-02）

来源：[martinfowler.com/articles/harness-engineering.html](https://martinfowler.com/articles/harness-engineering.html)（🅑 2026 年新提法，但底层是控制论 🅐）

**核心模型**：`Agent = Model + Harness`。Harness = **Guides（前馈，事前引导）** + **Sensors（反馈，事后自纠）**，各自又分 **computational（确定性、快、便宜）** 与 **inferential（语义判断、慢、贵、非确定）**。人的工作从「审查输出」转为「**steering the harness**」——同一问题出现两次，就该改 harness 而不是改结果。

**直接映射到本项目（这是本文最有价值的一段，建议 Lead 做成一张图）：**

| Harness 构件 | 本项目中的具体载体 |
|---|---|
| Guide · computational | 8 工具 JSON Schema、步数/token 守卫、出域字段白名单、置信度阈值 |
| Guide · inferential | 系统提示词、规则库 YAML 的「法条依据 + 改法模板」、工具描述 |
| Sensor · computational | pytest 单测、条款级回归集、条号存在性校验、注入用例、出域 PII 扫描、哈希校验脚本 |
| Sensor · inferential | 解释质量的 LLM-as-judge（**仅此一项**）、风险卡可读性抽查 |
| Regulation 维度 | 维护性（规则/提示词版本台账）、架构适应度（P95、成本、越权率）、**行为**（recall/precision/κ） |
| Steering loop | 每次漏检 → 新增 1 条规则 + 1 条回归用例 + 1 条失败案例归档（SRS 7.3.1 已写「修复后转为回归用例」，此处给它命名） |
| Harnessability / 环境可供性 | 强类型（TS + Python type hints）、规则库=数据不是代码、工具边界清晰 → 都是「agent 可治理性」的设计选择 |
| Ashby 定律（调节器多样性 ≥ 被调节系统多样性） | **8 个白名单工具就是一次 variety reduction**：把「无限可能的 LLM 行为」压到一个可穷举的空间，harness 才可能覆盖 |

**Fowler 的两条警告，正好是我们的风险**：
1. 「**Behaviour harness 仍是未解的那只大象**」——他明确说「把信心寄托在 AI 生成的测试上还不够」。→ 我们的回归集必须**人工标注**（正是 SRS 的 3 人交叉标注 + κ≥0.75），不能用 LLM 造测试来证明自己。
2. 「**传感器不响，是质量高还是探测不到？**」→ 我们需要一条元指标：**注入用例的检出率**（故意塞入违规条款，看规则是否命中），否则 recall=100% 可能只是回归集太简单。

### 2.3 两篇合起来给 Part II 的一句话论点

> 我们把 agent 当作**被 harness 包住的确定性流水线**来设计：LLM 的能力放在两头（读、写），判定与流程放在中间（规则、状态机），并用 computational sensors 承担几乎所有门禁，只把 inferential sensor 留给「解释好不好读」这一件它真正擅长的事。

---

## 3. D1 — Agent 编排方案

### 3.1 候选对比

| 方案 | 控制力（能否保证 8 步/白名单） | 可测试性（pytest 单测单步） | 可观测 / 可审计 | 学习成本（3 人团队） | 锁定风险 | 适合本项目？ |
|---|---|---|---|---|---|---|
| **A. 自研状态机**（Python FSM/DAG + 工具注册表 + Postgres checkpoint + Celery） | **最强**：步数、顺序、工具白名单在代码里是 if/for，不是提示词 | **最强**：每步是纯函数/任务，mock LLM 即可跑 | 高：每步起止、token、规则版本由自己落库 | 低（~2–3 天） | **零** | ✅ **推荐** |
| B. LangGraph | 强：图是显式定义的，支持 interrupts | 中：需理解 graph/thread/checkpointer 概念才能隔离测试 | 中高（依赖框架 tracing） | 中（~1 周） | 中（LangChain 生态节奏快 🅑） | 备选（Plan B） |
| C. OpenAI Agents SDK | 中：`Runner` 是**模型驱动的循环**，「跑几轮」由模型决定 | 中：有 `Testing` 模块与 trace，但循环边界在框架内 | 高（内建 tracing，含 HITL） | 中低（API 简洁，官方文档质量高） | 中高：OpenAI 语义为主（可用 LiteLLM/any-llm 适配层解耦） | ❌ 与「步数硬上限」冲突 |
| D. Temporal | 强（Durable Execution，Approval 模式原生） | 中：Workflow 需按确定性约束写，有测试框架但概念重 | 高（Event History 天然可审计） | **高**（~2–3 周：Server + Worker + 确定性约束） | 中（自托管可解） | ❌ 过度设计 |
| E. Dify（自托管） | 中：可视化 workflow，但逻辑跑到平台里，代码层难断言 | **低**：无法用 pytest 覆盖画布 | 中（平台日志） | 低（~2 天能出 demo） | 中高：数据与逻辑进平台库，案件级 ACL/审计要二次开发 | ❌ 演示快、合规难 |
| F. AutoGen / CrewAI 等多 agent 对话框架 | **弱**：本质是自由对话，与 §4.6 直接冲突 | 低 | 低 | 中 | 中 | ❌ 范式不匹配 |

**事实依据（均为官方一手页）**
- Temporal 官方把 Durable Execution 定位为「crash/超时/多日等待人工审批后自动恢复」，并明确列出 Approval、Entity Workflow、Long-Running Activity 等模式，且同时提供 LangGraph / OpenAI Agents SDK 集成与 **"Migrate from Celery"** 指南：[docs.temporal.io/ai](https://docs.temporal.io/ai)。→ 说明「Temporal 是 Celery 的上位替代」，也正因如此**已有 Celery 的项目迁移它是一次架构级投入**。
- OpenAI Agents SDK 的原语是 Agents / Handoffs / Guardrails / Sessions / Tracing，官方定位为「Swarm 的生产级升级」，并强调 "built-in loop that continues until the task is complete"：[openai.github.io/openai-agents-python](https://openai.github.io/openai-agents-python/)。→ **这个 loop 正是我们要禁止的东西**（它意味着步数由模型决定）。
- LangGraph 的 HITL 靠 `interrupt` + 持久化状态恢复：[docs.langchain.com/oss/python/langgraph/interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)、[overview](https://docs.langchain.com/oss/python/langgraph/overview)（🅑 URL 与 API 处于快速变动期，❓引用前复核）。
- Dify 自托管走 Docker Compose，workflow & chatflow 可视化编排并发布为 API/MCP：[docs.dify.ai](https://docs.dify.ai/)。

### 3.2 推荐方案：分层「薄编排器 + 硬契约」

```
 FastAPI (API 层)
   └─ Case Orchestrator  ← 自研状态机（唯一决策者，代码即流程）
        ├─ Step Registry（8 步，顺序+DAG 混合）
        ├─ Tool Registry（8 个白名单工具，JSON Schema + 动作等级 A0–A3）
        ├─ Budget Guard（步数 ≤8、token ≤60k、单工具重复 ≤2、月预算）
        ├─ Autonomy Gate（A3 动作在注册表层面不存在；A2 直接执行；A1 挂起等确认）
        └─ Checkpoint Store（Postgres：每步输入指纹/输出/token/规则版本）
 Celery Worker → 执行重任务（OCR、抽取、生成）
 LLM Gateway（LiteLLM）→ 供应商可替换 + token 计费日志 + 出域唯一出口
```

**为什么是这个**（每条对应一个课程评分点）：
1. **确定性**：流程是代码不是提示词。审查员问「怎么保证不会多跑一步」→ 指着 `for step in STEPS[:8]` 回答。
2. **可测试性**：8 步 = 8 个可单测单元；`rule_match` 是纯函数，可以给 1000 条用例跑 0 成本回归。这是 recall≥95% 能被「证明」的前提。
3. **可审计**：NFR-A-11 要求「风险卡 100% 含规则版本/条号/置信度」，自研 checkpoint 表天然是这份台账；框架的 trace 是给开发者看的，不能当合规证据（见 D8）。
4. **成本可控**：预算守卫在 state machine 层写 20 行，比在框架里 hook 更直观。
5. **团队产能**：30h/周下，把时间花在**规则库与回归集**（真正的风险）而不是框架 API 上。
6. **锁定风险**：零框架锁定；LLM 通过 LiteLLM 统一（[docs.litellm.ai](https://docs.litellm.ai/)），换供应商只改配置。

### 3.3 备选与切换条件（必须写进 ADR，评审很看重这个）
- **Plan B = LangGraph**：触发条件 = 若 Part III 第 1 周发现「跨请求恢复 + 人工挂起」自研超 **3 人日**，则切 LangGraph（它的 `interrupt` + checkpointer 正好是这块）。切换点必须**收敛在 Orchestrator 内部**，即 Step 实现不感知编排器 → 这是唯一的架构约束。
- **不选 Temporal 的理由要写清**：不是它不好，而是本项目**最长等待是「顾问 48h 接单」**，这可以退化为「任务表 + 定时扫描」；为这点需求引入一套 Durable Execution 平台不划算（Ashby / just-enough architecture 的论点）。**若 Part III 之后要做多租户、跨天对账、多步补偿事务，再评估。**
- **不选 Dify 的理由**：可视化编排对「8 步白名单 + 案件级 ACL + 审计」是负资产（逻辑离开 Git，代码评审与 pytest 失效）。

---

## 4. D2 — 规则 vs LLM：检索与裁决

### 4.1 候选对比

| 方案 | recall≥95% 可达性 | precision≥85% 可达性 | 可解释/可追溯 | 回归可复现 | 维护成本 | 判断 |
|---|---|---|---|---|---|---|
| 纯 LLM 判断（"看这份合同有没有风险"） | 低：模型换版本就漂移，漏检无法归因 | 中 | 低：理由可能幻觉 | ❌ 同输入不同输出 | 低（初期） | ❌ |
| 纯规则（关键词/正则） | 中：写法一变就漏 | 高 | **高** | ✅ | 高（写法爆炸） | ❌ 单独用不可行 |
| **混合：LLM 抽取 + 规则裁决 + LLM 解释** | **高**：漏检 = 规则缺失（可补），不是随机 | **高**：阈值可调 | **高**：条号来自版本化库 | ✅ 裁决层纯函数 | 中（规则库要养） | ✅ **推荐** |

### 4.2 推荐：三段式流水线

```
合同文本(+bbox)
  → [1] 抽取层（LLM + PP-Structure KIE）→ 结构化要素 {押金, 租期, 违约金, 维修, 转租, 返还时间…}
        每个字段带：值 / 原文 span / page / bbox / 置信度
  → [2] 裁决层（规则引擎，确定性）→ 命中规则的 {rule_id, 风险等级, 法条依据, 缺失条款, 改法模板}
        规则 = YAML：when(条件表达式) → then(风险等级 + 依据 + 改法 + 应留证据)
  → [3] 解释层（LLM）→ 自然语言化「为什么 / 怎么改」
        约束：条号只能从 [2] 的输出里挑，生成后做存在性校验，失败降级人工
```

**为什么混合是唯一能过门禁的形态：**
- **recall 只能在裁决层保证**。SRS 7.3.1 写「漏检/误报/依据错误/幻觉/定位错误 五类错误，每类保留失败案例」——只有裁决层是确定性的，失败才能被**分类归因**到「第 3 条规则条件写窄了」。
- **precision 靠规则收紧，不靠模型变聪明**。误报的修复动作是「给规则加排除条件 + 加回归用例」，这是 30h/周能承受的迭代；调提示词不是。
- **可解释性即合规**。NFR-A-11 要求条号只允许取自已核验规则库；把「生成条号」这个动作从 LLM 彻底移除，是唯一 100% 的解法（07 章原文：「不允许模型自由生成条号」）。
- **成本**：抽取用便宜模型、解释用较强模型，天然支持 §7.3.2 的模型路由与结果缓存（同规则版本 + 同条款指纹复用解释）。

**风险与缓解**
| 风险 | 缓解 |
|---|---|
| 规则库冷启动（首期只覆盖上海） | 12 访谈 + 10 份脱敏纠纷复盘**先于**规则编写；先做「押金/违约金/维修/转租/返还时间」5 组高价值规则，用 R0.1 验证 |
| 规则 YAML 变成第二套代码（难维护） | 强制三段式结构 `when/then/because`，`because` 必须填法条条号；禁止在规则里写任意代码（表达式语言白名单） |
| 法条更新（《住房租赁条例》刚施行） | 规则带 `law_ref` + `effective_from`；规则库 Git tag 与案件绑定（NFR-M-03 旧案件保留生成时版本） |
| 抽取字段 F1 拖垮 recall（字段没抽到 → 规则不命中） | 抽取层置信度低 → 直接进 Handoff 候选（NFR-A-05 已规定），不硬判 |

**ADR 待决细节**：规则 DSL 的具体形状（建议 `when` 用受限表达式而非 Python eval，避免注入与不可控）；裁决与抽取的字段命名空间统一（否则规则写不动）。

---

## 5. D3 — 文档处理与条款定位

### 5.1 候选对比

| 方案 | 中文印刷体 | 版面/表格 | **条款定位（bbox）** | 印章/签名 | 部署成本 | 许可证 | 判断 |
|---|---|---|---|---|---|---|---|
| **PaddleOCR PP-StructureV3** | 强（国产主力） | 强：版面 20 类 + 表格 + 公式 + 图表 + 多栏阅读顺序 + Markdown 输出 | **强**：layout 区域 + 文本行 bbox | **有印章文本识别子产线** | 中（CPU 可跑，见 5.3） | Apache-2.0 | ✅ **主路径** |
| MinerU（opendatalab） | 强 | 强：PDF/Office → LLM-ready Markdown/JSON | 中 | 弱 | 中 | 开源（❓许可证需核实） | 备选 |
| Docling（IBM 开源，LF AI & Data） | 中（以产物结构为主，中文 OCR 非主战场） | **强**：阅读顺序 / 表格 / 公式 / **provenance（可回溯页面区域）** | 强（provenance） | 弱 | 低（`pip install`，离线，MIT） | **MIT** | ✅ **PDF 快路径 / 降级备选** |
| unstructured | 中 | 中 | 弱 | 弱 | 低 | Apache-2.0（OSS 部分） | ❌ 不适合精确条款定位 |
| 云 OCR（阿里/腾讯） | 强 | 强 | 强 | 强 | **违反本地 OCR 约束** | 商业 | ❌ 与 NFR-PR-01 冲突，直接排除 |

**事实依据**
- PP-StructureV3 产线含 7 个模块（版面区域检测 / 通用 OCR / 预处理 / 表格 / 印章文本 / 公式 / 图表），输出支持 **Markdown 转换**与**多栏阅读顺序恢复**；版面检测模型 `PP-DocLayout_plus-L` mAP 83.2，且其训练/评估数据**明确包含「合同」场景**：[paddleocr.ai PP-StructureV3](https://www.paddleocr.ai/latest/version3.x/pipeline_usage/PP-StructureV3.html)（🅑 具体模型版本随 3.x 迭代）。
- v2 版 PP-Structure 文档给出能力清单（版面分析、版面复原到 word/pdf、KIE 的 SER+RE）：[PP-Structure overview](https://www.paddleocr.ai/latest/version2.x/ppstructure/overview.html)（🅐 能力描述稳定；注意 **SRS 里写的 "PP-Structure" 实际应指向 PP-StructureV3**，这是个需要更正的措辞）。
- Docling：MIT、`pip install docling`、默认全离线、输出 DoclingDocument（可导 Markdown/JSON/HTML），强调 reading order / tables / **provenance**：[docling.ai](https://docling.ai/)（🅑 站点与 DocLang 为新形态）。
- MinerU 自述「PDFs and Office docs → LLM-ready markdown/JSON for agentic workflows」：[github.com/opendatalab/MinerU](https://github.com/opendatalab/MinerU)。

### 5.2 推荐 + 条款定位契约（这是 ADR 的核心，不是选个库就完）

**推荐：双引擎，一条契约。**
- 主路径：PP-StructureV3（中文扫描件/手机拍照件、需要印章检测）
- 快路径/降级：Docling（原生 PDF、无扫描、需要 provenance 时；也是 PP 崩掉时的 fallback，符合 NFR-R-04「失败不静默」）
- **统一输出契约**（上层 8 步只认这个，换引擎不改业务）：

| 字段 | 说明 | 为什么必须有 |
|---|---|---|
| `clause_id` | 条款唯一 ID（文档内稳定） | 风险卡要"定位到条款"，这是主键 |
| `text` | 该条款规范化文本 | 抽取与指纹（缓存复用）的输入 |
| `page` | 页码（1-based） | 「跳到第 3 页第 2 条」 |
| `bbox` | 区域框（相对页面归一化 0–1） | 前端高亮 + 定位错误的可视化核查 |
| `reading_order` | 阅读顺序索引 | 多栏合同防串行（v3 已支持） |
| `engine` + `version` | 产生该文本的引擎与版本 | 定位错误归因（"是 OCR 的锅还是模型的锅"） |
| `ocr_conf` | 区域/行级置信度 | 低于阈值 → 触发人工复核 |

> 这张表进 Part II 的**类图/数据契约**部分，同时满足「关键抽象」「重要属性」的作业要求。

### 5.3 性能预算（用官方 CPU 数字反推，别拍脑袋）

PP-StructureV3 官方 benchmark（CPU 常规模式）：文档方向分类 3.24 ms、UVDoc 矫正 869.82 ms、版面检测 `PP-DocLayout_plus-L` **634.62 ms/页**（以上为模型推理耗时，不含前后处理）。

→ 单页粗算 **≈0.8–1.5 s**（版面 + 矫正 + OCR det/rec + 前后处理）；20 页 ≈ **20–40 s**（不含 OCR 文本识别的大头，实际取 40–80 s 区间更稳）。
→ 与 NFR-P-03「OCR 单页 P95 ≤3 s」**可满足**；与 NFR-P-01「20 页 P95 ≤180 s」也有余量，但**前提是不要 2C 跑满并发**。
→ 结论：OCR 必须**独立进程 + 队列限流**（NFR-P-04 已要求显示排队位置），且「4C8G 起」比「2C4G」稳（成本见 §8）。

### 5.4 风险
| 风险 | 影响 | 缓解 |
|---|---|---|
| 手机拍照件（透视/阴影/反光）远差于扫描件 | 字段 F1 <0.95 → recall 崩 | 拍照引导 UI（mockup 已有）+ UVDoc 矫正 + 低置信度直接 Handoff |
| 印章/签名遮挡押金条款 | 抽取失败 | 印章子产线检出区域后**保留原文**，不做自动擦除；进"需人工确认" |
| 竖排/繁体/手写批注 | 中文 OCR 弱项 | 首期**声明不覆盖手写**（写进 SRS 范围假设），避免被评审抓 |
| 合同页数超 20 页 | 超 P95 预算 | 分段处理 + 进度提示；SRS 已限定 ≤20 页 |

---

## 6. D4 — 证据链与审计

### 6.1 三个子问题拆开看

| 子问题 | 候选 | 推荐 | 理由 |
|---|---|---|---|
| 内容完整性 | MD5 / SHA-1 / **SHA-256** | **SHA-256，对「原始字节流」计算** | NFR-R-03 已定；对原始上传字节算（**不要**对重编码后的图算，否则用户原件与哈希对不上） |
| 时间证明 | ① 本地哈希+服务器时间 ② **RFC 3161 TSA** ③ 司法区块链 | **接口化**：`TimestampProvider`（MVP=`LocalMockTSA` → 生产=`Rfc3161TSA`） | SRS §4.9 已写「MVP 用本地哈希 + 模拟时间戳」；接口化让 Part III 换真 TSA 不改业务 |
| 日志不可篡改 | ① 普通表 ② 哈希链 ③ WORM（S3 Object Lock / MinIO） | **②+③**：追加写表 + `prev_hash` 链 + 每日 root hash 落 WORM | 单独哈希链不能防「删整表」；单独 WORM 不能防「追加伪造条目」 |

### 6.2 RFC 3161 为什么是对的标准（可写进参考文献）
RFC 3161 定义 TSA（Time-Stamping Authority）的请求/响应格式与运营要求，关键点：
- TSA **只对数据的哈希（messageImprint）签名**，不接触原文（"not examine the imprint being time-stamped in any way"）→ **完美契合我们的本地 OCR / 原件不出域约束**：可以只把哈希送 TSA。
- token 内含 `genTime`、`serialNumber`、`policy`（安全策略 OID）、可选 `nonce`（防重放，RFC 明确 "RECOMMENDED"）。
- 来源：[datatracker.ietf.org/doc/html/rfc3161](https://datatracker.ietf.org/doc/html/rfc3161)（🅐 2001 年 Proposed Standard，20+ 年稳定）。

**国内落地的现实选项**（🅑 需核实采购细节）：联合信任时间戳服务中心（TSA.cn）提供标准 API 与时间戳服务器，其公开材料称截至 2025-09 中国裁判文书网已公开采用可信时间戳电子证据的案例超 11 万件、覆盖 1221 家法院，并称 2018 年山东高院在相关案件中「符合操作规范的可信时间戳电子证据，在无相反证据的情况下，其真实性应予确认」：[tsa.cn/news/4424.html](https://www.tsa.cn/news/4424.html)。
> ⚠️ 这是**厂商自述**，引用时必须写「据联合信任公开材料」，且**不得**写成"法院普遍认可 LeaseGuard 的存证"。答辩时的正确表述：**我们采用与司法实践同构的 RFC 3161 时间戳，降低证据被质疑的技术门槛。**

### 6.3 电子数据真实性的法律抓手（Part II「设计与法规对齐」的加分项）
《最高人民法院关于民事诉讼证据的若干规定》**第九十四条**列举电子数据真实性的审查因素（计算机系统是否正常运行、是否处于正常状态、是否有有效防止出错的监测核查手段等）。❓条号来自检索摘要，链接（最高法院公报）在本环境重定向失败未能逐页核验 → **写入 SRS 前需人工复核**（链接见 §12 表末）。
→ 设计含义：**审计日志与哈希校验本身要能证明"系统正常"**（校验失败即告警+阻断导出，NFR-R-03 已写），这才叫"与第九十四条对齐"，而不是"我们有哈希所以法院会认"。

### 6.4 WORM 选型的关键坑（工程提醒，评审很少见但很硬）
AWS S3 Object Lock 有两种保留模式：
- **Governance**：普通用户不能删改，但拥有 `s3:BypassGovernanceRetention` 权限者可绕过；
- **Compliance**：**任何人都不能删改，包括 root 用户**；官方原文「提前删除 compliance 模式下对象的唯一方式是删除整个 AWS 账户」。
→ 来源：[AWS S3 Object Lock 文档](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)（🅐 机制稳定）

**结论（写进 ADR）**：案件默认保存「关闭后 3 年」，如果误用 **compliance** 模式，一旦锁定就**连合法的用户删除请求（NFR-PR-03 要求 ≤15 个工作日删除）都无法执行**——这会直接违反隐私需求。因此：
- 用 **governance + legal hold**（可审计的例外删除路径），或
- 更简单：**MinIO 对象锁（自托管）+ 独立审计库**，把"不可篡改"落在哈希链而非存储层。
- 并且：**用户删除请求与"存证不可篡改"必须有明确的优先级规则**（建议：存证哈希与时间戳保留，原文加密后删除/墓碑化）——这是 Open Issue，建议列进 Part II 的 Open Issues。

---

## 7. D5 — 隐私与出域

### 7.1 推荐数据流（单一收口）

```
[本地] 上传原件 → 加密存对象存储（不出域）
       → PP-StructureV3 OCR（本地进程，无网络）
       → PII 识别与代名化（Presidio + 中文自定义 recognizer）
       → Egress Builder：按字段白名单构造出域 payload（含 egress_decision）
            ├ allow → LiteLLM Gateway（境内供应商、零留存）→ 结果回填
            └ block → 阻断 + 自动创建 Handoff（A2，符合 v2-canon §6）
       → 出域台账（字段清单/token/响应状态）→ 用户可见（UC-14）
```

**为什么"单一收口"是必须的**：NFR-PR-01 的验收方法是「数据流走查与**网络抓包**」。只要有一处业务代码直接 `requests.post` 到模型 API，抓包就会露。收口点唯一 → 可用 **1 条 pytest + 1 条网络策略**证明「除 gateway 外无外连」。

### 7.2 技术选型对比

| 环节 | 候选 | 推荐 | 理由 / 注意 |
|---|---|---|---|
| PII 识别 | ① 正则（手机号/身份证/银行卡）② Presidio（可插 NER + 规则 + 校验位）③ 云 PII 服务 | **①+②**：正则兜底 + Presidio 做姓名/地址/机构 | Presidio 提供 analyzer/anonymizer/image redactor/structured 四模块，支持**代名化（pseudonymization）**与**加密还原**示例，且有 **LiteLLM proxy 做 PII masking** 的官方 sample：[presidio 文档](https://presidio.dataprivacystack.org/)、[samples/docker/litellm](https://presidio.dataprivacystack.org/samples/docker/litellm/)。⚠️ 官方明确警告「自动检测**不保证找到全部**敏感信息」→ 我们必须做**双重扫描 + 失败阻断**，不能宣称 100% |
| 模型网关 | ① 各业务直连 SDK ② LiteLLM（统一 100+ 供应商、虚拟 key 预算、成本记录） | **②** | [docs.litellm.ai](https://docs.litellm.ai/)：一个端点、per-key 预算、逐请求成本记录 → 直接满足 NFR-A-07「token 计费日志」与「供应商可替换」 |
| 代名化映射 | ① 全局字典 ② per-case salt + 本地 AES 加密映射表 | **②** | SRS 7.3.4 已写「映射表仅存本地加密库，供应商侧无法回推」；per-case salt 防止跨案件关联 |
| 脱敏失败 | ① 放行并记录 ② 阻断 | **②阻断**（SRS 已定） | 但要区分「PII 命中且无法代名化」vs「识别器异常」两类原因，便于运维 |

### 7.3 供应商契约清单（NFR-PR-02 的落地清单，建议做成表格进 Part II）
零留存 / 不用于训练 / 境内处理（含**子处理者**与备份地域）/ 可审计（提供调用日志或审计报告）/ 删除 SLA / 变更通知 / 违约与退出条款 / 是否支持私有化部署。
→ 🅑 2026 现状：境内主流供应商（如阿里云百炼）已在区域维度区分部署范围（北京/新加坡/法兰克福/弗吉尼亚等），**签约时"境内处理"是可选区域配置而非默认**，需要在网关层固定 region。依据：[qwen-plus 模型页（含各区域部署范围与价格）](https://www.alibabacloud.com/help/zh/model-studio/qwen-plus)。

### 7.4 风险
| 风险 | 缓解 |
|---|---|
| 中文人名/地址漏检（Presidio 中文支持弱于英文，❓需实测） | 自建中文 recognizer（正则+百家姓+行政区划词典）+ 出域前**字段白名单反向校验**（不在白名单的字段一律丢弃，不依赖"识别到了才删"）← 这是最重要的一条：**白名单优于黑名单** |
| 日志泄漏 PII | 结构化日志只允许白名单字段；CI 用固定 log fixture 跑 PII 扫描，目标 0 命中 |
| 图片人脸/签名 | 本地上传时检测区域并模糊（不参与出域）；原图加密保留 |
| 出域台账本身含 PII | 台账只记字段名与计数，不记值 |

---

## 8. D6 — 评测与门禁 + D7 部署成本

### 8.1 D6 评测：候选对比

| 方案 | 能算条款级 recall/precision 吗 | 与 pytest/CI 集成 | 学习成本 | 判断 |
|---|---|---|---|---|
| 自研 eval runner（读标注 JSON → 跑流水线 → 出混淆矩阵） | ✅ 原生 | ✅ 直接 | 中（~3–5 天） | ✅ **主方案** |
| deepeval | 部分（指标导向，条款级需自定义 metric） | ✅ 有 pytest 集成 | 中 | 可选（用于解释质量断言） |
| RAGAS | ❌（面向 RAG 检索质量） | 中 | 中 | 不适用（本项目无 RAG） |
| LangSmith / Langfuse evals | 部分（trace 级打分） | 中 | 中 | 可选；LangSmith 为 SaaS → 数据出境风险，排除 |

依据：DeepEval 自述为 LLM evaluation framework，面向「build reliable evaluation pipelines to test any AI system」：[deepeval.com](https://deepeval.com/)（🅑）。
> 注意：SRS 里没有 RAG，别为了"显得先进"塞向量库——**检索增强在"合同审查"这个任务上收益可疑，且会把不确定性和成本都加上去**。这是一个好的「alternatives considered」论据。

**推荐的评测分层（写进 ADR）：**

| 层 | 单位 | 指标 | 谁阻断发布 |
|---|---|---|---|
| L1 纯函数单测 | `rule_match` / `deposit_calc` | 期望命中集合（精确匹配） | ✅ 阻断（CI 秒级） |
| L2 条款级回归 | 条款（span + 标签 + 等级） | 高风险 recall / 全量 recall / precision / macro-F1 / 字段 F1 / OCR 字符准确率 | ✅ 阻断（跑完约 300+30 份） |
| L3 端到端用例 | 案件（UC-02→05） | 步数 ≤8、token ≤60k、成本 ≤¥0.60、P95 | ✅ 阻断 |
| L4 安全/注入 | 攻击用例 | 越权 0、工具白名单 0 例外、出域 PII 0 | ✅ 阻断 |
| L5 解释质量 | 风险卡 | LLM-as-judge 打分 / 人工 5 份抽查 | ⚠️ 告警，不阻断 |
| L6 元指标 | —— | **注入用例检出率**、回归集覆盖率（规则条数/条款类别） | ⚠️ 告警（防"regression set 太简单"） |

**κ 流程（NFR-A-04 的可执行版）**：3 人交叉标注 → 两两计算 Cohen's κ（3 组）→ 报告**最小值**与均值 → 若 min <0.75 则对分歧条款开会裁定并**回写标注规范**（不是直接改标注）→ 裁定后重新计算。建议同时报 Fleiss' κ 作为三人一致性汇总。❓κ 计算建议用 `statsmodels` / `scikit-learn` 现成实现并锁定版本（避免用 Excel 手算被质疑）。
> 「为什么 LLM-as-judge 不能判 recall/precision」的理由要写进 ADR：judge 本身是 inferential 的（Fowler 分类），有非确定性；用它测 recall 等于用一个测不准的尺子校准另一把尺子，且**无法满足 SRS「条款级逐条比对」的口径定义**。

### 8.2 D7 成本：¥300/月 到底够不够（用一手价格算）

**LLM 单价（一手）**：阿里云百炼 qwen-plus（华北2 北京，输入 ≤128k 阶梯）：输入 **$0.115 / 百万 tokens**，输出 **$0.287 / 百万 tokens**（非思考模式）；思考模式输出 **$1.147 / 百万 tokens**；缓存命中输入 $0.023。页面更新于 2026-10-11：[qwen-plus 模型信息](https://www.alibabacloud.com/help/zh/model-studio/qwen-plus)（🅑 价格随活动变动，引用须写日期）。

**单次审查 token 成本**（按 60k 预算、输入:输出 ≈ 7:3 估）：
- 输入 42k × $0.115/M = $0.00483
- 输出 18k × $0.287/M = $0.00517
- 合计 **≈$0.0100**，按 1 USD≈7.1 CNY（❓汇率假设）→ **≈¥0.07/次**
- 即使解释步开思考（4k 思考输出 × $1.147/M = $0.0046 ≈ ¥0.033）→ 总计 **≈¥0.10–0.15/次**

→ **相对 ¥0.60 上限有 4–8 倍余量**。这个余量正好用于：重试、条号校验二次生成、L5 judge 调用。**结论：LLM 成本不是瓶颈，无需在 Part III 之前做复杂优化**（模型路由与缓存可以留作"有余力再做"）。

**基础设施单价（一手，🅑 2026-02 抓取，活动价浮动）**：阿里云 2 核 4G 包年包月——经济型 e（ecs.e-c1m2.large）**47.52 元/月**（按量 0.225 元/时）；通用算力型 u2a **131.2 元/月**；c6a 140.8 元/月；活动价 u1 2C4G 约 **199 元/年**（企业特惠）、经济型 e 约 599.93 元/年起。来源：[阿里云 2 核 4G 价格（开发者社区，2026-02-01）](https://developer.aliyun.com/article/1709770)。
> ⚠️ 该页为社区文章，非官方价格页；正式采购前须以 [aliyun.com/price](https://www.aliyun.com/price) 为准 → 进 §13 需核实。

**月成本三档（每档都标注了"够不够"）：**

| 项目 | 极简档（省钱） | 推荐档（稳妥） | 说明 |
|---|---|---|---|
| 应用 + DB + Redis + MinIO（单机 Compose） | 2C4G 经济型 e ≈ ¥48 | 2C4G u2a ≈ ¥131 | 推荐档是为 OCR 留 CPU 余量 |
| OCR 进程 | 与上面同机（抢 CPU） | 同机但限并发=1 | 不加机器，靠队列限流保 P95 |
| 对象存储（100 GB 原始/存证） | ~¥12（❓OSS 标准单价需核） | ~¥12 | 可用 MinIO 本地盘 → ¥0，但备份另需空间 |
| 公网带宽 | 按流量（❓单价需核） | 固定 3 Mbps（❓约 ¥20–70/月） | 图片上传是主要流量 |
| LLM | ¥50 | ¥150 | 推荐档≈1000–1500 次审查/月 |
| 备份/快照 | ¥10 | ¥20 | RPO 关键 |
| 时间戳 TSA | ¥0（mock） | ¥0–30（❓按次计费需核实） | MVP 不买 |
| **合计** | **≈¥120** | **≈¥330** | 推荐档**略超** ¥300 |

→ **结论（要诚实写进 Part II）**：
1. ¥300/月 **可行**，但必须走「极简档 + LLM 上限 ¥150」，即 **月预算 ≈ ¥180–230**，余量不足 ¥100。
2. 任何「多机/GPU 常驻/托管 K8s/托管数据库」都会突破预算 → 这反过来**支持** Docker Compose 单机的选择。
3. 因此必须实现「达月预算上限 → 降级为规则结果 + 人工复核」（NFR-A-07 已要求），把成本风险变成**功能降级**而不是**账单事故**。

### 8.3 D7 部署：单机 vs 云托管

| 方案 | 月成本 | 可用性能力 | 运维负担（3 人） | 判断 |
|---|---|---|---|---|
| **Docker Compose 单机** | ¥48–131 | 单点；靠快照+重启，**难以支撑 99.5%** | 低（1 台机器） | ✅ **推荐（试点）** |
| 同机 + 托管 RDS/OSS | ¥300+ | 高（RPO 可到分钟级） | 中 | 超预算，留 Part III 升级路径 |
| 托管 K8s（ACK 等） | ¥500+ | 高 | 高 | ❌ 3 人团队不必 |
| Serverless（函数计算） | 按量 | 冷启动 + 长任务（180s）不适配 OCR | 中 | ❌ |

**必须显式处理的冲突（这是本文档最"扎心"的发现，建议直接进 ADR 与 Open Issues）：**
> SRS 承诺「月度可用性 ≥99.5%、RPO ≤15 min、RTO ≤4 h」（NFR-R-01/02），但技术栈承诺 Docker Compose 单机 + 试点预算 ¥300/月。**单机 + 每日快照的 RPO 实际是 24 h，不是 15 min。**
> 三种处置（选一并写进 ADR）：
> ① **改承诺**：试点期 RPO 降级为 1 h（每 15 min 做 Postgres WAL 归档 + 每小时对象存储增量同步），99.5% 降级为「试点期尽力而为，R1.0 后按预算提升」；
> ② **加钱**：加托管数据库（估算 +¥60–100/月）→ 突破 ¥300；
> ③ **改架构**：把"存证/审计"这类必须不丢的数据放对象存储（多副本），业务库可重建 → RPO 需求只对部分数据成立。
> **推荐 ①+③ 组合**，并在 Part II 的 Open Issues 明写"这是预算约束下的有意降级，不是遗漏"。评审最吃这一套。

---

## 9. D8 — 可观测性

| 方案 | 自托管 | Trace 粒度 | 成本可见性 | 与 OTel | 合规风险 | 判断 |
|---|---|---|---|---|---|---|
| **OpenTelemetry（SDK + Collector）** | ✅ | 手动/自动 span，够用 | 自建 metric | 本体 | 低（数据在自有后端） | ✅ **唯一标准** |
| Langfuse（自托管） | ✅ | 强（LLM/generation/tool/session/graph） | **强**（内置 cost/token） | ✅ 官方称基于 OTel | 低（自托管） | ✅ 可选增强（Part III 再看） |
| LangSmith | ❌（SaaS） | 强 | 强 | 部分 | **高**（合同/条款出境） | ❌ 排除 |
| 纯日志 + 手工埋点 | ✅ | 弱 | 需自算 | ❌ | 低 | 仅作兜底 |

依据：Langfuse 自述开源、可自托管、基于 OpenTelemetry "to increase compatibility and reduce vendor lock-in"，trace 含 LLM 与非 LLM 调用、agent graph、成本与延迟：[langfuse.com/docs](https://langfuse.com/docs)。OTel GenAI 语义约定见 [opentelemetry.io/docs/specs/semconv/gen-ai/](https://opentelemetry.io/docs/specs/semconv/gen-ai/)（🅑 该约定仍在演进，❓属性名可能变动）。

**推荐：双链路，绝不合并**

| 链路 | 目的 | 存哪 | 保留 | 含 PII 吗 |
|---|---|---|---|---|
| **Trace**（OTel → 自托管后端） | 调试、性能、成本归因 | 可采样、可丢 | 7–30 天 | **禁止**（只记 token 数、耗时、工具名、状态码） |
| **Audit**（Postgres 追加写 + 哈希链） | 合规、举证、NFR-S-04 | 不可丢、不可改 | **≥1 年** | 仅记"谁在何时对哪个案件做了什么" |

**为什么必须分开（答辩金句）**：trace 系统的设计目标允许丢弃与采样，而审计日志的法律要求是"完整、连续、不可篡改"。**用 trace 当审计 = 在沙子上刻碑。**
**工程注意**：Langfuse 自托管需要额外容器（Web + Postgres + ClickHouse/Redis 一类），在 2C4G 单机上会挤压 OCR 的 CPU → **建议 Part II 只写"OTel 为唯一标准 + Langfuse 为可选/Part III 评估"**，不要一开始就上。

---

## 10. ADR 清单（建议 Part II 正式写 8 条，按重要性排序）

| ADR | 标题 | 决策一句话 | 记录的关键 trade-off | 状态 |
|---|---|---|---|---|
| **ADR-01** | Agent 编排采用自研确定性状态机 | 不用 LangGraph/Temporal/Agents SDK，LangGraph 为 Plan B（切换条件：恢复+挂起自研 >3 人日） | 控制力/可测试性 ↔ 自研 checkpoint 成本；30h/周 ↔ 框架学习成本 | Proposed |
| **ADR-02** | 风险裁决归规则引擎，LLM 只抽取与解释 | 三段式；条号只读规则库 + 生成后存在性校验 | recall 可归因 ↔ 规则库维护成本 | Proposed |
| **ADR-03** | 文档处理双引擎 + 条款定位契约 | PP-StructureV3 主 + Docling 备；统一 `clause_id/page/bbox/reading_order/engine_version/ocr_conf` | 中文 OCR 精度 ↔ 引擎耦合；条款高亮能力 ↔ 契约复杂度 | Proposed |
| **ADR-04** | 出域单一收口 + 反向白名单 | 只有 Egress Builder 能出网；字段白名单而非"识别到才删"；失败即阻断 + A2 建 Handoff | 隐私强保证 ↔ 字段白名单维护；漏检风险 ↔ 可用性 | Proposed |
| **ADR-05** | 时间戳接口化 + 存证哈希口径 | `TimestampProvider`（mock→RFC 3161）；SHA-256 对原始字节 | MVP 速度 ↔ 司法有效性；接口抽象 ↔ 多一层 | Proposed |
| **ADR-06** | 审计日志用哈希链 + governance WORM（不用 compliance） | 因为 compliance 不可逆，会撞 NFR-PR-03 的删除义务 | 不可篡改性 ↔ 用户删除权（需明确优先级：哈希留、原文删） | Proposed |
| **ADR-07** | 评测门禁：哪些指标阻断发布 | L1–L4 阻断、L5–L6 告警；LLM-as-judge 不参与 recall/precision | 质量保证强度 ↔ 发布速度（30h/周的现实） | Proposed |
| **ADR-08** | 试点期部署与可靠性指标的显式降级 | 单机 Compose + 15 min WAL 归档；RPO 15min→1h、可用性 99.5%→尽力而为 | 预算 ¥300 ↔ 可靠性承诺；诚实降级 ↔ 指标好看 | Proposed（**评审加分项**） |
| ADR-09 | 可观测性：OTel 为唯一标准，Langfuse 可选 | trace 与 audit 分离；禁止 trace 承载 PII | 调试便利 ↔ 隐私与合规 | 可合并进 ADR-06 |
| ADR-10 | 模型路由与预算降级 | 小模型抽取 / 强模型解释 / 同指纹缓存；达预算上限降级为规则结果 | 成本 ↔ 体验；缓存 ↔ 规则版本一致性 | 可留给 Part III 实测后写 |

---

## 11. 留给 Part III 原型验证的清单（Part II 只写"待验证"，不写结论）

| # | 待验证问题 | 验证方法 | 若失败的影响 |
|---|---|---|---|
| V1 | 8 步是否装得下 UC-02→UC-05（含缺失条款+修订函） | 30 份真实合同回放，统计实际步数分布 | 需合并步骤或放宽步数（→ 改 SRS） |
| V2 | 60k token 是否够（含重试） | 实测 token 分布 P50/P95 | 预算与成本指标联动调整 |
| V3 | PP-StructureV3 在**手机拍照件**上的字段 F1 能否到 0.95 | 30 份拍照 + 30 份扫描对照 | recall≥95% 的前提失效 → 降级策略需前置 |
| V4 | 中文人名/地址 PII 召回率 | 50 份人工构造脱敏件，算漏检 | 出域门禁不可靠 → 必须走更保守白名单 |
| V5 | 单次审查实测成本与延迟 | 100 次回放，记录 token 与分段耗时 | ¥0.60 / 180s 指标需重设 |
| V6 | 2C4G 单机能否撑 P95 180s（含并发 5） | k6 压测 + OCR 耗时埋点 | 需加机器或限流（→ 成本 +） |
| V7 | 规则库首期覆盖率（上海 5 组规则） | 30 份真实合同上的人工核对 | 冷启动风险 → 缩范围到押金一组 |
| V8 | 3 人标注 κ 实测值 | 60 份双/三标注，算 κ | κ<0.75 → 标注规范要重写 |
| V9 | 自研 checkpoint/恢复的真实成本 | 计时开发（>3 人日则切 LangGraph） | ADR-01 需改 |
| V10 | RFC 3161 TSA 接入成本与报价 | 询价 + 用开源 TSA 客户端打样 | 若太贵 → 长期停在 mock + 区块链存证替代方案 |
| V11 | 出域网络收口能否被"抓包"证明 | tcpdump + 网络策略演练 | 隐私验收无法举证 |
| V12 | 用户删除与"存证不可篡改"的冲突如何 UX 化 | 设计 2 个原型方案做 5 人测试 | 直接撞 NFR-PR-03 |

---

## 12. 参考来源（全部为本文实际抓取的一手页面）

| # | 来源 | 一句话说明 | 用于 |
|---|---|---|---|
| 1 | [arxiv.org/abs/2601.01743](https://arxiv.org/abs/2601.01743) | 《AI Agent Systems: Architectures, Applications, and Evaluation》2026-01 综述，给出组件/编排/部署三层分类与三大 trade-off | §2.1、D1 |
| 2 | [martinfowler.com/articles/harness-engineering.html](https://martinfowler.com/articles/harness-engineering.html) | Böckeler 2026-04-02：Guides/Sensors × computational/inferential、steering loop、三种 regulation 维度、Ashby 定律 | §2.2、D6 |
| 3 | [docs.temporal.io/ai](https://docs.temporal.io/ai) | Temporal 官方 Durable AI：崩溃/多日等待恢复、Approval 模式、LangGraph/OpenAI Agents 集成、**Celery 迁移指南** | D1 |
| 4 | [openai.github.io/openai-agents-python](https://openai.github.io/openai-agents-python/) | Agents/Handoffs/Guardrails/Sessions/Tracing 五原语，内置「跑到任务完成」的循环 | D1 |
| 5 | [docs.langchain.com/oss/python/langgraph/interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) | LangGraph 人工介入（interrupt）与持久化恢复（🅑 URL 易变） | D1 Plan B |
| 6 | [docs.dify.ai](https://docs.dify.ai/) | Dify 开源 LLM 应用平台，workflow/chatflow/agent，自托管 Docker Compose | D1（排除理由） |
| 7 | [paddleocr.ai/.../PP-StructureV3.html](https://www.paddleocr.ai/latest/version3.x/pipeline_usage/PP-StructureV3.html) | PP-StructureV3 七模块、版面 20 类（含印章）、多栏阅读顺序、Markdown 输出、CPU 推理耗时、训练集含**合同** | §5 |
| 8 | [paddleocr.ai/.../ppstructure/overview.html](https://www.paddleocr.ai/latest/version2.x/ppstructure/overview.html) | PP-Structure v2 能力清单（版面分析/复原/KIE），说明 SRS 里的"PP-Structure"应更正为 V3 | §5.1 |
| 9 | [docling.ai](https://docling.ai/) | Docling（MIT、离线）PDF/Office/图像/音频 → DoclingDocument，强调 reading order、表格与 **provenance** | §5 |
| 10 | [github.com/opendatalab/MinerU](https://github.com/opendatalab/MinerU) | MinerU：复杂 PDF/Office → LLM-ready Markdown/JSON | §5（备选） |
| 11 | [datatracker.ietf.org/doc/html/rfc3161](https://datatracker.ietf.org/doc/html/rfc3161) | RFC 3161 TSP：TSA 只对哈希签名、nonce 防重放、policy/accuracy 字段 | D4 |
| 12 | [docs.aws.amazon.com/.../object-lock.html](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) | S3 Object Lock：governance vs compliance，compliance 连 root 都不能删 | §6.4 |
| 13 | [tsa.cn/news/4424.html](https://www.tsa.cn/news/4424.html) | 联合信任（TSA.cn）《可信时间戳 20 件司法典型案例》2025-09：11 万+ 文书、1221 家法院（厂商自述） | §6.2 |
| 14 | [presidio.dataprivacystack.org](https://presidio.dataprivacystack.org/) | 微软 Presidio（现社区托管）：analyzer/anonymizer/image redactor/structured，支持代名化与加密；官方声明"不保证找全" | D5 |
| 15 | [presidio.../samples/docker/litellm](https://presidio.dataprivacystack.org/samples/docker/litellm/) | Presidio 官方 sample：用 LiteLLM proxy 做 LLM 调用前的 PII masking | D5（架构先例） |
| 16 | [docs.litellm.ai](https://docs.litellm.ai/) | LiteLLM：100+ 供应商统一端点、虚拟 key 预算、逐请求成本记录、MCP/A2A 网关 | D5、成本 |
| 17 | [langfuse.com/docs](https://langfuse.com/docs) | Langfuse：开源可自托管、基于 OTel、trace/成本/评测/提示词版本 | D8 |
| 18 | [deepeval.com](https://deepeval.com/) | DeepEval：LLM 评测框架，可做 pytest 集成的回归断言 | D6 |
| 19 | [opentelemetry.io/.../semconv/gen-ai](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | OTel GenAI 语义约定（🅑 仍在演进） | D8 |
| 20 | [anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents) | Anthropic：**workflow（预定义代码路径）vs agent（模型自导向）** 的经典区分；"先直接用 API，不要急着上框架"（旧 /engineering/ 路径会重定向到此） | D1、D2 |
| 21 | [alibabacloud.com/help/zh/model-studio/qwen-plus](https://www.alibabacloud.com/help/zh/model-studio/qwen-plus) | qwen-plus 各区域部署范围与**每百万 token 单价**（2026-10-11 更新）→ 成本测算基准 | §8.2、D5 境内 |
| 22 | [developer.aliyun.com/article/1709770](https://developer.aliyun.com/article/1709770) | 阿里云 2 核 4G 各实例包年包月价格与活动价（2026-02-01，社区文章） | §8.2 |
| 23 | [gongbao.court.gov.cn（检索命中，链接重定向未通）](http://gongbao.court.gov.cn/Details/0c15319f2bdbabb8e398035f775385.html) | 《民事诉讼证据的若干规定》修改决定，**增加第九十四条**（电子数据真实性审查因素）❓未逐页核验 | §6.3 |

---

## 13. 需核实清单（Part II 定稿前逐条销项）

| # | 待核实项 | 影响 | 建议动作 |
|---|---|---|---|
| C1 | 《民事诉讼证据的若干规定》第九十四条原文与条号（链接重定向失败） | 法规引用正确性（SRS §4.10 明确禁止编造条号） | 用北大法宝/国家法律法规数据库核原文后再引用 |
| C2 | OWASP ASVS 当前版本（4.0.3 vs 5.0？检索只见二手博文） | NFR-S-01 的"L2"需绑定版本 | 到 asvs.dev / OWASP 官方 repo 确认后写版本号 |
| C3 | 阿里云 2C4G 报价（来源为社区文章） | 成本论证 | 以 aliyun.com/price 官方价目为准，写明抓取日期 |
| C4 | OSS / 带宽 / 快照 单价与 TSA 按次报价 | ¥300 预算表 | 官网价目表 + 向 TSA 询价 |
| C5 | 美元兑人民币汇率假设（本文用 7.1） | 成本测算 | 写明"假设"，或用人民币计价模型页 |
| C6 | Presidio 中文（姓名/地址）识别实测召回 | 出域门禁强度 | Part III 用 50 份样本实测（V4） |
| C7 | MinerU 许可证与商用条款 | 备选引擎可用性 | 读 LICENSE |
| C8 | LangGraph 当前 API（interrupts/checkpointer 名称与用法） | Plan B 可行性 | 以当期官方文档为准，别照抄旧教程 |
| C9 | RFC 8785（JSON 规范化）是否需要用于审计链哈希 | 哈希可复算性 | 若跨语言复算，建议引入 JCS；否则固定 canonical JSON 规则并写进 ADR |
| C10 | PP-StructureV3 具体模型版本与下载体积（部署磁盘预算） | 单机磁盘与部署脚本 | 实测 docker 镜像大小 |

---

## 14. 三条给 Lead 的提示（如何把这份调研变成 Part II 的分数）

1. **别把本文档直接倒进报告**。Assignment 2 要的是「**决策 + 理由 + 风险**」，不是"技术调研报告"。建议：§0 的表变成 Architecture 章节的 ADR 索引；§3–§9 每个 D 抽取「对比表 1 张 + 推荐 1 段 + 风险 1 张」，其余进附录。
2. **拿 3 张图换 3 页文字**：① 编排器+工具注册表+预算守卫的组件图（对应 §3.2）；② 出域数据流图（对应 §7.1，这张最能体现隐私设计功力）；③ harness 映射图（对应 §2.2 表，把 Guides/Sensors 画成左右两栏，本项目构件填进去）。三张图都能直接沿用现有 PlantUML 工具链。
3. **主动暴露 §8.3 的 RPO 冲突**。课程明确要 "Open Issues and Risks" 和"显式写出弱点"；一个自己发现并给出三种处置方案的预算-可靠性冲突，比十个"我们会做好监控"的空话更能证明设计成熟度。
