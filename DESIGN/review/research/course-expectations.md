# 课程到底要什么：Part II（Design）期望提炼

> 对象课程：System Analysis and Design（同济大学，Yan Liu，2026–2027 秋）
> 调研范围：`course/lectures/1,3,4,5,A`、`System Analysis & Design Assignment_1.pdf`、`System Analysis & Design Assignment_2.pdf`（**仓库根目录已存在**）、仓库内 rubric/compliance 文件。
> 输出定位：供 Lead 做 Part II 架构决策与排期；只看结论与依据，不复述讲义全文。

---

## 0. 证据分级约定（全文通用）

| 标记 | 含义 | 可信度 |
|---|---|---|
| 【原文】 | 课程材料直接可引的文字，附 `文件:页` | 高——可直接当作评分依据 |
| 【OCR】 | 讲义为图片页，经 tesseract 提取（可能有个别识别噪音），附页号 | 中高——语义可信，字面需谨慎引用 |
| 【推断】 | 我基于多处原文的推理，**不是课程原话** | 中——可用于决策，不可当引文 |
| 【团队自制】 | 仓库内 `SRS/archive/previous/review/*` 等由本项目「srs-reviewer」角色自建的文件，**不是老师给的官方 rubric** | 低（作为官方依据）／高（作为内部一致性基线） |

**一个必须先纠正的认知**：`SRS/archive/previous/review/rubric.md` 与 `compliance-checklist.md` 顶部均自述是其内部评审角色为 Part I 自制的 100 分制评分表与合规清单（依据是作业原文 + lecture 关注点）。它们对 Part II **没有官方效力**，但其维度划分与「红线」思路可直接复用。

---

## 1. 结论先行：这门课在 Part II 到底要什么

| # | 课程真正要的东西 | 一句话证据 |
|---|---|---|
| 1 | **决策质量 > 文档体量** | 【原文】"The quality of your design decisions matters more than the volume of your documentation."（Assignment_2 p1） |
| 2 | **问题驱动，不是模式驱动** | 【原文】"Good design begins with understanding the problem, not choosing a solution."（A2 p1）；【OCR】L5 p3/p8 副标题重复三次 "Start with the Problem, not the solution pattern" |
| 3 | **每个关键决策都要「替代方案 + 为什么」** | 【原文】"evaluate alternatives against the system's goals, and justify not only what you choose, but why."（A2 p1） |
| 4 | **三视角架构 + 决策日志/ADR + 质量属性 + 风险 + 系统级图** | 【原文】A2 §A（p2–p3）逐条列出 8 项 |
| 5 | **模型要能指导实现，且只对关键部分深挖** | 【原文】"architectural blueprint for implementation... Make the overall structure coherent while examining complex or consequential parts in greater depth."（A2 p1） |
| 6 | **敏捷架构：不做全量决策** | 【原文】"An agile solution architect does not decide everything upfront."（A2 p3）；【OCR】L5 p14 "Delay design decisions until they are absolutely necessary" |
| 7 | **agentic 系统必须回答 5 类专属关注点** | 【原文】"agent roles, tool interfaces, memory and state, orchestration, and guardrails"（A2 p1）；§4 又加 "planner and executor separation, tool use boundaries, human oversight, and appropriate levels of agent autonomy"（A2 p3） |
| 8 | **为 Part III 的 PoC 标出「哪些决策待验证」** | 【原文】"Identify critical decisions that a prototype or PoC can test."（A2 p3）；Open Issues 交付物原文（A2 p2） |

---

## 2. 官方口径：Assignment 2 原文逐条拆解

### 2.1 权重与总评结构（关键事实）

【OCR】`course/lectures/1. Course Introduction & System Design in the Agentic Era.pdf` p7（Assessment 页）：

```
One Project, Delivered in Three Assignments
Requirements -> Design -> Agentic Implementation  (Continuously Evaluated)

Assignment I — Requirements (30%)   = Ideate (15%) + Requirements/Analysis (15%)
Assignment II — Design (30%)        = 中期设计展示（All Teams）+ 最终设计交付
Assignment III — Design Refinement & Implementation (30%)
Attendance (10%)  Weeks 1–16
Total = 3 × 30% + 10% = 100%   每队 ≤ 4 人
```

→ 【推断】Part II 的 30% 内部大概率仍按「展示/过程」与「最终交付物」两部分计；**展示不是走过场**，因为作业原文明确 "incorporating the feedback you received" 后才是终稿。

### 2.2 展示与提交（硬性行政要求，最易被当废话忽略）

| 项 | 原文 | 来源 |
|---|---|---|
| 展示时间 | "In class, Week 9 or Week 10; your team's session will be announced on Canvas" | 【原文】A2 p2 |
| 展示时长 | **6 min per team, all members present** | 【原文】A2 p2 |
| 幻灯片 | "Upload to Canvas **before your session starts**" | 【原文】A2 p2 |
| 终稿 | Canvas, **2026/11/20 19:00**（Week 10 末），含全部设计工件 | 【原文】A2 p2 |
| 起始点 | "Start from your Part I SRS and the feedback you received" | 【原文】A2 p2 |

### 2.3 九项交付物（原文表，A2 p2）

| No. | Artifact | 原文描述 | 判断 |
|---|---|---|---|
| 1 | Design Summary（**~500 words**） | 自 Part I 的进展；变了什么、为什么；当前状态 | 字数硬性，超写=跑偏 |
| 2 | Architecture and Key Decisions | 逻辑/部署/技术架构 + 决策理由 | 主战场，见 §2.4 |
| 3 | Design Models | 领域/结构/交互模型 | 见 §2.5 |
| 4 | Updated Requirements | Part I 需求精化 + **change log** | 与 No.1 的"变化"呼应 |
| 5 | UI and UX Design | 界面原型 + 用户流程 | Part I 已有 7 屏可复用 |
| 6 | Open Issues and Risks | 未决问题、设计不确定性、**留给 Part III 原型验证的决策** | 常被写成普通风险清单 |
| 7 | AI Tools Reflection | 使用、贡献、局限、批判性评估 | 与 Part I §11 同口径 6 行 |
| 8 | Annotated References（**每条 200–300 words**） | 文献及其对设计选择的影响 | 相比 Part I 的 30–60 词**放大 4–10 倍** |
| 9 | Team member contributions | 每人在分析/建模/设计/决策中的贡献 |  Part I 已有分工基线 |

### 2.4 Architecture and Key Decisions 的 8 个必答项（A2 p2–p3）

| 必答项 | 原文关键词 | 备注 |
|---|---|---|
| 逻辑架构 | "Major subsystems or components, responsibilities, and relationships" | 与 L5 Architecture 0 的 subsystems&component view 同构 |
| 部署架构 | "Runtime environments, deployment nodes, components distribution" | L4 4+1 的 Deployment view |
| 技术架构 | "languages, frameworks, platforms, services, and **models**, including **alternatives considered**" | 「models」= LLM 模型选择；alternatives 是硬要求 |
| 关键决策 | "Alternatives and rationale, documented in a **decision log or ADRs**" | 二选一，但必须有 |
| 质量属性 | "Priorities such as performance, security, and maintainability, and **how the architecture addresses them**" | 要写"架构怎么满足"，不是抄 NFR 列表 |
| 架构风险 | "Key risks and mitigation strategies" | 成对出现 |
| 系统级图 | "**At least one** architecture diagram (C4, UML, SysML, or another visual form), **accompanied by a narrative**" | 图必须配叙述，禁止裸图 |
| agentic | "Address relevant agent specific design concerns" | 见 §6 |

### 2.5 Design Models 的原文要求（A2 p3）

- "Model **use case realizations** where appropriate"
- 类图：Key abstractions, **responsibilities**, important attributes
- 交互图：Sequence 或 collaboration，**realize important use cases**
- 记法自由："C4, UML, SysML, or **any graphical or visual representation** that communicates and specifies the design effectively"

→ 【推断】课程对记法宽容、对"能否讲清关键用例如何被对象协作实现"严格；这与 L5 p41–42 的 Use-Case Realization 五步完全同源。

### 2.6 4 条 Encouraged Practices（几乎必然是评分锚点）

| 原文（A2 p3 §4） | 落地含义 | 对应讲义 |
|---|---|---|
| **Reflection**: "Revisit Part I assumptions and requirements, explaining what changed and why" | 需求变更日志要"有因有果"，不是"我们改了" | L1 p7 "Continuously Evaluated" |
| **Continuous architecting**: "Evolve the architecture as your understanding develops" | 架构是过程不是快照 | 【OCR】L5 p14 Continuous Architecture；p24 Agile Architecture Guidelines |
| **Design thinking**: "Reframe the problem when underlying assumptions prove questionable" | 要展示至少一次"重新定义问题" | 【OCR】L5 p4/p6 HART |
| **Design for validation** + **Agentic patterns** | 明确列出 Part III 待验证决策；planner/executor、tool boundaries、human oversight、autonomy | L5 p58；L A 的 9 组挑战问题 |

---

## 3. Lecture 5「Moving into Design」术语地图（59 页，多数为图片，已 OCR）

### 3.1 结构与定位

| 节 | 标题 | 页 |
|---|---|---|
| 0 | Design Thinking for Software Engineering | p3–p7 |
| 1 | Understanding Software Architecture | p8–p12 |
| 2 | The Nature of Design Decision | p13–p22 |
| 3 | Architecting and Modeling | p23–p39 |
| 4 | Use Case Realization | p40–p49 |
| 5 | On Design Principles | p50–p59 |

> 注：`course/lectures/` 文件名是「5. Moving into Design」，但 L1 p5 的课程大纲把它列为第 6 讲「Moving into Design: Design Principles & Architecture Styles（SRS Due //Week 7）」。**第 7 讲「Designing AI Agent Architecture」不在仓库里**——agentic 设计的正式讲义缺口，需以 L1 第 2 节 + L5 p57–59 + L A 替代。

### 3.2 Design Thinking（L5 p4–p7）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| 定义 | "A human-centered, iterative methodology for solving complex or ill-defined problems by empathizing with users, defining real needs, and converging on testable solutions."【原文】 | p4 |
| 四原则 HART | Human Rule（设计皆社会性）/ Ambiguity Rule（保留歧义）/ Redesign Rule（一切设计都是再设计）/ Tangibility Rule（让想法可触摸以便沟通）【原文】 | p6 |
| 参考 | Hehn & Mendez (2021) arXiv:2112.05549；Hehn et al. (2022) Springer《Design Thinking for Software Engineering》【原文】 | p5, p7 |

→ 【推断】"Testable solutions" + "Tangibility" 是给 Part II 的提示：原型/图要能被检验和讨论，而不是装饰。

### 3.3 架构 vs 设计（Part II 的定义底座，L5 p9–p12）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| 三个经典定义 | Shaw & Garlan：计算组件 + 组件间交互；Bass/Clements/Kazman：elements + properties + relations，三类结构 = **component-and-connector / module / allocation** | p9 |
| 本课操作性定义 | "**Architecture ≈ the decisions that are hard to change later**"；"Major structural choices: components, connectors, constraints, quality trade-offs"；"**Design ≈ how components are structured and interact within that frame**" | p10 |
| 敏捷≠不设计 | "Agile does NOT mean 'skip design', it means design **just enough, just in time**" | p10 |
| 三个必答问 | What components exist & responsibilities? How do they communicate and collaborate? What quality attributes do the trade-offs serve? | p10 |
| 团队属性 | "Architecture is a **team agreement**, not an individual document" | p10 |
| 三条格言 | "Everything in software architecture is a trade-off."；"**Why is more important than how.**"；"Most architecture decisions aren't binary but rather exist on a spectrum between extremes." | p10 |
| 架构四要素合成式 | "architecture **style** as the starting point, combined with the **architecture characteristics** it must support, the **logical components** to implement its behavior, and finally the **architecture decisions** justifying it all." | p11 |
| 特性清单（示意） | Availability / Reliability / Testability / Scalability / Security / Agility / Fault Tolerance / Elasticity / Recoverability / Performance / Deployability / Learnability | p11 |
| 行业实证 | 8 个大会 5,677 场演讲（2020–2024）的架构实践综述（arXiv:2507.14554） | p12 |

### 3.4 设计决策的本质（L5 p14–p22）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| Continuous Architecture 六原则 | 建产品；聚焦质量属性；**尽可能延迟决策**；为变化而架构（power of small）；为构建/测试/部署/运维而架构；按系统设计组织团队 | p14 |
| 技术雷达 | Thoughtworks Technology Radar 作个人雷达样例 | p15 |
| 架构即决策 | "to practice software architecture is to work with decisions"；"All architectural decisions are technical decisions, but not all technical decisions are architectural ones" | p16 |
| **架构决策五类** | **Structure / Cross-Functional Characteristics / Dependencies / Interfaces / Construction Techniques** | p17 |
| 决策过程谱系 | 集中↔分散；慢↔快；decision making / taking / sharing | p17 |
| Spike | "time-boxed investigations of a single question"，样例 `SPIKE-001`：Context / Time Box / Options Considered / Decision | p18 |
| ADR 样例 | 同页展示 ADR 记录样式（与 spike 记录并列） | p18 |
| 敏捷架构师三职责 | **Develop Intentional Architecture**（解决方案愿景/上下文/路线图）；**Prepare for Emergent Design**（技术 backlog、质量属性、决策 backlog、**minimum viable architecture**、保持选项开放）；**Enable Continuous Evolution**（支持团队、早期验证与反馈、技术卓越） | p21 |
| 口号 | "Right Problem, Right Solution, Right Context, Implemented Right" | p21 |
| 未知分类 | known knowns / known unknowns / unknown unknowns | p20 |

→ 【推断】p17 的「决策五类」是给 ADR/决策日志分组的现成骨架；p21 的「minimum viable architecture + keep options open」正是作业 "does not decide everything upfront" 的讲义出处。

### 3.5 Architecture 0 与 C4（L5 p24–p29）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| Architecture 0 定义 | "the set of **strategic design optimization decisions** for the system" | p24 |
| **五视图** | Subsystems and component view / Concurrency and resource view / **Distribution view** / Dependability view / **Deployment view** | p24 |
| Agile 架构准则 | 迭代 0 起即可用；架构变了就要更新表征（"An old, incorrect architecture provides little value"）；**"Don't rely on an oral history to document your architecture. Write it down or model it."**；"as simple as possible — but no simpler"；架构=多视图集成，视图由所选模式定义 | p24 |
| C4 四层 | **System Context → Containers → Components → Code**（含 "Zoom in to a component" 箭头） | p25 |
| C4 补充视图 | System **Landscape** 图；**Dynamic View**（另有 Component 示例） | p26–p28 |
| 轻量建模工具 | Miro / Mural / FigJam / Excalidraw / **Structurizr** / D2 / Ilograph / Eraser | p29 |

→ 【推断】作业要求「逻辑/部署/技术」三视角，Architecture 0 没有"技术视图"，C4 没有"技术架构"；Part II 需要自己做一次映射（见 §3.9 表）。C4 的 **Deployment 图未在 L5 出现**，但属 C4 标准补充视图，可用；引用时不要谎称"讲义要求"。

### 3.6 架构风格（L5 p30–p36，用于"alternatives considered"）

| 内容 | 原文/OCR | 页 |
|---|---|---|
| 风格定义 | "the overarching structure of how the UI and backend source code are organized ... and how that source code interacts with a datastore" | p30 |
| 反例 | "A Big Ball of Mud architecture visualized from a real code base" | p30 |
| 常见风格 | **N-Tier / Microservices / Event-Driven / Web-Queue-Worker** | p31 |
| 大数据与空间型 | Big Data and Big Compute；**Space-based Architecture**（processing unit / virtualized middleware / in-memory data grid / data-replication engine） | p32 |
| 端口适配器 | **Hexagonal / Ports & Adapters**：把 UI、数据访问、其他基础设施统称 infrastructure layer，目标是业务逻辑与基础设施解耦，"perfect fit for the domain model pattern" | p33 |
| 微内核 | core system + plug-in modules；提供 extensibility / flexibility / isolation | p34 |
| 微服务拓扑 | Common Pattern Topologies | p35 |
| 编排 vs 协同 | **Choreography and Orchestration** | p36 |

→ 【推断】Part II 技术架构若要"alternatives considered"，最省力的对手是 N-Tier（单体）vs 端口适配器 vs Web-Queue-Worker（异步重活）——正好覆盖本项目「上传→OCR→抽取→规则→生成」的流水线特征。

### 3.7 数据、DDD 与边界（L5 p22, p37–p39）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| 隔离三手法 | 垂直切分架构；用 DDD 分解；vertical slices + DDD（微服务/bounded contexts） | p22 |
| DIKW | Data → Information → Knowledge → Wisdom（对应 what/how/why 层次） | p37 |
| DDD 三原则 | 聚焦 core domain 与 domain logic；以模型支撑复杂设计；技术与领域专家创造性协作 | p38 |
| 数据技术趋势 | NoSQL/polyglot persistence；eventual consistency；event sourcing；分析取智慧 | p38 |
| 好消费的数据方案 | Creating Easy-to-Consume Data Solution | p39 |

### 3.8 Use-Case Realization → MVC → API（L5 p40–p49）

| 要点 | 原文/OCR | 页 |
|---|---|---|
| 节标题 | "**From User Case to MVC Analysis**, from subsystem interface to API design"（注意原文拼写 User Case） | p40 |
| 映射链 | Use-Case Model → Design Model：Use Case → **Use-Case Realization**；Sequence Diagrams / Communication Diagrams + Class Diagrams | p41 |
| **五步法（原文编号）** | 1. **Identify participating objects** 2. **Allocate responsibilities** among objects 3. **Model messages** between objects 4. **Describe processing** resulting from messages 5. **Model associated class relationships** | p42 |
| 子系统交互封装 | Encapsulating Subsystem Interactions（UML ports / «subsystem» / «block»） | p43 |
| Facade | 并行子系统开发；示例同时给 **C4 component diagram** 与 **UML class diagram** 两种表达 | p44 |
| API-led | 三步：①API design and documentation ②build client & server **against the API documentation** ③test implementation **against the specification** → 合称 **Document-driven Development** | p45 |
| API 定义 | "a software-to-software interface that **defines the contract** ... over a network **without user interaction**"；API 类型；API Value Chain；"review the API design: work backward by reviewing the **user journey map**" | p46–p47 |
| 平台即产品 | API-Based Architecture / Platform as a Product | p48–p49 |

→ 【推断·高价值】L5 把 **MVC** 只放在节标题（p40），没有展开 MVC 三部分；与之最接近的展开内容在 L4 p67–p70 的 **boundary / control / entity** 分析类三件套。若 Part II 要写"MVC 分层"，建议以 boundary/control/entity → MVC 的映射呈现，并注明这是 RUP 分析类到设计层的映射，而非讲义原话。

### 3.9 设计原则（L5 p50–p55）

| 内容 | 原文/OCR | 页 |
|---|---|---|
| 节标题 | "On Design Principles — **Clean Architecture, and Simple Design**" | p50 |
| GoF 23 模式 | 按 Behavioral / Creational / Structural 三栏列全；其中 Factory Method、Abstract Factory、Singleton、Command、Strategy、Adapter 带勾选标记 | p51 |
| GRASP | 可见 5 个：**Information Expert / Creator / Controller / Low Coupling / High Cohesion**；同页讨论题："Where is better? Why or why not? Who is in charge? How to Reduce? When to separate?" | p52 |
| SOLID | 五原则各有正反例（SRP：一个改变理由；OCP；LSP：Ostrich 抛异常反例；ISP：胖接口拆 Workable/Eatable/Sleepable；DIP：BusinessLogic ← IDatabase ← Database） | p53 |
| 微服务模式语言 | microservices.io 模式语言（聚合、分解、数据、部署、横切关注点） | p54 |
| 云设计模式 | Cloud Design "Patterns" | p55 |

> 注意：节标题写 Clean Architecture，但 L5 正文并未展开 Clean Architecture 的同心圆分层；【推断】其内容预期落在 GoF+GRASP+SOLID+Simple Design 的"依赖方向"讨论上。若 Part II 要打 Clean Architecture 牌，需自行展开并说明与本项目的关系（端口适配器 p33 是更安全的同源依据）。

### 3.10 Agentic（L5 p57–p59，Part II 的「专属关注点」讲义出处）

**p57「Modeling」the Agent —— 四段式 LLM Agent 工作流与架构【OCR】**

| 段 | 内容 |
|---|---|
| 1. Perception & Input | 用户输入、Prompt Assembly、Context Management、环境观测 |
| 2. LLM "Brain"（Core Reasoning Engine） | Reasoning & Planning、**Tool Selection** |
| 3. Action & Execution | **Tool Executor**、API Calls、Web/API、Databases、Search、**Sandbox / Code Execution** |
| 4. Output & Feedback Loop | Response to User、Feedback & Learning Loop |
| 记忆 | **Short-Term / Long-Term / Vector DB / Knowledge Base** |

**p58 Agentic Systems: Emerging Principles & Patterns【OCR】**

- 五个新兴模式：① **ReAct**（Reason+Act loop）② **Hierarchical Planning**（子目标分解）③ **Memory-Augmented**（Vector DB）④ **Multi-Agent Collaboration** ⑤ **Tool-Using & API Integration**
- 五个设计原则（Governance & Reliability）：① **Goal-Oriented Modularity** ② **Human-in-the-Loop Oversight** ③ **Observability & Tracing** ④ **Safety & Alignment Constraints** ⑤ **Graceful Degradation & Fallbacks**

**p59 Discussion: What's More?【原文】**

| 维度 | 原文 |
|---|---|
| Business | "Design for Changes, Not Just For Now" |
| Team | "**Architecture is a Team Sport, and the Team Now Includes Agents**" |
| Technology | "Adopt Fast, Abstract Wisely" |
| 方法律 | "**Always Ask Why, Who, When, Where, What, and What If. Before Ever Asking How.**" |
| 阅读 | `arxiv.org/html/2601.01743v1`（Agentic Systems: Emerging Principle & Patterns）；`martinfowler.com/articles/harness-engineering.html` |

→ 【推断】p59 的六个疑问词是绝好的**ADR 自检清单**（每个决策都问 why/who/when/where/what/what-if），也是答辩被追问的模板；建议直接写进决策日志模板。

---

## 4. Lecture 4「OOAD, UP and UML」与 Part II 的分工

> 81 页，绝大多数为图片页；index 见 p2【OCR】。

### 4.1 讲义结构（L4 p2 Index【OCR】）

Object-Oriented Style of Design and Programming → OO Analysis and Design → Unified Process → UML Overview → UML Structure → **Describe Software Architecture with the "4+1" views** → Common Usage of UML（a typical workflow）→ More Examples → OO Modeling in Practice。

### 4.2 UP：阶段与学科（L4 p8【原文】）

| 维度 | 内容 |
|---|---|
| 迭代/增量 | iterative、incremental；Iteration 定义："A distinct sequence of activities with a baselined plan and evaluation criteria resulting in a release" |
| 四阶段 | **Inception / Elaboration / Construction / Transition** |
| 五学科 | **Requirements / Analysis / Design / Implementation / Test** |

→ 【推断】Part II 对应 Elaboration 阶段的 **Design 学科**；Part I 是 Inception+Elaboration 的 Requirements。作业要求"从 SRS 出发精化需求"正是 UP 里 Analysis→Design 的自然回流。

### 4.3 四个关键判断（Part II 可直接引用）

| 判断 | 原文 | 页 |
|---|---|---|
| 架构用 4+1 视图描述 | Logical（分析师/设计者，结构）/ Implementation（程序员，软件管理）/ **Use-Case View**（终端用户，功能）/ Process（系统集成者，性能、可扩展、吞吐）/ Deployment（系统工程，拓扑、交付、安装、通信） | p19【OCR】 |
| 分析与设计不是上下水道 | "Analysis and Design Are **Not** Top-Down or Bottom-Up"；Use Cases "define a middle level"；两侧产出 Subsystems / Analysis Classes / Design Classes | p21【OCR】 |
| 分析模型 vs 设计模型 | 分析=conceptual model，不含存储/创建/操纵（**PIM**）；设计=反映对象将如何在数据库与软件中组织（**PSM**） | p45【OCR】 |
| 分析类三件套 | «boundary»（环境相关）/ «entity»（业务域模型，环境无关，关键抽象）/ «control»（用例行为协调者，**用例相关、环境无关**） | p67–p70【OCR】 |

### 4.4 UML 图型分工（Part II 选图依据）

| UML 图 | 讲义要点 | 位置 | Part II 用途 |
|---|---|---|---|
| Use Case Diagram | 描述系统"做什么"不描述"怎么做"；actor / event / use case | p23【原文】 | 复用 Part I，不必重画 |
| Class Diagram | Class/Aggregation/Attribute/Operation/Generalization；composition vs aggregation 语义；可见性、{readOnly}、/derived、abstract、leaf、guarded、异常 | p26–p28, p59【原文/OCR】 | No.3 类图（关键抽象+职责+属性） |
| Sequence Diagram | Object / Message / Lifeline；编号层级 1, 1.1；create 消息；ref / opt / loop；多态消息 | p33, p36–p41【原文】 | No.3 交互图（核心） |
| Communication Diagram | 结构化表达对象协作，可带条件消息 | p38, p50–p51【原文】 | 备选，图多时优先时序图 |
| State Machine | Unassigned→Assigned→Full→Committed 等，含 guard `[numStudents=10]` 与 do/ 活动 | p42【原文】 | 押金核算状态、工单状态可加分 |
| Component / Package / Layer / Subsystem | «layer» Business Services / Middleware、«subsystem»、nested/cross-circle notation | p43, p52–p55【原文/OCR】 | No.2 逻辑架构的 UML 侧 |
| Deployment / Artifact / Node | Artifact=物理文件；Node=物理机器 | p44【原文】 | No.2 部署架构 |
| Composite Structure / Port | provided/required 接口；service/behavior/**relay** port；assembly vs delegation connector | p73–p79【原文/OCR】 | agent 与工具/外部系统边界的精确表达（高价值） |

### 4.5 结构化程度的层级（L4 p75【OCR】）

Top Level → 定义系统分层；Block Level → 定义子系统；Mid Level → 定义消息路由基础设施与控制对象实例化；Low Level → 定义执行"productive work"的叶类。

→ 【推断】这四层正好对应 Part II "整体结构一致 + 关键部分深挖" 的深度分配策略：Top/Block 全覆盖，Mid/Low 只对 2–3 个关键用例给到叶类。

---

## 5. Lecture A「A Glimpse of Building an Agent」+ Lecture 1：agentic 设计期望

### 5.1 Lecture A（10 页，与 agent 设计直接相关）

| 要点 | 原文 | 页（约） |
|---|---|---|
| 三条建 agent 的路径 | Old Way（跟教程）/ AI-Native Way（AI-Human teaming，NL 表达 simple design）/ **More Powerful Agentic Way**（更强自主、更好人机协作、**让 agent 设计 agent**、在真实世界工作） | p2 |
| 定位 | "**Fit the Agent to the Environment**"；"Have your Agent Work" | p3–p4 |
| 三条告诫 | ① No free lunch ② **Keep your API key out of code, logs, and prompts** ③ Don't burn tokens you don't need ④ Don't leave your local system unprotected | p5 |
| 四步设计动作 | Visualizing → Exploring → **Knowing** → Refining the Design | p6–p9 |
| **9 组挑战问题**（实测最像 Part II/III 评分提问清单） | ① 规格 vs 聊天记录谁是真相；spec 如何可测 ② Agent = **Model + Harness**；哪些行为来自 tool、哪些来自 instruction ③ 上下文工程：什么值得留在窗口、何时 compact、just-in-time 还是全量 ④ 职责分离：单 agent 还是 specialized subagents；各自看到什么；谁拥有共享 state ⑤ 编排：pipeline / supervisor / swarm；串行还是并行 fan-out；协调开销 ⑥ 验证：planner/generator/evaluator 是否同一 agent；"done" 的门禁是什么；测试能否替代人的判断 ⑦ 失败恢复：如何自知失败；retry/rollback/escalate；哪些 state 跨失败存活 ⑧ 成本与 token：谁盯预算；哪步用强模型 ⑨ 安全与权限：能碰什么；审批/沙箱在哪；tool call 出错的影响半径 | p10 |
| 结语 | "**Wins by doing less…**"（简洁是设计哲学）；参考 mini-swe-agent、Pi | p10 |

### 5.2 Lecture 1 里与 agentic 设计相关的原文

| 要点 | 原文/OCR | 页 |
|---|---|---|
| 课程定位 | "Agentic Systems will also be explored, both as **how we build software** and as **what we build**" | p4 |
| 大纲 | 第 7 讲 = **Designing AI Agent Architecture**；第 9 讲 = Design Refinement and Validation with Agentic Development；第 10 讲 = Testing and QA for Agentic Systems | p5–p6 |
| ReAct 拐点 | ReAct（ICLR 2023）把"think"与"act"合成每步交替的自纠正循环；arXiv:2210.03629 | p49【原文】 |
| Claude Code | Agentic Loop；参考 arXiv:2604.14228《Dive into Claude Code》 | p50【原文】 |
| 新兴风格 | Agent Interaction Models、The Agent Router pattern | p51【OCR】 |
| **AI 不能替代什么** | Domain understanding / **Architectural judgment** / Knowing when to stop modeling / Stakeholder negotiation / The question behind the model | p38【原文】 |
| 学习方式 | "Learning Agentic System in the Agentic Way"（bryanyzhu/agentic-ai-system-course） | p8【原文】 |
| Harness 阅读 | Böckeler《Harness Engineering for Coding Agent Users》(martinfowler.com)；OpenAI《Harness Engineering》；Anthropic《Effective Harnesses for Long-Running Agents》 | p53 Further Reading【原文】 |

→ 【推断】"AI 不能替代 Architectural judgment / 知道何时停止建模"这两条，是老师对"AI 生成的设计文档"的直接态度：可以 AI 生成，但必须人做判断、且要能证明判断发生了。

---

## 6. agentic 部分课程到底期待什么（Part II 必写清单）

把 5 处原文（A2 p1、A2 p3、L5 p57、L5 p58、L A p10）合并去重后，**Part II 的 agentic 专属关注点应至少覆盖 9 项**：

| # | 关注点 | 原文出处 | 本项目的落点建议（沿 SRS v2.0） |
|---|---|---|---|
| 1 | **Agent roles**（角色分解） | A2 p1 | 合同审查 agent / 存证 agent / 押金核算 agent / 文书生成 agent 的角色边界 |
| 2 | **Tool interfaces**（工具接口边界） | A2 p1 + A2 p3 "tool use boundaries" | 8 个白名单工具 + 输入输出契约 + 幂等/超时 |
| 3 | **Memory and state**（记忆与状态） | A2 p1；L5 p57 短/长期记忆+向量库 | 案件状态机 + 证据链版本 + 会话上下文边界 |
| 4 | **Orchestration**（编排） | A2 p1；L5 p36 choreography vs orchestration；L5 p58 Hierarchical Planning / Multi-Agent | 建议显式选一个：planner-executor 或 supervisor；并给"为什么不是 swarm" |
| 5 | **Guardrails**（护栏） | A2 p1；L5 p58 Safety & Alignment / Graceful Degradation | 输出过滤、法律意见禁令、防提示注入（合同文本视为不可信数据） |
| 6 | **Planner / executor 分离** | A2 p3 "planner and executor separation" | 规划步骤与执行步骤的职责、失败如何回传 |
| 7 | **Human oversight**（人在回路） | A2 p3；L5 p58 HITL Oversight | 交接阈值（>¥5,000、诉讼/仲裁、低置信高风险） |
| 8 | **Appropriate levels of autonomy** | A2 p3 | A0–A3 自主等级表 + 动作映射 + 对外动作需确认 |
| 9 | **Observability & tracing / 可测规格** | L5 p58 Observability & Tracing；L A p10 "What makes a spec testable" | 每次 agent 运行可追溯：规则版本、模型版本、置信度、审计日志 |

**课程明显不期待的**（【推断】，来自 L5 p59 "Adopt Fast, Abstract Wisely" 与 L A "Wins by doing less"）：
- 堆 agent 数量、堆框架、堆 buzzword（ReAct/RAG/Multi-Agent 全上）；
- 把"用了 GPT/Claude/DeepSeek"当设计决策；
- 只描述 agent 能干什么、不说它**不能**干什么、越界怎么办。

---

## 7. 评分机制推断（明确标注为推断）

> 官方只给了 9 项交付物 + 4 条 encouraged practices + 8 条 §A notes，**没有公布 rubric**。下表是从原文反复出现的措辞反推的权重倾向，不是官方分值。

| 推断维度 | 推断权重 | 依据（原文措辞频次/位置） | 失分风险 |
|---|---|---|---|
| 架构三视角 + 系统级图（含叙述） | 高 | A2 §A 8 条必答项占最大篇幅 | 只有图没有 narrative；只写逻辑架构 |
| 关键决策的替代方案与理由（ADR/决策日志） | 高 | "justify not only what you choose, but why" 全篇强调；独立交付项 | 只写"我们选了 X"没有"没选 Y 因为 Z" |
| 设计模型（类图职责 + 关键用例实现） | 高 | A2 §B；L5 p41–42 五步 | 类图是数据表倒推；无职责、无协作 |
| 变化与反思（Summary + Updated Req change log） | 中高 | 3 处要求"what changed and why" | 只改需求不记录；或改了不解释 |
| agentic 专属关注点 | 中高 | A2 p1 + p3 + L5 p57–58 | 泛泛谈"用了 LLM" |
| 质量属性 ↔ 架构的对应 | 中 | A2 §A "how the architecture addresses them" | 抄 NFR 表 |
| Open issues → Part III 验证计划 | 中 | A2 p2 + §4 "Design for validation" | 写成风险登记册 |
| UI/UX 原型与用户流程 | 中 | A2 No.5 | 只放截图无流程 |
| Annotated references 200–300 词/条 | 中（易漏） | A2 No.8 明确字数 | 沿用 Part I 的 30–60 词 |
| AI tools reflection 6 行 | 中低（必得） | A2 No.7；Part I 同样要求 | 空泛、不诚实、成本写"免费" |
| 团队贡献 | 低（必得） | A2 No.9 | 只写分工不写决策贡献 |
| 展示（6 分钟、全员、幻灯提前） | 中 | A2 p2 表格 | 超时、有人缺席、现场上传 |

【团队自制】参照：`SRS/archive/previous/review/rubric.md` 对 Part I 设 D1–D6（内容完整性 30 / 建模质量 25 / NFR 与 agentic 深度 20 / 战略与路线图 10 / 呈现与一致性 10 / AI 反思 5），并设 6 条降档红线（R-A 编造数据、R-B 法律结论、R-C 硬性缺失、R-D 不可提交、R-E 占位符、R-F 反馈造假）。**这套维度对 Part II 需重排**（战略/路线图在 Part II 不存在；应替换为"架构决策与 ADR""设计与需求可追溯"），但红线思路建议沿用（尤其 R-A/R-B/R-E）。

---

## 8. Part I 的评价口径 → Part II 必须修正什么

### 8.1 Part I 的原文要求（Assignment 1，用于对照口径）

| 项 | 原文 | 页 |
|---|---|---|
| 队伍 | "Each team (no more than 4 students)"；"a **non-trivial** software system"；"The goal is good system-design practice, not a specific technology" | A1 p1 |
| 权重 | Part I 30% = Ideate 15% + Requirements 15%（【OCR】L1 p7） | A1 p1 |
| AI 政策 | "Use of AI tools is encouraged. **Every submitted report must include an AI Tools Reflection**"，6 行：Tool chain / Cost / Pros-cons / Verification / Enhancement / Artifacts | A1 p2 |
| SRS 11 章 | 目录 / Introduction 400–800 words / 战略 SWOT-TOWS+BG+initiatives / Roadmap / 用例与业务流程建模 / Glossary ≥10 / 补充规约（NFR）/ UI mockups ≥4 屏 / References（≥1 书 或 ≥2 文，每条 30–60 words）/ 团队贡献 / AI 反思 | A1 p3 |
| agentic 内容要求（Part I） | 用例建模要"show what it can act on: its inputs/tools and any point where it hands off to a human"；NFR 要加 Accuracy（错误率+检查方法）、Latency and cost（响应时间+单次成本）、Autonomy（无人监督 vs 需确认）、Privacy（可访问/送第三方） | A1 p3 |
| 记法态度 | "Choose whatever notation (UML, BPMN, or other) serves clarity. **Precision and communication matter more than notation compliance.**" | A1 p3 |

→ 【推断·重要】Part I 的 agentic 四专项（accuracy / latency&cost / autonomy / privacy）**在 Part II 没有被重复要求**，但 Part III 会用 agentic development 做 PoC 验证；若 Part II 的 Open Issues 与验证计划能直接挂接这四专项，是最省力的连贯性证明。

### 8.2 老师的 3 点反馈（BRIEF §4，团队转述）→ Part II 的行动

| 反馈（Part I） | Part II 必须做到 | 依据 |
|---|---|---|
| 缺独立建模文件 | 继续「正文 + 独立《建模文件》」双件提交（Part I 用 v2.0 的 22 图做出了修正，Part II 应延续这个形态） | 【推断】来自 BRIEF §4 与 `STATUS.md` 第 6 行 |
| 内容太多难读 | Design Summary **~500 words**；正文"concise, focusing on clarity, rationale, and design quality" | A2 p1–p2【原文】 |
| 前后不一致（尤其转人工口径） | 数字/术语/口径全文零漂移；Part II 新增"架构决策"后，**旧 NFR 数字与新的架构假设必须对齐** | A2 p1 "note what changed and why"；【推断】 |

---

## 9. 最容易被忽略、但课程明确要求的东西（12 条）

| # | 要求 | 原文依据 | 为什么容易漏 |
|---|---|---|---|
| 1 | Design Summary **约 500 words** | A2 p2 No.1 | 团队习惯性写 3000 字总结 |
| 2 | Annotated References **每条 200–300 词** | A2 p2 No.8 | Part I 是 30–60 词，直接复用会全部不合格 |
| 3 | 技术架构要写 **alternatives considered** | A2 p2 §A | 只列"我们用了 X" |
| 4 | 系统级图必须 **accompanied by a narrative** | A2 p2 §A | 交裸图 |
| 5 | 质量属性要写 **how the architecture addresses them** | A2 p2 §A | 抄 NFR 列表 |
| 6 | 决策要 **decision log 或 ADR**（二选一但必须有） | A2 p2 §A | 散落在正文叙述里 |
| 7 | Open Issues 要指向 **Part III 的 PoC/原型验证** | A2 p2 No.6 + §4 | 写成风险登记册 |
| 8 | Design Models 要 **model use case realizations**（模型实现关键用例，不是画全系统类图） | A2 p3 §B | 画一张巨型领域类图交差 |
| 9 | **agent roles / tool interfaces / memory and state / orchestration / guardrails** 五类全要 | A2 p1 | 只写"多智能体协作" |
| 10 | **planner and executor separation + tool use boundaries + human oversight + autonomy levels** | A2 p3 §4 | 在 §4「Encouraged」里，容易被当成"可选加分" |
| 11 | 展示 **6 分钟、全员在场、幻灯上课前上传** | A2 p2 | 截止日被记住，展示细节被忘 |
| 12 | Updated Requirements 要 **change log（改了什么、为什么）** | A2 p2 No.4 | 直接复用 Part I 需求原文说"未变" |

补充（【推断】但风险很实）：`course/lectures/A Glimpse of Bulding an Agent.pdf` 的 9 组挑战问题，极可能变成答辩追问或 Part III 的评分项；Part II 若对"spec 可测性 / harness 边界 / context 预算 / 失败恢复 / token 成本 / 权限影响半径"有半页纸的回答，性价比极高。

---

## 10. 十条可执行建议（每条附讲义依据）

| # | 建议 | 依据 |
|---|---|---|
| 1 | **先写"问题与约束"半页**（租客维权场景的 4 个硬约束：不提供法律意见 / 低频高敏 / 金额门槛 / 移动端），再谈架构 | 【原文】A2 p1 "Good design begins with understanding the problem"；【OCR】L5 p3 "Start with the Problem, not the solution pattern" |
| 2 | **用 Architecture 0 五视图做覆盖检查表**，只对 subsystems/component、distribution、deployment 三视图画图，concurrency/dependability 用一段文字说明 | 【OCR】L5 p24 五视图 |
| 3 | **架构决策用 p17 五类分组**（Structure / Cross-Functional / Dependencies / Interfaces / Construction），只记 8–12 条，每条按 p18 的 Context / Options / Decision / Status 写 | 【OCR】L5 p17–p18；【原文】A2 p3 "does not decide everything upfront" |
| 4 | **每条 ADR 用 p59 六问自检**（Why / Who / When / Where / What / What-if）——这正好是 Six 问不到 How 的顺序 | 【原文】L5 p59 |
| 5 | **选风格时把 N-Tier / 端口适配器 / Web-Queue-Worker 三选一做对比表**，理由挂到质量属性（迟延、可维护、成本） | 【OCR】L5 p30–p34；【原文】A2 p2 "alternatives considered" |
| 6 | **用 Use-Case Realization 五步写 2–3 个关键用例**（合同审查、退租核算、争议材料），给对象-职责-消息-处理-类关系，而不是全量类图 | 【原文】A2 p3 §B；【OCR】L5 p42 五步 |
| 7 | **用 L4 的 boundary/control/entity 三件套做 UI↔领域↔编排的分层**，再映射到 MVC，避免"MVC"只出现在标题 | 【OCR】L4 p67–p70；【OCR】L5 p40 节标题 |
| 8 | **agent 侧写 9 项清单（§6）**，并显式给出 planner/executor 分离与 guardrail 的失败处理（降级、拒答、转人工） | 【原文】A2 p1/p3；【OCR】L5 p57–p58 |
| 9 | **Open Issues 表格化：决策 → 为何不确定 → Part III 用什么 PoC 验证 → 成功判据** | 【原文】A2 p2 No.6 + §4 "Design for validation" |
| 10 | **一致性靠机器兜底**：复用 `tools/check_srs.py` 思路做 Part II 自检（章节齐、图号连续、字数区间、数字口径、术语一致），并在提交前跑一遍 | 【推断】来自 Part I 反馈"前后不一致"与 `STATUS.md` 的机检实践 |

---

## 11. 事实 / 推断 / 待核实 分界表

| 判断 | 类型 | 依据 |
|---|---|---|
| Part II 占课程总评 30%，总评 = 3×30% + 10% 出勤 | 【OCR】事实 | L1 p7 |
| 九项交付物与 §A/§B 笔记内容 | 【原文】事实 | Assignment_2 p1–p3 |
| 展示 6 分钟、全员、幻灯提前上传、终稿 2026-11-20 19:00 | 【原文】事实 | Assignment_2 p2 |
| 架构 ≈ 难改的决策；设计 ≈ 框架内的组件结构 | 【原文】事实 | L5 p10 |
| Architecture 0 五视图、C4 四层、p42 五步、p58 五模式五原则 | 【OCR】高可信事实 | L5 p24/p25/p42/p58 |
| "评分维度与权重"具体数字 | **【推断】** 官方未公布 | 见 §7 |
| C4 Deployment 视图可用 | **【推断】** 标准 C4 补充视图，L5 只展示 Landscape/Dynamic | L5 p26–p28 |
| MVC 三部分在本课=boundary/control/entity 的映射 | **【推断】** L5 只在标题提 MVC | L5 p40；L4 p67–p70 |
| Clean Architecture 是本课重点 | **【推断·存疑】** 仅出现在 L5 p50 节标题，正文未展开 | L5 p50 |
| 第 7 讲「Designing AI Agent Architecture」讲义存在但不在仓库 | **【待核实】** L1 p5 列出，`course/lectures/` 目录无此文件 | L1 p5 vs `ls course/lectures/` |
| `rubric.md` / `compliance-checklist.md` 是官方 rubric | **否——【团队自制】** | 两文件头部自述 |
| 本课程 Part II 是否会重罚"AI 生成痕迹" | **【待核实】** 原文只说 AI 使用鼓励 + 要求反思 | A1 p2；A2 No.7 |

---

## 12. 给 Lead 的三条排期/风险提示

1. **仓库根目录已经放了 `System Analysis & Design Assignment_2.pdf`（3 页，2026-11-09 14:25 更新）**——BRIEF §2 的 9 项交付物与它完全一致，无需再从二手转述推进；引用时请统一以该 PDF 页为官方出处。
2. **展示可能就在本周**：作业原文只给"Week 9 or Week 10"，BRIEF 判断本周即 Week 9。6 分钟 + 全员在场 + 幻灯须课前上传，是三条可一票扣分的行政项，建议今天就上 Canvas 确认排期。
3. **两类"隐含评分项"值得优先投入**（ROI 最高）：① 每条关键决策都有"没选什么、为什么"（L5 p10 "Why is more important than how" + A2 §A alternatives）；② agentic 9 项清单补齐 planner/executor、guardrails、autonomy（A2 p1/p3 五处原文合并）。这两处是"课程语言"密度最高的地方，也是竞品队伍最容易写成泛泛而谈的地方。
