> **归档（2026-11-13）**：这是 Part II 设计阶段的原始方案与排期（2026-11-09），保留作决策依据，不再作为操作入口。
> 文中 `lecture/` 已移至 `course/lectures/`；UI 备选 v1/v2 已删除，当前 UI 入口见 [`DESIGN/ui/README.md`](../../DESIGN/ui/README.md)。

# Part II（Design）阶段方案与执行建议

> **版本** v1.1 · 2026-11-09 · 依据：`System Analysis & Design Assignment_2.pdf`（Part II: Design，30%）+ SRS v2.0 + 课程讲义 1/4/5/A + Part I 反馈 + 本轮四路并行调研
> **用途**：团队对齐「要做什么 / 怎么做 / 谁做 / 何时交」。本文件是内部作战方案，不是提交稿；提交稿建议另建 `DESIGN/src/`，与 `SRS/` 同构。
> **一句话**：Part II 考的是**设计决策质量**，不是文档体量。我们已有 Part I 的高密度资产，重点是把「需求视角的图」升级为「架构与实现视角的图」+「决策记录」，并且比 Part I 更短、更一致。
>
> **当前执行入口**：需要团队拍板的事项见 [DECISIONS.md](../../DESIGN/DECISIONS.md)；产物进度见 [status.md](../../DESIGN/status.md)；事实底座见 [_shared/design-canon.md](../../DESIGN/_shared/design-canon.md)；展示材料见 [slides/](../../DESIGN/slides/README.md)。

---

## 0. 一页结论（先看这页）

| 维度 | 结论 |
|---|---|
| **任务本质** | 把 Part I 的需求转成能指导 Part III 实现的**设计**：三视角架构（逻辑/部署/技术）+ 关键决策理由（ADR/决策日志）+ 关键用例的设计实现（类图/顺序图/状态机）+ 需求精化与变更日志 + UI/UX 流程 + 留给 Part III 验证的开放问题 |
| **评分重心** | ① 架构三视角 + 至少一张系统级图**且配叙述**；② 每条关键决策都有「没选什么、为什么」；③ 关键用例如何被对象协作实现；④ 变化与反思（Summary + change log）；⑤ agentic 五类专项（角色/工具接口/记忆状态/编排/护栏）+ planner-executor 分离、工具边界、人在回路、自主等级 |
| **我们的优势** | SRS v2.0 已有：48 条 EARS 需求、16 个用例（5 个详细规格）、7 类 NFR 的**量化数字**、7 屏原型、22 张需求建模图、一套 canon 口径、可复现构建工具链。Part II 约 60–70% 可「重新定级 + 重构」而非从零写 |
| **最大缺口** | Part I 的图基本是**需求视角**。Part II 必交而目前没有的：C4 容器/组件图、部署图、出域数据流图、类图、关键用例顺序图、状态机、ADR、质量属性场景、需求变更日志、开放问题→Part III 验证矩阵、200–300 词/条的注释参考文献 |
| **推荐方向（一句话）** | **模块化单体 + 六边形端口适配器 + 异步队列管线**；agent 做成「**确定性、有界、可审计**」的编排器；**规则裁决 + LLM 抽取/解释**的三段式；把**出域网关（唯一收口）**与**证据链不可变**做成架构卖点，而不是功能描述 |
| **技术定版（本轮调研结论）** | 编排 = **自研确定性状态机 + 工具注册表 + 预算守卫**（LangGraph 仅 Plan B，切换阈值 3 人日）；文档 = **PP-StructureV3 主 + Docling 备**，统一 `clause_id/page/bbox` 契约；出域 = **Egress Builder 单收口 + 反向白名单 + LiteLLM**；证据 = **SHA-256 + 哈希链审计 + governance 对象锁 + TSA 接口**（不用 compliance 模式）；部署 = **单机 Docker Compose** |
| **时间判断** | 作业只写「Week 9 或 Week 10 展示」，按 SRS 路线图 W1=09-14，**今天（11/09 周一）就是 Week 9 第一天**，展示可能就在本周。今天必修上 Canvas 确认排期；**11/10 冻结关键决策**；11/18 机检 + 定稿；**11/19 上传，不要等 11/20 19:00** |
| **最大风险** | ① 展示在本周而按「下周」排期；② 又写成 70 页（老师上次就批「太多难读」）；③ 数字/术语/自主等级口径漂移；④ 架构过度设计（微服务/k8s/多 agent/重度 RAG），Part III 三个月做不出来；⑤ **RPO/可用性承诺与单机+¥300 预算冲突**，必须主动降级并写进 ADR/Open Issues |

**今天就要做的 5 件事**：确认 Canvas 展示时间 → 建 `DESIGN/` 骨架与 `design-canon.md` → 冻结 14 条 ADR 选题（含 RPO 降级）→ 按 §9 分工认领 → 定下「主设计文档 + 独立设计模型文件」的交付形态。

---

## 1. Assignment 2 到底要求什么

### 1.1 硬性事实（行政项，最容易一票扣分）

| 项 | 要求 | 出处 |
|---|---|---|
| 权重 | Part II = 30%；总评 = 3×30% + 出勤 10% | A2 p1；L1 p7 |
| 展示 | 课堂 Week 9 或 Week 10，**6 分钟/队，全员必须到场**；幻灯**在上课前**上传 Canvas | A2 p2 |
| 展示计分方式 | 30% = 中期设计展示（All Teams）+ 最终设计交付 | L1 p7 |
| 终稿 | Canvas **2026-11-20 19:00**（Week 10 末），含全部设计工件 | A2 p2 |
| 起点 | 从 Part I 的 SRS **和收到的反馈**出发；设计暴露的缺口允许改需求，但**必须记录改了什么、为什么** | A2 p2 |
| 心态 | 不是「把需求翻译成组件」，而是设计者/架构师：问题驱动、评估备选、讲清 trade-off | A2 p1 |

### 1.2 九项交付物（逐项 + 我们的现状判断）

| # | 交付物 | 原文要点 | 我们现状 | 判断 |
|---|---|---|---|---|
| 1 | **Design Summary**（约 500 words） | Part I 以来的进展、变了什么为什么、当前状态 | 无 | **新写**，硬字数（中文建议 800–900 字等效信息量） |
| 2 | **Architecture and Key Decisions** | 逻辑/部署/技术三视角 + 决策理由 + 质量属性 + 架构风险 + ≥1 张系统级图（配叙述）+ agentic 专项 | 只有图 5-1 上下文图与图 5-4 泳道图；无部署、无组件、无 ADR | **主战场**，约 60% 新写 |
| 3 | **Design Models** | 领域/结构/交互模型；类图（关键抽象+职责+属性）；顺序/协作图实现重要用例 | 无类图；仅 M-12 一张 agent 交接时序草图 | **新写**：4 张类图切片 + 4 张顺序图 + 3 张状态机 |
| 4 | **Updated Requirements** | Part I 需求精化 + **change log** | 无 | **新写**：13 条精化/变更，每条给设计依据与追溯 |
| 5 | **UI and UX Design** | 关键交互的界面原型 + 用户流程 | 7 屏 HTML/PNG 原型 + 设计系统（质量高） | **复用 + 补 3 屏 + 4 条流程** |
| 6 | **Open Issues and Risks** | 未决问题、设计不确定性、**留给 Part III 原型/PoC 验证的决策** | SRS 有零散风险表述，无结构化登记 | **新写**：14 条，每条「决策→为何不确定→PoC 怎么验→成功判据」 |
| 7 | **AI Tools Reflection** | 使用、贡献、局限、批判性评估 | SRS 第 11 章已有六项范式 | **扩写**，加纠错实例 |
| 8 | **Annotated References**（每条 200–300 words） | 文献及其**对设计选择的影响** | SRS 6 条、每条 30–60 词 | **重写**，字数放大 4–10 倍，最易漏 |
| 9 | **Team member contributions** | 每人在分析/建模/设计/决策中的贡献 | SRS 第 10 章已有基线（36/33/31） | **扩写**为设计决策贡献 |

### 1.3 §A 架构部分的 8 个必答项（漏一项就丢一块分）

| # | 必答项 | 落到我们的哪个产物 |
|---|---|---|
| 1 | 逻辑架构：主要子系统/组件、职责、关系 | C4 L2 容器图 + L3 组件图（合同审查管线） |
| 2 | 部署架构：运行环境、部署节点、组件分布 | 部署图 + 环境说明（dev/CI/pilot 单节点） |
| 3 | 技术架构：语言/框架/平台/服务/**模型**，含 **alternatives considered** | 技术选型表（每行写备选与理由）+ LLM 选型 ADR |
| 4 | 关键决策：备选与理由，记入 **decision log 或 ADR** | 14 条 ADR（§5） |
| 5 | 质量属性：优先级 + **架构如何满足**（不是抄 NFR） | 质量属性场景表 + 「战术→组件」映射（§3.11） |
| 6 | 架构风险 + 缓解策略 | 架构风险表（成对写出） |
| 7 | 至少一张系统级架构图 + **叙述** | C4 L1/L2 + 出域数据流图，每图 150–250 字叙述 |
| 8 | agentic 系统专属关注点 | 独立 3.6 节（9 项全覆盖） |

### 1.4 §B 设计模型要求（课程对「建模」的真实口味）

- 原文：**model use case realizations where appropriate**；类图给「关键抽象、职责、重要属性」；顺序/协作图要**实现重要用例**；记法自由。
- 讲义给了现成方法（L5 p42 五步）：**① 找出参与对象 → ② 分配职责 → ③ 建模消息 → ④ 描述消息引发的处理 → ⑤ 建模类关系**。
- 结论：**不要交一张巨型领域类图**。正确姿势是「整体结构一致（限界上下文 + 容器）+ 对 2–3 个关键用例深挖到对象协作」——对应讲义 L4 p75「Top/Block 全覆盖，Mid/Low 只对关键用例给到叶类」。

### 1.5 四条 Encouraged Practices ≈ 评分锚点

| 原文 | 我们要交付的证据 |
|---|---|
| **Reflection**：重新审视 Part I 的假设与需求，说明改了什么为什么 | §1.2 交付物 1 + 4；再附一页「课堂反馈 → 终稿修改」记录 |
| **Continuous architecting**：架构随理解演进 | ADR 的 Status 字段（proposed/accepted/superseded）+ 1 条被推翻的早期决策 |
| **Design thinking**：当底层假设可疑时重构问题 | 至少写一次「重定义」：如「不是法律问答机器人，而是证据流水线」 |
| **Design for validation**：标出 PoC 可验证的关键决策 | 交付物 6：每个开放问题绑定 Part III 验证方法 |
| **Agentic patterns**：planner/executor 分离、工具边界、人在回路、自主等级 | 3.6 节逐项对应 |

### 1.6 课程口味（来自讲义，直接决定怎么写才顺眼）

1. **「Start with the Problem, not the solution pattern」**（L5 副标题重复 3 次）→ 开篇先写问题与约束，再给架构。
2. **架构 ≈ 事后很难改的决策**；设计 ≈ 框架内组件怎么结构/交互（L5 p10）→ 正文区分「架构决策」与「设计细节」。
3. **「Why is more important than how」**（L5 p10）→ 每个关键选择都要有 alternatives。
4. **「An agile solution architect does not decide everything upfront」**（A2 p3）、**delay decisions until absolutely necessary**（L5 p14）→ 明确写出「本阶段不决定、留给 Part III」的清单，是加分项。
5. **Architecture 0 五视图**（L5 p24）→ 做覆盖检查表，不必五张全画（见 §3.3）。
6. **决策五类**（Structure / Cross-Functional / Dependencies / Interfaces / Construction，L5 p17）→ ADR 分组骨架。
7. **ADR 自检六问**：Why / Who / When / Where / What / What-if（L5 p59）→ 每条 ADR 末尾自问一遍。
8. **「Wins by doing less」**、**「Adopt Fast, Abstract Wisely」**（L A p10）→ 不堆 buzzword；组件越少越好，每个组件要说清「不做它会怎样」。
9. **AI 不能替代 architectural judgment**（L1 p38）→ AI 反思要写人做的判断，不只写工具链。

### 1.7 十二个最容易被忽略但明确要求的点（提交前逐条打勾）

1. Design Summary 约 500 words（不是 3000 字）；2. Annotated References **每条 200–300 词**；3. 技术架构必须写 alternatives considered；4. 系统级图必须配 narrative；5. 质量属性要写「架构如何满足」；6. 必须有 decision log/ADR；7. Open Issues 必须指向 Part III PoC；8. Design Models 要 model use case realizations（不是全量类图）；9. agentic 五类专项全覆盖；10. planner/executor、tool boundaries、human oversight、autonomy levels 全写；11. 展示 6 分钟、全员到场、幻灯提前上传；12. Updated Requirements 必须有 change log。

---

## 2. 现状：我们手里有什么、缺什么

### 2.1 Part I 已交付（可直接继承）

| 资产 | 数量/规模 | 位置 |
|---|---|---|
| SRS v2.0 | 74 页、17 图（表格口径：源文约 44 个内容表；README 写「48 表」属偏差）；11 章 + 附录 A/B | `SRS/LeaseGuard-SRS-v2.0.pdf/.docx` |
| 需求基线 | 16 UC（5 个详细规格）；48 条 EARS FR（A–H 八类）；**34 条 NFR**；13 条授权记录（A-JR）；表 5-5 追溯矩阵 | `SRS/src/appendices/`、`SRS/src/sections/07-supplementary-spec.md` |
| NFR 数字 | 性能/准确率/成本/可用性/可靠性/安全/隐私/可维护性，全部量化 | `SRS/src/sections/07-supplementary-spec.md` 表 7-1~7-8 |
| 需求建模 | 22 图：上下文 1、用例 **3**、活动 7、时序 1、定位/甘特/旅程各 1、原型 7——**设计结构图为 0** | `SRS/models/`（含 PlantUML 源；MODELLING.md 写「用例图 4 张」是笔误） |
| UI 原型 | 7 屏 HTML/CSS/PNG + 完整 monochrome 设计系统 | `SRS/mockups/`（`DESIGN.md`） |
| 事实底座 | canon：身份/范围/用例/指标/术语/A0–A3 口径/编号与图号分配 | `SRS/_shared/v2-canon.md` |
| 构建工具链 | Markdown→DOCX→PDF（图片/目录/横排表/页眉）、PlantUML/HTML 渲染、结构自检、打包 | `tools/` |
| 评审机制 | v1.1 不一致清单 74 项、v2.0 审计、check_srs PASS 14/0/0 | `SRS/review/` |
| **隐藏资产 1：准容器架构图** | IDEA v2 第 3 页已有容器级技术架构（网关/编排器/四工具服务/数据层/外部系统/私有部署边界） | `IDEA/v2/page3.svg`、`IDEA/v2/idea-brief-v2.md` §5 |
| **隐藏资产 2：归档附录 C–H（1,027 行）** | 数据字典 **21 实体（含 PK/FK）**、业务规则、风险登记册 R-01~R-13、变更日志/未决项、画像与旅程 | `SRS/archive/previous/` |

### 2.2 可直接复用 vs 需要改造 vs 必须新建

| 现有资产 | Part II 用途 | 改造点 | 工作量 |
|---|---|---|---|
| 图 5-1 系统上下文 | C4 **L1** | 补外部系统节点（LLM 供应商、TSA、短信网关、官方通道），标注数据流向与出域边界 | S |
| 图 5-4 agent 工具/交接泳道 | **动态视图** / 编排说明 | 重绘，补护栏层与预算守卫 | S–M |
| M-12 agent 交接时序 | 顺序图素材（UC-11） | 提升为设计级顺序图（对象用组件/类命名，含 guard 条件） | M |
| 图 5-5~5-8 活动图 | 需求流程 | **保留在需求侧**，设计侧改为顺序图/状态机，不重复画 | — |
| 7 屏原型 | **历史基线（D3 后不再复用）** | 已改为 UI 重设计工作流（`DESIGN/ui/`）：3 方向评估 → 选向 → 全量新屏；Part I 七屏仅作反例 | M |
| 48 条 FR / 16 UC / NFR 表 | 追溯基线、change log 依据、QAS 素材 | 不改编号，只做精化与新增编号 | S |
| 设计系统 `DESIGN.md` | UI/UX 设计规范 | 直接引用，补「A1 确认组件」「低置信/降级态」「空/错/载态」模式 | S |
| canon | 设计期一致性底座 | 新建 `DESIGN/_shared/design-canon.md`，从 SRS canon **继承数字**，新增设计 ID 体系 | S |
| 构建工具链 | 文档/图/PDF/打包 | 复用 `md2docx.py`（几乎不改）、`render_puml.sh`/`render_html.sh`/`render_svg_pdf.sh`/`polish_docx.py`；`build_fallback.py` 与 `check_srs.py` 只能当模板，需新建 `build_design.py`/`check_design.py` | M |
| **IDEA v2 第 3 页容器架构** | C4-L2 容器图底稿 | 重绘为 C4、补组件责任/接口/部署边界/替代方案；**不能整页截图当架构图** | M |
| **归档 C 数据字典（21 实体）** | 类图/领域模型种子 | 按 v2.0 canon 重基：删旧编号/旧术语/旧交接口径，补聚合与职责 | M |
| **归档 E/H（风险登记册、变更日志、未决项）** | Open Issues 与 Updated Requirements 素材 | 只取语义，ID 全部重映射；禁止带 BR-xx/附录 C–H 旧编号 | S |

| Part II 必须新建 | 数量 | 说明 |
|---|---|---|
| C4 L2 容器图 + L3 组件图 + 部署图 | 3–4 张 | 架构三视角的骨架 |
| **出域数据流图（Egress DFD）** | 1 张 | 最能体现隐私设计功力；配「唯一收口 + 反向白名单」 |
| 类图 | 4 张切片（案件与存证 / 审查与规则 / 核算与材料 / 自治交接与平台） | 不画成一张全量图 |
| 顺序图（用例实现） | 4 张 | 审查主线、退租核算、争议材料与交接、规则发布回归 |
| 状态机 | 3 张 | Case、HandoverTask、RuleVersion（DisputePacket 用「无 Submitted 状态」自证 A3 禁用） |
| 工具接口契约（8 工具） | 1 张表 | 输入/输出 schema、副作用类、等级、幂等、超时/降级 |
| **条款定位契约表** | 1 张表 | `clause_id/text/page/bbox/reading_order/engine_version/ocr_conf` |
| ADR | 14 条 | 每条半页 |
| 质量属性场景（QAS） | 10 条精选 | 刺激→制品→响应→度量 + 战术 |
| 架构风险 + 开放问题 | 各 8–14 条 | 与 Part III 验证矩阵绑定 |
| 需求变更日志 | 13 条 | 每条「改了什么/为什么/影响/追溯」 |
| 用户流程 | 4 条 | 审查、存证、核算、争议+交接 |
| Annotated References | 10 条 ×200–300 词 | 重写，不沿用 Part I |

---

## 3. 建议方向（核心）

### 3.1 架构风格：三选一，选「模块化单体 + 六边形 + Web-Queue-Worker」

| 候选 | 优点 | 缺点（对本项目） | 结论 |
|---|---|---|---|
| **A. 经典 N-Tier 单体** | 最简单、团队最熟、部署一个容器 | 业务逻辑与基础设施耦合；OCR/LLM/TSA 等外部适配无法隔离，隐私边界难以证明 | 作为「六边形」的内核基础，但不够 |
| **B. 模块化单体 + 六边形（Ports & Adapters）+ 异步 Worker** ✅ | 业务核心（案件/规则/核算/交接）与基础设施（OCR、LLM、存储、通知、TSA）解耦；出域网关天然成为唯一边界；单节点可部署、3 人可维护、Part III 可增量替换；限界上下文模块边界清晰 | 需要自律维持模块边界；无水平扩展（试点 30 人不必要） | **推荐** |
| **C. 微服务 / 事件驱动 CQRS / k8s** | 「看起来先进」 | 3 人 × 10 h/周根本运维不起；分布式事务与最终一致性会把「证据链一致性」变成难题；课程明确反对堆技术 | 明确写进 ADR 的「被拒绝备选」 |

**推荐表述（写进 ADR-01）**：架构风格 = **模块化单体**，内部采用**六边形/端口适配器**组织业务核心与基础设施，异步重活（OCR、LLM、哈希、通知）通过 **Web-Queue-Worker** 模式交由 Celery Worker 执行；部署为单节点 Docker Compose。理由：满足 D1 准确率门禁（规则引擎可测试、可回归）、D2 隐私出域（唯一出网边界）、D4 证据链（单体事务保证审计与业务同库同事务）、D5 成本（无分布式基础设施）；拒绝微服务的理由是团队规模、运维成本与一致性风险，不是「不够高级」。

### 3.2 逻辑架构：8 个限界上下文 + 4 层

**限界上下文（模块边界，对应 8 个顶层模块）**

| 上下文 | 职责 | 核心对象 | 对应 UC |
|---|---|---|---|
| ① 账户与授权 Identity & Consent | 登录、角色、同意、自主策略、数据导出/删除 | Account、RoleAssignment、Consent、AutonomyPolicy、DeletionRequest | UC-01、13、14 |
| ② 案件与合同 Case & Contract | 案件生命周期、合同上传/解析结果、条款与字段 | Case、Contract、ContractPage、Clause、StructuredField | UC-02、03、04 |
| ③ 审查与规则 Review & Rules | 规则引擎、风险卡、缺失条款、修订函 | RiskCard、MissingTerm、RevisionLetter、RuleLibrary、RuleVersion | UC-03、04、05、15 |
| ④ 存证 Evidence | 核验清单、哈希/时间戳、缺口、存证包 | HandoverChecklist、EvidencePack、EvidenceItem、EvidenceGap | UC-06、07 |
| ⑤ 核算 Deposit | 押金与可扣项、房东主张、三列对照 | DepositReconciliation、LandlordClaim、DeductionItem | UC-08、09 |
| ⑥ 争议材料与交接 Dispute & Handoff | 材料包、时效日历、交接任务 | DisputePacket、DeadlineCalendar、HandoverTask | UC-10、11、12、16 |
| ⑦ Agent 编排 Orchestration | 计划模板、工具注册、预算、护栏、降级 | TaskRun、PlanStep、ToolInvocation、BudgetMeter、GuardrailEvent | 横切（四段） |
| ⑧ 平台横切 Platform | 审计、通知、成本、出域网关、评测与发布 | AuditEvent、Notification、CostRecord、EgressRecord、RegressionReport | 横切 + UC-15 |

**分层（六边形内部）**：Interface Adapters（REST/SSE、Web UI 契约）→ Application（用例编排/事务边界/确认令牌）→ Domain（聚合/领域服务/不变量）→ Infrastructure（PostgreSQL、对象存储、PaddleOCR、LLM 适配器、Redis/Celery、TSA、短信邮件）。**依赖方向永远向内**。

**编排层的关键约束（写进 ADR-02）**：Orchestrator 是「薄编排器 + 硬契约」——流程是**代码**不是提示词；Step 实现不感知编排器（便于将来换 LangGraph）；工具只能经 Tool Registry 调用；预算与授权是独立守卫。

### 3.3 C4 视图规划（画什么、每张图讲什么故事）

| 视图 | 内容 | 讲的故事（narrative 要点） | 复用 |
|---|---|---|---|
| **C4-L1 系统上下文** | 租客、法律顾问、运营/管理员；外部：LLM 供应商、短信/邮件网关、可信时间戳（MVP 模拟）、12315/调解/法院（只接收材料） | 系统是四段闭环的「证据流水线」；所有对外动作以租客确认为界；官方通道只接收不代提交 | 改造图 5-1 |
| **C4-L2 容器** | Web SPA、API 服务、编排 Worker、OCR 服务、出域网关、PostgreSQL、对象存储、Redis、规则库 Git、评测/发布流水线、管理端 | 为什么是这些容器：隐私边界（出域网关独立）、异步（worker）、可测试（OCR 本地）、可替换（LLM 在网关后） | 新建 |
| **C4-L3 组件（合同审查管线）** | Orchestrator、Step/Tool Registry、GuardrailChain（6 层）、BudgetMeter、ContextAssembler、ToolInvocationLedger、HandoffTriggerEvaluator、FallbackRouter、各工具适配器 | 一个案件从上传到风险清单，谁在什么时候被调用、步数/钱怎么被卡住、失败怎么降级或转人工 | 新建 |
| **C4 动态视图** | 一次合同审查的时序（组件级） | 与 L3 配合，讲师最想看「agent 跑起来是什么样」 | 改造图 5-4 |
| **EGR-01 出域数据流图（DFD）** | 原件→本地 OCR→PII 代名化→反向白名单→Egress Builder→LiteLLM→回填；阻断路径→Handoff | 「原件不出域」如何被**架构强制**；唯一出网收口可被抓包证明 | 新建（**高价值**） |
| **DEP-01 部署图** | 单节点 VM + Docker Compose：Caddy/Nginx、web 静态、api、worker、ocr、egress-gateway、postgres、redis、minio；CI；备份；网络策略 | 部署边界 = 隐私边界；egress-gateway 是唯一允许外联的容器；成本与可靠性如何被权衡 | 新建 |

**Architecture 0 五视图覆盖检查（答辩可讲）**：子系统/组件 = C4-L2/L3；并发与资源 = Worker 队列、OCR 限流、预算熔断；分布 = 出域网关与外部系统边界；可靠性 = 审计/哈希链/备份/RPO 降级；部署 = DEP-01。**4+1 视图映射**：Logical=C4-L2/L3+CLS；Process=SEQ/Dynamic；Development=组件/包；Physical=DEP-01；Use-case=UC+SEQ。

### 3.4 领域模型：以 Case 为聚合根，4 张类图切片

- **聚合根 12 个**：Case、Contract、RiskCard、RevisionLetter、EvidencePack、HandoverChecklist、DepositReconciliation、DisputePacket、HandoverTask、RuleLibrary/RuleVersion、Account、DeletionRequest。
- **关键不变量 16 条**（INV-01~16）：如「案件结果只依赖生成时冻结的 ruleVersion」「缺依据不得输出改法」「原件永不出域」「A3 执行次数 0 且无入口」「四阈值命中 100% 自动建单」。
- **4 张类图切片**：① 案件与存证链；② 审查与规则；③ 核算与争议材料；④ 自治、交接与平台。每张 8–15 个类，标职责（类注释）+ 关键属性 + 关系（组合/聚合/依赖），**不要**画 getter/setter。
- **值对象刻意化**：Money（分+舍入口径）、Confidence、ClauseLocator（page+bbox+quote）、LegalBasisRef、Hash256、TimestampAttestation、CaseSnapshot、ThresholdSet、RuleSetSelector、TokenBudget/StepBudget。
- **条款定位契约（技术定版，进类图/数据契约）**：`clause_id / text / page / bbox / reading_order / engine / engine_version / ocr_conf`——上层 8 步只认这个契约，换 OCR 引擎不改业务；也是「定位错误归因」的依据。
- **3 张状态机**：Case（Draft→…→Closed→Deleting→Deleted）、HandoverTask（Created→Notified→Accepted→InReview→Returned→AwaitingAdoption→Adopted/Rejected + Withdrawn/Escalated/Failed）、RuleVersion（Draft→Validated→RegressionPassed→Gray→Released→RolledBack）。**Bonus**：DisputePacket 状态机里**根本不存在 Submitted 状态**——「A3 永久禁用」最省力的架构级证明。

### 3.5 交互模型：4 个用例实现（顺序图）

| 顺序图 | 参与对象（设计级） | 重点表达 |
|---|---|---|
| SEQ-01 合同审查（UC-02/03/04） | 租客→Web→API→CaseApp→Orchestrator→GuardrailChain→ToolRegistry→(ocr_extract/clause_extract/rule_match)→RuleEngine→RiskCardComposer→DB/对象存储 | 幂等建案、分阶段进度、预算计量、低置信降级、条号校验、出域网关 |
| SEQ-02 退租核算（UC-08/09） | 租客→API→DepositApp→Orchestrator→clause_extract/rule_match/deposit_calc→证据包引用→对照表→确认 | 缺依据/缺证据的分支展示；结果 A0，确认后入材料 |
| SEQ-03 争议材料与人工交接（UC-10/11） | 租客→API→DisputeApp→doc_generate→human_handoff→HandoffService→通知→顾问（外部参与者）→意见回填→租客采纳 | A2 自动建单、撤回窗口、48h 升级、对外动作 A1、无提交路径 |
| SEQ-04 规则发布与回归（UC-15） | 运营→管理端→RuleReleaseApp→RegressionRunner→EvalGate→灰度→管理员审批→发布/回滚 | 门禁判定、灰度、回滚 ≤30 min、旧案件版本冻结、LLM-as-judge 边界 |

每张顺序图配 5 步用例实现说明（参与对象 → 职责 → 消息 → 处理 → 类关系），直接对齐讲义 L5 p42 五步法；也正好是交付物 3 的验收口径。

### 3.6 Agentic 专项设计（必须逐项回答的 9 件事）

| # | 关注点 | 我们的答案（建议） |
|---|---|---|
| 1 | **Agent 角色** | 不搞「多智能体社会」。四段各一个**管线配置**（审查/存证/核算/文书），共用同一 Orchestrator 内核；法律顾问是**人**不是 agent；「角色」= 计划模板 + 可用工具子集 + 输出契约 |
| 2 | **工具接口** | 8 个白名单工具的统一 Tool Port：`{name, version, inputSchema, outputSchema, sideEffectClass(READ/INTERNAL_WRITE/EXTERNAL/IRREVERSIBLE), autonomyLevel, idempotencyKey, timeout, retry, onFailure}`。分三类：本地确定性计算（ocr/hash/rule_match/deposit_calc）、LLM 生成（clause_extract/doc_generate）、工作流副作用（notice_send/human_handoff）。模型**不能**直接访问 DB/FS/网络 |
| 3 | **记忆与状态** | 无跨案件长期记忆；**MVP 不做向量检索**（规则库已结构化、可穷举，RAG 引入不可控与成本，写进 ADR）：权威状态在 PostgreSQL/对象存储，Orchestrator 只持有引用+摘要；工作记忆=案件范围内的抽取结果/命中列表/预算余量，经 ContextAssembler 按 token 预算装配 |
| 4 | **编排** | **自研确定性状态机**（薄编排器 + Step Registry + Tool Registry + Budget Guard + Autonomy Gate + Checkpoint Store），流程是代码；**有限动态分支**只用于「低置信/缺字段/缺口」；硬上限 8 步、60k token。LangGraph 仅 Plan B（若跨请求恢复+人工挂起自研 >3 人日则切换），切换点收敛在 Orchestrator 内部 |
| 5 | **护栏** | 6 层 GuardrailChain：输入守卫（注入检测/文件校验）→ 授权守卫（ActionClass→A0–A3，A3 无路径）→ 工具守卫（白名单+schema+幂等）→ 预算守卫（步数/token/单次费用/月度）→ 出域守卫（反向白名单+脱敏失败阻断+供应商零留存）→ 输出守卫（条号存在性、无法律结论、无承诺、免责声明注入、schema 校验）。每层给「触发后行为」 |
| 6 | **Planner/Executor 分离** | Planner（模板选择+补充分支）与 Executor（工具调用+结果校验）分离；Executor 失败回传结构化错误码，Planner 决定重试/降级/交接；审计记录两者的每次决策 |
| 7 | **人在回路** | 四阈值（>¥5,000、诉讼/仲裁、用户主动、低置信+高风险）任一命中 → **A2 自动建单**并通知；48h 接单/超时升级；接单前可撤回；顾问意见回填后由租客 A1 采纳；对外动作永远 A1 |
| 8 | **自主等级** | A0–A3 全表入正文，A3 永久禁用且**无 API/无 UI/无状态**；每条动作映射到等级；UI 有专门屏幕展示自主边界（已有 07 屏） |
| 9 | **可观测性与可追溯** | `TaskRun` 与 `ToolInvocation` 是一等对象（步骤、输入摘要、输出摘要、耗时、token、费用、guardrail 事件）；六类事件写不可篡改审计；**trace 与 audit 是两条独立链路**（trace 只给开发者，不承载 PII、不能当合规证据）；任何输出可还原「规则版本 + 模型/提示词版本 + 确认人/时间」 |

**可以直接借用的课程语言**（答辩/文档都用得上）：planner-executor separation、tool use boundaries、human-in-the-loop oversight、appropriate autonomy levels、graceful degradation & fallbacks、observability & tracing；以及「agent = model + harness」的 harness 边界论证。

### 3.7 技术架构选型表（每行都要有「备选 + 为什么」）

| 层 | 选择（定版） | 备选（写进文档） | 决策理由 | ADR |
|---|---|---|---|---|
| 架构风格 | 模块化单体 + 六边形 + WQW | N-Tier 单体 / 微服务 / Serverless | 单节点可运维、边界可证明、Part III 可实现 | ADR-01 |
| Agent 编排 | **自研确定性状态机 + 工具注册表 + 预算守卫**（Celery 只做任务执行） | LangGraph（Plan B，3 人日阈值）/ Temporal（过度）/ Dify（逻辑出 Git）/ OpenAI Agents SDK（内循环撞 8 步上限） | 控制力、可测试性（每步可 pytest）、零锁定、可审计台账 | ADR-02 |
| 决策分工 | **三段式：LLM 抽取 → 规则裁决 → LLM 解释**；条号只读规则库+存在性校验 | 全 LLM / 全规则 / 混合（我们） | recall 只能靠规则可穷举+可归因；precision 靠规则收紧；条号生成彻底移除 | ADR-03 |
| 文档处理 | **PaddleOCR PP-StructureV3 主 + Docling 快路径/降级备**；统一 `clause_id/page/bbox/reading_order/engine_version/ocr_conf` 契约 | 云 OCR / MinerU / unstructured | 原件不出域；中文扫描件/印章；换引擎不改业务 | ADR-04 |
| 后端 | Python 3.12 + FastAPI | Django / Node/NestJS | SRS 已承诺；异步与 OCR/LLM 生态 | — |
| 前端 | React + TypeScript（SPA） | SSR/Next.js、端内 H5 多页 | 已有 7 屏原型与设计系统；移动优先；可离线演示 | — |
| 数据 | PostgreSQL + 加密对象存储（MinIO/S3） | 单库单桶 / NoSQL | 事务与审计同库；对象存储放原件与导出件 | ADR-05/13 |
| 异步 | Redis + Celery（分段队列 + 幂等键 + SSE/轮询进度） | Temporal / 自研队列 / 事件驱动 outbox | 3 人可运维；长任务可重试；进度可观测 | ADR-10 |
| 规则 | 声明式 YAML DSL + Git + semver + 只读快照 | Drools / JSONLogic / CEL / 纯 LLM | 可 diff、可评审、可回归、可审计；非工程师可读；**禁止规则里写任意代码** | ADR-03/07 |
| LLM 供应商 | **LiteLLM 网关**（统一端点、per-key 预算、逐请求成本）+ 能力表 + 路由 + 熔断（零留存/不训练/境内） | 单供应商硬编码 / 自建模型 | 可替换、可降级、可合规；成本记录直接满足 NFR-A-07 | ADR-05（合并） |
| 出域 | **Egress Builder 单收口**：Presidio+自建中文 recognizer 代名化 → **反向字段白名单** → LiteLLM；失败即阻断+自动 Handoff | 应用内直接调用 / 黑名单删除 | 唯一出网收口可被抓包证明；白名单优于黑名单 | ADR-05 |
| 证据/审计 | SHA-256（原始字节）+ 哈希链审计日志 + **governance 对象锁**（**不用 compliance**）+ 导出校验工具 | 普通表 / 仅日志 / 第三方公证 | compliance 模式连 root 都不能删，会撞删除义务；治理模式 + legal hold 可审计例外 | ADR-06 |
| 时间戳 | `TimestampProvider` 接口；MVP 本地 mock，生产接 RFC 3161 TSA | 仅模拟 / 直接公证 | 不锁死供应商；文书/UI 不得宣称法律效力 | ADR-06 |
| 权限 | RBAC 四角色 + 案件级 ACL + 管理端 MFA；执行点在应用服务层 | 仅 RBAC / ABAC / 网关单点 | 顾问只看被指派案件；越权 100% 拒绝并审计 | ADR-08 |
| 检索 | **MVP 不做向量检索** | RAG 法条库 / 纯关键词 | 规则库已结构化且可读；RAG 引入不可控与成本，留 Open Issue | ADR-14 |
| 评测 | pytest + 自研条款级 eval runner；**LLM-as-judge 只判解释质量，不判 recall/precision** | 纯 LLM judge / 纯人工 | judge 本身有推断误差，违反「条款级逐条比对」口径 | ADR-07 |
| 可观测 | **OTel 为唯一标准**；Langfuse 自托管可选；trace 与 audit 分离 | 仅日志 / SaaS | 调试与合规解耦；SaaS 有出域风险 | ADR-12 |
| 部署 | Docker Compose 单节点（2C4G 起，推荐 u2a 档）+ WAL 归档 + 对象存储快照 | 托管 RDS/OSS / k8s / Serverless | 3 人可维护；成本可控；可靠性显式降级（见 3.7.2） | ADR-11 |

#### 3.7.1 架构假设（正文必须显式写出，否则设计不收敛）

1. 试点为**单节点私有部署**，用户规模 ≈30 名 beta 租客；不假设多租户 SaaS。
2. 规则库由**人工维护**（PO + 运营），不假设自动从法规抓取。
3. LLM 供应商提供**零留存/不用于训练/境内处理**契约能力（签约时固定 region，境内处理不是默认项）；不满足则降级为规则结果。
4. OCR 为**本地 CPU 部署**（PaddleOCR），不依赖云 OCR。
5. 时间戳 MVP 为**模拟**，不具法律效力；正式版替换为第三方 TSA。
6. 标注回归集由**合成合同**支撑首版（≥300 份）；真实合同仅 30 份且需知情同意。
7. 单城市（上海）规则库；多城市为 Out of Scope（数据模型预留 `city/effectiveDate`）。
8. **扫描件/原生 PDF 为主要输入质量；手机拍照件（透视/阴影/反光）是最大质量风险**，首期明确不覆盖手写批注。
9. **「本地 OCR」= 私有部署服务器上的本地进程，不是手机端**（SRS 措辞有歧义，ADR-04 明确；影响部署图与隐私边界）。
10. **现有 7 屏原型是桌面评审稿**；移动端方案在 Part II 给出响应式规则，或显式声明 Part III 补齐（CHG-10 写清）。

#### 3.7.2 成本与可靠性现实校验（本轮调研的「扎心」结论，必须主动写进 ADR/Open Issues）

| 事项 | 测算 | 结论 |
|---|---|---|
| LLM 单次审查成本 | 按 60k token、输入:输出≈7:3、同类境内模型实价估算 ≈ **¥0.07–0.15/次**（DeepSeek V4.1 Flash 价目待核） | 相对 ¥0.60 上限有 **4–8 倍余量**；LLM 不是成本瓶颈 |
| 基础设施 | 2C4G 经济型 ≈¥48/月，u2a ≈¥131/月；+存储/带宽/备份/LLM ≈ **¥120–330/月** | ¥300 **可行但无余量**；任何多机/GPU/托管 k8s 都会击穿预算 |
| OCR 耗时 | PP-StructureV3 版面检测 0.63 s/页 + 矫正/OCR，单页约 0.8–1.5 s；20 页约 40–80 s | 单页 P95 ≤3 s 可满足；**2C 跑满载并发会拖垮 P95，必须 OCR 独立进程 + 队列限流** |
| 可靠性冲突 | SRS 承诺 99.5% 可用性 + RPO 15 min，但单机 Compose + 每日快照的真实 RPO ≈24 h | **冲突必须显式降级**（见 CHG-13 / OI-11），这是严谨而非遗漏 |
| 处置建议 | ① 试点期 RPO 降级为 1 h（15 min WAL 归档 + 每小时对象存储增量）；② 存证/审计类数据放对象存储多副本，业务库可重建；③ 99.5% 改为「试点期尽力而为，R1.0 按预算恢复」 | 选 ①+③（+部分 ②），写进 ADR-11 与 Open Issues |

> **答辩必备一句**：我们主动暴露并量化了「预算 vs 可靠性」的冲突，给出三种处置并选择显式降级——这比十个「我们会做好监控」更能证明设计成熟度。

### 3.8 部署架构（画图 + 三条叙述）

- **环境**：dev（本机 compose）→ CI（构建/测试/评测）→ pilot（单节点云主机，30 名 beta 租客）。不设计多租户 SaaS。
- **节点**：反向代理（TLS）→ web 静态 → api（FastAPI）→ worker（Celery，按队列分：ocr/llm/doc/notify）→ redis / postgres / minio → **egress-gateway（唯一外联）** → LLM/TSA/SMS。**网络策略**只允许 egress-gateway 出网。
- **叙述重点**：① 出域网关是唯一出网容器，`tcpdump + 网络策略`即可验证「原件不出域」；② 备份与降级 RPO（15 min WAL + 每小时对象快照 → 试点 RPO 1 h），RTO 4 h 靠 compose 重启脚本；③ 成本（单节点 + LLM ¥150 上限，推荐档 ≈¥330 略超 → 极简档 ¥180–230）与扩容路径（先垂直扩，后拆 worker）。

### 3.9 UI/UX：设计收口（LeaseLine 已定稿）

> 2026-11-13 更新：「LeaseLine 租途线路」已定稿，10 屏全量 + 5 张移动样张；本节 11-09 提出的「新增 3 屏」已由 08 失败与降级、09 人工交接、10 顾问线框落地。视觉规格与实现证据见 `05-uiux.md` §5.9，原型见 `ui/leaseline/index.html`。

- **复用**：01 上传与解析进度、02 风险清单、03 风险卡、04 入住存证、05 押金核算、06 争议材料、07 自主边界与数据设置（设计系统直接沿用，移动优先、单色、风险不靠颜色）。
- **新增（建议 3 屏）**：① **失败与降级态**（OCR/LLM 失败、排队、重试、部分结果提示）；② **人工交接状态**（自动建单通知、48h 倒计时、撤回、顾问意见回填与采纳）；③ **法律顾问工作台线框**（若 UC-16 纳入 MVP UI；否则明确标注 out of scope + 用交接链路流程图替代）。
- **用户流程（4 条）**：审查（上传→进度→清单→卡片→修订函）、存证（清单→拍摄→哈希→缺口→封包）、核算（押金条款→房东主张→对照→确认）、争议+交接（材料组装→确认→导出→（阈值）自动交接→意见采纳→自行提交）。flow/泳道图，**图下配步骤说明**。
- **交互规范要点**：每屏固定免责声明；A1 确认组件（显式勾选+审计埋点）；低置信/缺依据的视觉降级；空/错/载三态；375 px 无横向滚动；WCAG 2.2 AA（对比度/键盘焦点/200% 缩放）；07 屏补充**出域台账可视**（UC-14：用户可看到哪些字段出过域）。
- **响应式与口径**：七屏为 1600×1000 定宽、无 viewport/JS；Part II 必须二者择一——① 给出 375 px 移动布局规则 + 2–3 屏移动线框；② 显式声明「桌面评审稿，移动端 Part III 实现」并记入 CHG-10。另：07 屏的 UC 映射在 SRS 表 8-1、MODELLING、8.8 正文三处不一致，引用前先统一。
- **交付物形态**：7+3 屏 PNG/HTML + 流程 SVG/PNG + 一页交互规范，**不要**把 50 页设计系统塞进正文（放附录或引用 SRS `DESIGN.md`）。

### 3.10 需求精化（Updated Requirements）候选变更日志

> 原则：只记录**设计暴露的**缺口/冲突，13 条为限；每条「改了什么 / 为什么（设计证据）/ 影响 / 追溯」。不改编号体系，新增用 `FR-xx-nn`/`NFR-xx-nn`。

| ID | 类型 | 变更（建议） | 为什么（设计暴露） | 追溯 |
|---|---|---|---|---|
| CHG-01 | 新增 FR | 审查任务分阶段进度事件与失败恢复（重试/续跑/部分结果） | 异步管线与 P95 180 s 决定必须有进度与恢复语义 | UC-02、NFR-P-01/P-04 |
| CHG-02 | 精化 FR | 明确幂等键与并发口径（userId+fileSha256+ruleVersion+段类型），重复提交不重复建案/计费 | 排队与重复提交在设计中成为一等问题 | FR-AG-08、NFR-R-04 |
| CHG-03 | 精化 NFR | 明确「8 步」「60k token」「¥1.50/案件」的计量口径（是否含 handoff、重试是否计步、输入+输出、四段范围） | 预算守卫的实现依赖唯一口径 | NFR-A-06/A-07 |
| CHG-04 | 新增/精化 | 保留与删除优先级表：用户删除 > 3 年保留；争议保留例外需确认；审计去标识化保留 ≥1 年；**存证哈希与原文分离处置**（哈希/时间戳保留、原文删/墓碑化） | 三种时限并存；WORM 会撞删除义务 | NFR-PR-03、FR-AC-04 |
| CHG-05 | 新增 FR | 出域网关为唯一外联出口；**反向字段白名单**；脱敏失败即阻断并写审计；出域台账用户可见 | 隐私从「承诺」变为「可验证的架构边界」 | NFR-PR-01/02、表 7-7、UC-14 |
| CHG-06 | 精化 NFR | 明确「旧案件结果只依赖生成时 ruleVersion」，新版本不得改写历史；输出带版本水印 | 规则灰度/回滚设计暴露版本一致性问题 | NFR-M-02、FR-RL-05 |
| CHG-07 | 新增 FR | 时间戳抽象：MVP 本地模拟 + Provider 接口；UI/文书不得宣称法律效力 | 证据链设计暴露「模拟时间戳」的表述风险 | FR-EV-02、S06 |
| CHG-08 | 精化用例 | UC-11 前置改为「存在进行中案件且快照可脱敏」；队列不可用改列异常流；补 48h 升级/撤回窗口 | 前置与异常流互斥，状态机无法实现 | UC-11、NFR-A-10 |
| CHG-09 | 新增 NFR | 评测报告必须绑定「代码/规则/数据集」三版本并留档；退化样例可复现；LLM-as-judge 不参与 recall/precision | 门禁服务化与可审计性的前提 | NFR-M-02、FR-RL-03 |
| CHG-10 | 补 UI 范围 | 新增「失败与降级态」「人工交接状态」两屏；UC-16 顾问工作台明确 MVP 范围为线框/后台 | UI/UX 设计暴露状态缺失 | UC-11/16、交付物 5 |
| CHG-11 | 修正验收 | 修正 Q-07「3 s」双语义（首屏进度 vs 清单渲染）与 Q-08「单份合同验 F1」的不可执行表述 | 设计评审暴露验收标准不可测 | UC-02/03、表 7-8 |
| CHG-12 | 新增约束 | 低置信阈值、灰度比例、费用区间（交接告知）改为**配置项**，不写死数字 | 设计中这些值需可标定、可审计 | NFR-A-05、UC-11 |
| CHG-13 | 精化 NFR | **试点期可靠性指标显式降级**：RPO 15 min→1 h、可用性 99.5%→试点尽力而为（R1.0 按预算恢复）；并写明降级理由与恢复条件 | 单机 Compose + ¥300 预算与 99.5%/15 min 不可兼得（成本-可靠性冲突） | NFR-R-01/02、ADR-11、OI-11 |

> **技术口径澄清（不算需求变更，写进设计说明）**：SRS 技术栈写「PaddleOCR（PP-Structure）」，设计阶段明确为 **PP-StructureV3**；SRS 未定义接口协议与部署拓扑，本阶段补齐（这是 SRS 2.1 明示的边界）。另有 4 项待核（>¥5,000 边界、8 步/60k 计数口径、真实脱敏合同获取、法律条号原文核验）作为 Open Issue 而非改需求。

### 3.11 质量属性场景（QAS，正文放 10 条精选）

格式：**刺激源 → 刺激 → 制品 → 响应 → 度量**；每条再写「架构战术」（哪个组件/模式满足它）。

| ID | 属性 | 场景（摘要） | 架构战术 |
|---|---|---|---|
| QAS-01 | 性能 | 租客上传 20 页合同 → 端到端出风险清单 | 异步分段管线、OCR 独立进程限流、进度事件、P95 ≤180 s |
| QAS-02 | 准确率 | 发布新规则/模型 → 标注回归集门禁 | 规则引擎确定性裁决 + LLM 仅抽取/解释 + 回归门禁 + 置信度传播；recall ≥95/90、precision ≥85 |
| QAS-03 | 隐私 | 审查需要调用 LLM → 原件/原件文本出域 | Egress Builder 单收口 + 反向字段白名单 + 代名化 + 脱敏失败阻断 + 出域台账；原件出域 0 |
| QAS-04 | 安全 | 合同文本含注入指令 / 请求 A3 动作 | 输入守卫忽略指令、工具白名单、ActionClass 守卫、A3 无路径；注入用例 0 越权 |
| QAS-05 | 可靠性 | OCR/LLM 超时、队列积压、单节点故障 | 重试+降级（仅规则结果并标注）+ 自动交接/排队提示；RPO 1 h / RTO 4 h（试点降级口径） |
| QAS-06 | 证据完整性 | 导出前存证项被篡改 | 哈希链 + governance 对象锁 + 导出校验，校验失败阻断并告警；100% 校验率 |
| QAS-07 | 人在回路 | 争议金额 ¥6,200 → 触发阈值 | AutonomyGate 判定 A2 自动建单 + 立即通知 + 48h SLA + 撤回窗口；100% 自动创建 |
| QAS-08 | 可维护性 | 运营改规则 → 发布/回滚 | 规则即配置：Git+semver+回归门禁+灰度+案件冻结快照；回滚 ≤30 min |
| QAS-09 | 成本 | 单次审查 / 月度累计 | 模型路由 + token 预算 + 同指纹缓存 + 熔断降级；≤¥0.60/次、≤¥300/月（实测 ¥0.07–0.15） |
| QAS-10 | 可追溯 | 审计抽查任意风险卡 | TaskRun/ToolInvocation 台账 + 三版本水印 + 六类事件审计 ≥1 年；trace 与 audit 分离 |

### 3.12 架构风险与开放问题（→ 交付物 6 + Part III 验证矩阵）

**架构风险（成对写缓解）**：① 单节点单点故障（缓解：RPO 1 h 降级 + 备份演练 + 迁移路径）；② 模块化单体边界靠自律（模块间只经接口 + 依赖方向检查）；③ LLM 供应商不可用/涨价（适配层+路由+规则兜底）；④ 手机拍照件 OCR 质量（拍照引导+UVDoc 矫正+低置信转人工；首页/押金页优先）；⑤ 出域网关成瓶颈（批处理+缓存+队列限流）；⑥ 规则库覆盖不足导致 recall 不达标（回归集驱动补规则+范围冻结预案）；⑦ **证据不可变与删除权冲突**（哈希留/原文删 + legal hold + 删除优先级）；⑧ 条款定位错误（bbox 高亮 + engine_version 归因 + 人工修正回环）；⑨ 三版本治理复杂（版本三件套+发布门禁）；⑩ PII 中文识别漏检（反向白名单兜底，不依赖识别）。

**开放问题（每条都给 Part III 验证方法）**：

| ID | 开放问题 | Part III 验证方法 | 成功判据 |
|---|---|---|---|
| OI-01 | 手机拍照件 OCR/版式还原能否支撑字段 F1 ≥0.95 | 30 份真实脱敏合同（拍照+扫描对照）+ 人工修正率 | 字段 F1 与修正率达标 |
| OI-02 | 8 步/60k token 能否覆盖 20 页合同全流程（含重试） | 30 份回放统计步数/token 的 P50/P95 与超限率 | 超限率与降级率可接受 |
| OI-03 | P95 ≤180 s 在单机并发 5 下是否成立 | k6 压测 + 分阶段计时 | 达标或给出扩容器配置 |
| OI-04 | ¥0.60/次、¥300/月成本假设 | 100 次回放计量 + 模型路由对照 | 单次达标；月总额 ≤¥300 |
| OI-05 | 规则+LLM 混合能否达到 recall 95% | 基线评测 + 消融（纯规则/纯 LLM/混合）+ 规则覆盖率 | 混合显著优于单路且达标 |
| OI-06 | 提示注入防护是否足够 | 注入用例回归集 + 工具调用审计 | 0 越权 |
| OI-07 | 灰度/回滚 ≤30 min 的可操作性 | 演练两次 | 达标 |
| OI-08 | 交接 SLA 与用户感知 | 模拟顾问接单/超时升级 | 100% 通知与升级 |
| OI-09 | 30 份真实脱敏合同的获取与伦理 | 合规流程 + 授权记录 | 可获取且可审计 |
| OI-10 | 真实 OCR 字段 F1 与人工修正成本 | 真实样本 + 修正工时统计 | 修正率可接受 |
| OI-11 | **RPO 1 h / 可用性「尽力而为」的试点口径是否可接受**；是否加钱买托管 DB | 故障注入 + 恢复演练；预算对照 | 团队/评审接受降级理由；或决定加预算 |
| OI-12 | **用户删除 vs 证据不可篡改**如何 UX 化 | 2 个原型方案做 5 人测试 | 用户能理解「哈希留、原文删」 |
| OI-13 | 中文人名/地址 PII 识别召回（Presidio 中文能力存疑） | 50 份人工构造脱敏件算漏检 | 反向白名单下出域 0 敏感字段 |
| OI-14 | TSA（RFC 3161）接入成本与报价 | 询价 + 开源客户端打样 | 成本可接受或长期 mock |
| OI-15 | 自研 checkpoint/恢复真实成本 | 计时开发 | >3 人日则切 LangGraph（ADR-02 触发条件） |

---

## 4. 九项交付物落地方案（内容 / 复用 / 负责人 / 验收）

| # | 交付物 | 建议内容与篇幅 | 复用 | 负责人 | 验收 |
|---|---|---|---|---|---|
| 1 | Design Summary | ~800–900 中文字（≈500 英文词信息量）：范围一句话、Part I 以来 5 个关键变化及原因、当前状态、Part III 前 3 个待验证问题 | 无 | 成员1 | 字数达标；变化都有 why |
| 2 | Architecture & Key Decisions | 三视角 + 8 必答项 + ADR 摘要 + QAS 10 条 + 架构风险 + agentic 9 项；图 6–8 张（含出域 DFD） | 图 5-1/5-4 | 成员1（主）+ 成员2（agentic） | 8 必答项逐条命中；每图配叙述 |
| 3 | Design Models | 4 类图 + 4 顺序图 + 3 状态机 + 用例实现五步说明 + 8 工具契约表 + 条款定位契约表 | M-12 | 成员2 | 每图有职责/消息/guard；能讲清 3 个用例 |
| 4 | Updated Requirements | 13 条变更日志 + 精化后条目 + 追溯表 + 技术口径澄清 | 48 FR / 16 UC | 成员2 + 成员1 | 每条「改了什么/为什么/影响/追溯」 |
| 5 | UI & UX Design | 新方向 7+ 屏 + 4 条流程 + 交互规范；375 px 优先 | `ui/`（新设计） | 成员3 | 流程覆盖四段 + A1 确认点 + 移动端 |
| 6 | Open Issues & Risks | 架构风险 10 条 + 开放问题 15 条（每条 PoC 验证+成功判据） | 无 | 成员2 + 成员1 | 每条都能「验」 |
| 7 | AI Tools Reflection | 六项 + Part II 特有：AI 生成图/文被纠错的实例、哪些判断必须人做（架构判断/停止建模/合规） | SRS 第 11 章 | 全员（成员1统稿） | 有批判、有数字、不吹 |
| 8 | Annotated References | 10 条 ×200–300 words，逐条写「对哪个设计选择产生了什么影响」 | SRS 6 条 | 每人 3 条 | 字数达标、有 influence 句 |
| 9 | Team contributions | 分析/建模/设计/决策四类贡献 + 比例（36/33/31 口径） | SRS 第 10 章 | 全员 | 与 SRS 口径一致 |

> **交付形态建议**（延续 Part I 被老师认可的「双件套」）：① 主设计文档 PDF；② **独立《设计模型文件》PDF**（C4 + UML + 接口契约 + 出域 DFD + 图索引，≤30 页）；③ 幻灯片 PDF；④ 源文件包（Markdown/PlantUML/HTML）；⑤ 可选：ADR 与变更日志单独成册。**以覆盖、正确性、一致性与可读性验收**。

---

## 5. ADR 清单（14 条；主文档放摘要，全文放附录）

| ADR | 决策 | 备选 | 结论 | 依据 | 状态 |
|---|---|---|---|---|---|
| ADR-01 | 架构风格 | N-Tier / 微服务 / 模块化单体+六边形+WQW | 模块化单体 | 团队 3 人、单节点、边界可证 | Accepted |
| ADR-02 | Agent 编排 | 自研状态机（推荐）/ LangGraph / Temporal / Dify / Agents SDK | 自研确定性状态机；LangGraph Plan B（3 人日阈值） | 8 步硬上限、每步可 pytest、零锁定、可审计 | Accepted |
| ADR-03 | 决策分工 | 全 LLM / 全规则 / 三段式混合 | LLM 抽取 + 规则裁决 + LLM 解释；条号只读规则库 | recall 可归因、precision 可收紧、条号不幻觉 | Accepted |
| ADR-04 | 文档处理与定位契约 | 云 OCR / PaddleOCR / MinerU / Docling | PP-StructureV3 主 + Docling 备；统一 clause 契约 | 原件不出域、中文扫描件、换引擎不改业务 | Accepted |
| ADR-05 | 隐私出域与 LLM 网关 | 应用内直连 / 单收口 Egress Builder + LiteLLM | 单收口 + 反向白名单 + 代名化 + 零留存 | 抓包可证、白名单优于黑名单 | Accepted |
| ADR-06 | 证据链与时间戳 | 普通表 / 哈希链 / WORM / TSA | SHA-256 + 哈希链 + governance 锁（非 compliance）+ TimestampProvider | 不可篡改与删除权兼顾；MVP 成本 | Accepted |
| ADR-07 | 规则版本与评测门禁 | 热加载最新 / 案件冻结快照；纯 LLM judge | 案件冻结 + 灰度回滚 + 条款级 eval；LLM-as-judge 仅判解释 | 历史可复现、门禁可审计 | Accepted |
| ADR-08 | 权限模型 | 仅 RBAC / RBAC+ACL / ABAC | RBAC 四角色 + 案件级 ACL + 管理端 MFA | 顾问可见域、越权审计 | Accepted |
| ADR-09 | 人在回路 | 用户先确认再建单 / 系统自动建单 | A2 自动建单 + A1 采纳 + 对外 A1 + A3 无路径 | 阈值兜底、口径统一 | Accepted |
| ADR-10 | 异步与幂等 | 同步 / 队列分段+幂等 | 队列分段 + 幂等键 + 进度 + 排队可见 | P95 180s、重复提交、断网恢复 | Accepted |
| ADR-11 | 部署与可靠性 | 云托管 / k8s / 单机 Compose | 单机 Compose + WAL 归档；**RPO 15min→1h 显式降级** | 30 人试点、¥300 预算 | Accepted（评审加分项） |
| ADR-12 | 可观测性 | 仅日志 / OTel+自托管 / SaaS | OTel + TaskRun 台账；trace 与 audit 分离 | 审计可查、PII 不出域 | Proposed |
| ADR-13 | 保留与删除 | 删除优先 / 保留优先 / 分层策略 | 用户删除优先 + 争议例外 + 哈希留/原文删 + 审计去标识化 | 三种时限冲突 | Accepted |
| ADR-14 | MVP 检索 | RAG / 不做 | 不做向量检索，规则库结构化 | 课程反对堆 buzzword；成本与不可控 | Accepted（Part III 复核） |

**ADR 模板**（每条约半页）：`ID/标题` → Status → Context（问题与约束）→ Options（≥2，各一句优缺点）→ Decision（一句话）→ Consequences（好的/坏的/引入的风险）→ Related（UC/FR/NFR/图）→ **六问自检**（Why/Who/When/Where/What/What-if 各一行）。

---

## 6. 图表清单（新建 + 复用，总量控制在 22–26 张）

| 编号 | 图 | 类型 | 复用/新建 | 用途 |
|---|---|---|---|---|
| C4-01 | 系统上下文 | C4 L1 | 改造图 5-1 | 交付物 2 |
| C4-02 | 容器图 | C4 L2 | 新建 | 交付物 2 核心图 |
| C4-03 | 组件图（审查管线） | C4 L3 | 新建 | 交付物 2 |
| C4-04 | 动态视图（一次审查） | C4 Dynamic | 改造图 5-4 | 交付物 2/3 |
| **EGR-01** | **出域数据流图（唯一收口 + 反向白名单 + 阻断路径）** | DFD | 新建 | 交付物 2（**高价值**） |
| **HARNESS-01** | Agent = Model + Harness 映射图（Guides/Sensors 左右栏，填本项目构件） | 示意 | 新建（可选） | 交付物 2/3 |
| DEP-01 | 部署图 | UML Deployment / C4 | 新建 | 交付物 2 |
| CLS-01~04 | 类图 4 切片 | UML Class | 新建 | 交付物 3 |
| SEQ-01~04 | 顺序图 4 张 | UML Sequence | 新建（M-12 可作 SEQ-03 素材） | 交付物 3 |
| STM-01~03 | 状态机 3 张 | UML State Machine | 新建 | 交付物 3 |
| DATA-01 | 数据模型/ER（可选） | ER | 新建/并入类图 | 交付物 3 |
| TOOL-01 | 8 工具接口契约 | 表（非图） | 新建 | 交付物 2/3 |
| CLAUSE-01 | 条款定位契约 | 表（非图） | 新建 | 交付物 3 |
| QAS-01 | 质量属性场景 | 表 | 新建 | 交付物 2 |
| UI-flow-01~04 | 用户流程 4 条 | 流程图/泳道 | 新建（旅程图 M-15 可作背景） | 交付物 5 |
| UI-01~10 | 原型 7+3 屏 | UI | 复用 7 + 新建 3 | 交付物 5 |

**规矩**：图号连续、每图必有标题+一句用途、图必须在正文被引用、每张 C4/部署/DFD 图配 150–250 字叙述。**不要**把 Part I 活动图原样搬进来充数（那是需求建模）。**三张图换三页文字**（本轮调研建议）：① 编排器+工具注册表+预算守卫组件图；② 出域数据流图；③ harness 映射图——都能用现有 PlantUML 工具链画。

---

## 7. 展示策略（6 分钟，全员在场）

### 7.1 叙事线（一条故事，不是功能清单）

> 「一个租客上传 20 页合同 → 180 秒后拿到风险清单 → 系统在什么边界内自动做事、什么时候必须叫人 → 我们如何保证它可信、便宜、可被 Part III 验证。」

**三幕结构**：① 问题与变化（30 s）→ ② 架构与三个关键决策（3.5 min）→ ③ 模型、验证与团队（2 min）。

### 7.2 逐页脚本（11 页，硬时限 6:00）

| # | 页 | 时间 | 内容 | 讲述人 |
|---|---|---|---|---|
| 1 | 标题 | 0:05 | 项目一句话 + 「Part II: Design」 | A |
| 2 | 从 Part I 到 Part II | 0:25 | 3–5 个关键变化（含 feedback 处置） | A |
| 3 | 架构全景 | 0:50 | C4 L2 容器图（讲三条边界：出域网关/异步/证据不可变） | A |
| 4 | 决策 1：确定性有界 agent | 0:40 | 自研状态机 vs 框架（LangGraph Plan B 阈值）+ 工具白名单 + 8 步/60k + 降级 | B |
| 5 | 决策 2：规则+LLM 混合 | 0:40 | 为什么规则裁决、LLM 只做抽取/解释；recall 门禁如何可归因 | B |
| 6 | 决策 3：隐私与证据链 | 0:40 | **出域 DFD**：本地 OCR→代名化→反向白名单→LiteLLM；哈希链+governance+TSA 接口 | C |
| 7 | 关键用例实现 | 0:35 | SEQ-01 审查主线（对象协作，一张干净顺序图） | B |
| 8 | 领域模型 | 0:30 | 4 切片选 1 张 + Case 聚合/状态机（含「无 Submitted」） | B |
| 9 | UI/UX | 0:25 | 2 屏 + 1 条流程（A1 确认点） | C |
| 10 | 开放问题 → Part III | 0:35 | 验证矩阵：3 个最关键 PoC（OCR 拍照件、8 步+tokens、规则 recall）+ RPO 降级 | A |
| 11 | 团队与致谢 | 0:15 | 分工 + 贡献 | C |

> 时间预算 5:55，留 5 s 缓冲；**每页只讲一个判断**，图占 60% 版面；不念稿。若展示就在本周，先做「最小可展示版」：页 1/2/3/4/6/10/11 七页即可撑满 6 分钟。
>
> **逐页文字材料、讲稿、版式规格、图源与 PNG 已整理成可直接交接的展示包：`DESIGN/slides/`（README + SLIDE-CONTENT + PPT-SPEC + FACTS-QA + CUE-CARDS + diagrams）。**

### 7.3 三条行政红线

1. **展示时间**：今天必须上 Canvas 确认「Week 9 还是 Week 10、哪一天」。若在本周，按「今天冻结决策、周三/周四彩排」压缩排期（§8.1）。
2. **全员到场**：三人各自负责 1–2 页，A/B/C 轮换讲述；缺席 = 直接扣分项。
3. **幻灯课前上传**：提前一晚生成 PDF 上传；**不要**现场传/现场改。

### 7.4 Q&A 预案（10 个高概率问题）

1. **为什么不用 LangGraph/Temporal？** → 本项目是 workflow 而非 agent；8 步/白名单/预算硬约束让动态规划失去价值；每步可 pytest；自研约 2–3 天。LangGraph 是 Plan B（恢复+挂起自研 >3 人日则切），Temporal 对「最长等待 48h 接单」属过度设计。
2. **为什么不做微服务/k8s？** → 团队规模+运维+一致性风险（ADR-01）。
3. **为什么不用 RAG/多 agent？** → 规则库已结构化、可穷举；MVP 成本与可控（ADR-03/14）。
4. **规则 recall 95% 怎么保证？** → 条款级回归集门禁 + 消融 + 低置信转人工；漏检可归因到规则（QAS-02）。
5. **原件真的不出域？** → Egress Builder 唯一出口 + 反向白名单 + 网络策略 + tcpdump 证明 + 出域台账（ADR-05）。
6. **8 步/60k 够用吗？** → 模板化状态机 + 有限分支 + 埋点验证（OI-02）。
7. **¥300/月够吗？** → LLM 单次仅 ¥0.07–0.15（4–8 倍余量），瓶颈是基础设施；极简档 ¥180–230，推荐档 ≈¥330 略超 → 显式预算降级。
8. **单节点挂了怎么办？RPO 15 min 怎么办？** → 主动暴露冲突：试点 RPO 降为 1 h（15 min WAL + 每小时快照），可用性「尽力而为」，R1.0 按预算恢复（ADR-11/OI-11）。
9. **转人工到底自动还是人工确认？** → A2 自动建单、A1 采纳、对外 A1、A3 无路径（口径必须一字不差）。
10. **设计靠 AI 生成的吗？** → AI 反思 + 我们纠正的实例 + 人做架构判断（交付物 7）。

---

## 8. 排期（两套情景，按 Canvas 结果二选一）

### 8.1 情景 A：展示在本周（Week 9，11/09–11/13）

| 日期 | 动作 | 产出 | 负责 |
|---|---|---|---|
| **11/09 周一** | 确认 Canvas 排期；冻结决策（风格/编排/OCR/出域/RPO 降级/ADR 选题/变更日志选题）；建 `DESIGN/` 骨架 + design-canon | 决策冻结单（半页）+ 目录骨架 | A 主持，全员 |
| 11/10 周二 | C4-01/02 + EGR-01 + DEP-01 + ADR-01~05 草稿；CLS-01/02；SEQ-01 | 图 4 张 + ADR 5 条 | A/B |
| 11/11 周三 | C4-03/04 + STM-01~03 + CLS-03/04 + SEQ-02~04；变更日志草稿；新增 3 屏线框 + 4 条流程 | 图 8 张 + 变更日志 + 流程 | 全员 |
| 11/12 周四 | 幻灯片 v1（7–11 页）+ 彩排 1（计时）→ 上传 Canvas；主文档骨架 + QAS/风险/开放问题 | 幻灯片 PDF + 主文档 40% | A 统稿 |
| 11/13 周五 | **课堂展示**；记录反馈；当晚更新反馈处置表 | 反馈记录 | 全员 |
| 11/16 周一 | 按反馈改架构/模型；启动 Annotated References（10 条分工） | 主文档 70% | 全员 |
| 11/17 周二 | 主文档 100%；设计模型文件 PDF；AI 反思 + 贡献 | 两件 PDF 初版 | A/B/C |
| 11/18 周三 | `check_design.py` 机检 + 跨文档一致性审计 + PDF 复核（页数/图/目录/占位符） | PASS 报告 | A |
| 11/19 周四 | 缓冲；命名/打包 `dist/`；**上传** | 提交包 | A |
| 11/20 周五 | 19:00 截止（不依赖当天） | — | — |

### 8.2 情景 B：展示在下周（Week 10，11/16–11/20）

| 日期 | 动作 | 产出 |
|---|---|---|
| 11/09–11/10 | 冻结决策 + 建骨架 + design-canon；C4-01/02、EGR-01、DEP-01、ADR 草稿 | 决策单 + 图 4 张 |
| 11/11–11/13 | C4-03/04、CLS 4 张、SEQ 4 张、STM 3 张、TOOL-01、CLAUSE-01 | 设计模型文件 80% |
| 11/14–11/15 | 变更日志 + QAS + 架构风险 + 开放问题；幻灯片 v1 + 彩排 + 上传 | 主文档 60% + 幻灯片 PDF |
| 11/16–11/20 早 | **课堂展示**（尽早约）；按反馈改；参考文献/AI 反思/贡献；11/18 机检；**11/19 上传** | 两件 PDF + 提交包 |

**共同硬门禁**：G1 决策冻结（11/10）→ G2 模型齐套（11/13 或 11/15）→ G3 机检 PASS + PDF 复核（11/18）→ G4 上传（11/19）。

**工作量预算（按实际资产实测重估）**：3 人 × 10 h/周 = 30 h/周，两周可用约 **60 人时**。Part II 单人当量合计约 **60–85 人时**（架构图 8–12、类图 4–8、时序/状态机 8–14、ADR 6–10、Agent 设计 8–12、QAS/风险 4–6、需求变更 3–5、UI/流程 6–10、参考文献 4–6、幻灯片 4–6、文档壳/机检/打包 4–6），**必须压到 60 以内**：复用归档资产（数据字典/风险登记册/变更日志）、图控制在 22–26 张、ADR 全文入附录只留摘要、参考文献 10 条三人平分、幻灯片复用架构图。**建议把 S2 的实现任务（UC-04/05）后移到 S3**，S2 明确改为「Part II Design Sprint」，并更新内部路线图与 canon（这本身可作为「Continuous architecting」的证据）。

---

## 9. 分工与协作机制

### 9.1 角色与写入边界

| 成员 | Part II 角色 | 独占产出 |
|---|---|---|
| **成员1**（PO） | 架构负责人 / 统稿 | 交付物 1、2 的逻辑+技术+部署部分；ADR-01/02/05/06/09/11/13；QAS 精选；架构风险；出域 DFD；主文档构建；design-canon |
| **成员2**（Agent/评测） | 模型与需求负责人 | 交付物 3（类图/顺序图/状态机/工具契约/条款契约）、4（变更日志）、6（开放问题）；ADR-03/04/07/10/12/14；agentic 9 项；Part III 验证矩阵 |
| **成员3**（前端/证据链） | UI/UX 与证据链 | 交付物 5（7+3 屏、4 条流程、交互规范）；证据链与哈希/时间戳设计图；图表视觉一致性；Annotated References 3 条 |
| 全员 | 每人 3 条参考文献；AI 反思各自部分的素材；幻灯片各自页；交叉复核 | — |

### 9.2 一致性机制（直接复制 Part I 的成功经验）

1. **`DESIGN/_shared/design-canon.md`**：唯一设计事实底座。内容：① 从 SRS canon 继承的全部数字（**不得新增/改小**）；② ID 体系（ADR-xx、C4-xx、EGR-xx、CLS-xx、SEQ-xx、STM-xx、QAS-xx、CHG-xx、OI-xx、REF-xx）；③ A0–A3 与人工交接统一话术（**逐字复用**）；④ 技术栈定版（自研状态机 / PP-StructureV3 / Egress Builder / governance WORM / 单机 Compose / RPO 1 h 降级）；⑤ 图号-文件-正文引用映射；⑥ 篇幅预算（每章字数）。
2. **`tools/check_design.py`**（新写，复用 check_srs 思路）：九项交付物齐全；章节/图表编号连续且图片存在；ADR 必填字段（Context/Options/Decision/Consequences/Status）；CHG 必含「为什么+追溯」；QAS 必含度量；OI 必含 PoC 验证方法；Annotated References 每条 200–300 词；Design Summary 字数区间；数字白名单与 canon 比对；禁用词（TODO/待定/大概）；术语一致（租客/房东/押金/A2/A1/A3/PP-StructureV3）。
3. **双人复核**：每件交付物至少一名非主笔复核；图必须「渲染后目视检查」一次（防 PlantUML 语法对但版式错）。
4. **反馈闭环**：课堂展示后 24 h 内出一页 `feedback-disposition.md`（意见 → 改了什么 → 在哪），终稿附上——「incorporating the feedback」最直接的证据。

### 9.3 目录结构建议（与 `SRS/` 同构）

```
DESIGN/
├── LeaseGuard-Design-v1.0.pdf / .docx      # 主设计文档（九项交付物）
├── LeaseGuard-设计模型文件-v1.0.pdf         # C4 + UML + 接口契约 + 出域 DFD + 图索引
├── slides/                                  # 展示 PDF/PPTX
├── src/sections/                            # 00 封面/摘要/架构/决策/模型/需求变更/UI/开放问题/参考/AI/贡献
├── models/{puml,png,figs}/                  # 新增图源
├── mockups/                                 # 复用 SRS/mockups + 新增 3 屏
├── _shared/design-canon.md                  # 设计期事实底座
├── review/                                  # 内部评审、反馈处置、机检报告、**本轮调研归档**
└── archive/                                 # 过程稿
```

构建：复用 `tools/md2docx.py`（几乎不改）、`render_puml.sh`/`render_html.sh`/`render_svg_pdf.sh`/`polish_docx.py`；`build_fallback.py` 复制成 `build_design.py`；`check_srs.py` 只作方法论模板，另写 `check_design.py`；打包改 `make_submission_zip.sh`。**所有图源入库**；注意 `tools/vendor/plantuml.jar` 被 gitignore，干净 clone 无法离线重渲染 → 提交说明写明下载方式或随包附 jar。本轮四路调研已归档在 `DESIGN/review/research/`（课程期望 / 需求浓缩 / 技术调研 / 资产盘点 4 份 + 共享简报）；`.tmp` 不入库，后续引用以归档版为准。

### 9.4 AI 使用与反思写法（交付物 7）

- **披露真实用法**：多智能体并行调研/起草/绘图；**人负责**架构判断、备选取舍、事实核验、法律边界与最终文本。
- **必须写「AI 出错并被纠正」的实例**：如 AI 起初建议 LangGraph/微服务被否决（理由）、AI 生成的图号与正文不一致被机检抓到、AI 编造的指标/条号被核对删掉、AI 说「PP-Structure」需更正为 V3。
- 六项齐全：Tool chain / Cost / Pros-cons / Verification（机检+双人复核+渲染检查）/ Enhancement / Artifacts（提示词、图源、评审记录）。
- **不要**写「AI 生成了全部设计」——课程明确说 AI 不能替代 architectural judgment。

---

## 10. 风险清单与对策

| # | 风险 | 概率 | 影响 | 对策 |
|---|---|---|---|---|
| R1 | 展示在本周而按下周排期 | 中 | 高 | 今天确认 Canvas；按 §8.1「最小可展示版」七页先顶上 |
| R2 | 又写长、难读 | 高 | 中高 | 阅读负担控制（去重、图文互引、每节结论先行）；老师反馈写进设计目标；机检字数 |
| R3 | 架构过度设计，Part III 做不出来 | 中 | 高 | 单节点+模块化单体；每条 ADR 标注「Part III 可行」；明确「本阶段不决定」清单；自研状态机 2–3 天可完成 |
| R4 | 数字/术语/A0–A3 口径漂移 | 中 | 中高 | design-canon + check_design 数字白名单 + 双人复核 |
| R5 | AI 生成图/文错误（编号、事实、条号） | 中 | 中 | 每图渲染目检；数字与条号只从 canon/规则库取；机检；**法规条号原文核验**（民事证据规定 94 条、ASVS 版本等 10 项需核实） |
| R6 | 需求变更滥用/无记录 | 中 | 中 | 只记 13 条设计暴露的；每条四要素；不改编号体系 |
| R7 | 展示超时/有人缺席/幻灯没传 | 中 | 中高 | 彩排 2 次计时；三人轮讲；提前一晚上传 |
| R8 | Annotated References 字数不够 | 高 | 中 | 11/11 前每人认领 3 条并先写草稿；机检字数 |
| R9 | 与 Part III 脱节 | 中 | 中 | Open Issues 全部绑定 PoC 验证方法；设计决策标注「待验证/已验证」 |
| R10 | 漏评分点 | 中 | 中高 | §1.7 十二条 checklist 逐条打勾；对照 Assignment 原文再核一遍 |
| R11 | 图表风格不统一/不可复现 | 低 | 中 | 统一 PlantUML 主题 + `render_puml.sh`；图源入库 |
| R12 | 单节点被质疑不可用/RPO 冲突被追问 | 中 | 中高 | **主动写进 ADR-11 与 OI-11**（预算-可靠性冲突 + 三种处置 + 选择降级）；这比被追问强 |
| R13 | OCR 在手机拍照件上不达标 | 中 | 高 | 拍照引导 UI + UVDoc 矫正 + 低置信转人工 + 首期只承诺扫描件质量（写进假设） |
| R14 | PII 中文识别漏检 | 中 | 高 | **反向白名单兜底**（不依赖识别到才删）+ 双重扫描 + 失败阻断 + 实测召回（OI-13） |
| R15 | 复用归档 C–H 把旧编号/旧口径带回来（BR-xx、附录 C–H、旧术语） | 中 | 中高 | 只取语义、ID 全部重映射；check_design 设禁用词；design-canon 只从 v2.0 canon 取事实 |
| R16 | 把「22 图」当设计成果 / 图号撞 SRS | 中 | 中 | Part II 新立 D-xx 图号 + 图目录；Design Summary 明写「设计新增图 N 张」 |

---

## 11. 提交前 Checklist（逐项打勾）

**内容完整性**
- [ ] 九项交付物齐全，且每项都能在 PDF 目录中被找到
- [ ] Design Summary 约 500 words（中文等效字数已验证）
- [ ] 架构 8 必答项逐条命中（逻辑/部署/技术/决策/质量属性/风险/系统级图+叙述/agentic）
- [ ] ADR ≥12（本方案 14 条），每条含备选与理由、Status
- [ ] 类图 ≥2（建议 4 切片）、顺序图 ≥2（建议 4）、状态机 ≥2（建议 3）
- [ ] 每个关键用例走完「对象→职责→消息→处理→类关系」五步
- [ ] 8 工具接口契约表 + 条款定位契约表
- [ ] 出域数据流图 + 「唯一收口/反向白名单/阻断路径」叙述
- [ ] Updated Requirements 有 change log（13 条，每条含 why/影响/追溯）+ 技术口径澄清
- [ ] UI：≥7 屏 + 4 条用户流程 + A1 确认点标注
- [ ] Open Issues 每条有 Part III 验证方法与成功判据（含 RPO 降级、删除 vs 不可篡改）
- [ ] Annotated References 10 条、每条 200–300 words，且写明对设计的影响
- [ ] AI 反思六项齐全且含纠错实例（含 AI 不能替代架构判断）
- [ ] 团队贡献含设计决策贡献，比例与 SRS 一致

**一致性**
- [ ] 数字与 SRS canon 一致（recall 95/90、precision 85、P95 180 s、¥0.60/1.50/300、60k/8 步、SHA-256 100%、κ 0.75 等）
- [ ] 「转人工」口径逐字一致：**A2 自动建单、A1 采纳、对外 A1、A3 禁用**
- [ ] 技术定版一致：自研状态机 / PP-StructureV3 / Egress Builder / governance WORM / 单机 Compose / RPO 1 h 降级
- [ ] 术语一致（租客/房东/押金/存证包/风险卡/人工交接）
- [ ] 图号/表号连续，正文引用全部命中，图片全部存在
- [ ] trace 与 audit 分离；审计不含 PII
- [ ] 不继承未核实口径：不写「48 表」、不把 22 张需求图当设计成果、不沿用 SRS 图号（新立 D-xx）、不引用附录 C–H/BR-xx
- [ ] 七屏原型与「移动优先 375 px」的矛盾已处理（补移动方案或显式声明桌面优先）
- [ ] 「本地 OCR」部署位置已明确（私有服务器本地进程，不是手机端）
- [ ] 无 TODO/占位符/「待定」/旧版口径（v1.1、附录 C–H、BR-xx）
- [ ] 法规条号已核验（10 项需核实清单销项）

**行政**
- [ ] 幻灯片已在课前上传 Canvas
- [ ] 全员到场，6 分钟内完成，彩排过 2 次
- [ ] 文件名按 Canvas 要求（学号_姓名_LeaseGuard_Design.pdf 等）
- [ ] 提交包含主文档 + 设计模型文件 + 幻灯片 + 源文件 zip（可选）
- [ ] 提前于 11/20 19:00 上传（建议 11/19）

---

## 12. 口径陷阱（Part II 不要继承的错误）

| # | 陷阱 | 事实 | 处置 |
|---|---|---|---|
| 1 | 「48 表」 | 顶层 README/交付说明写 48 表；实测源文约 44 个内容表、PDF 43 个题注 | Part II 引用前重新点算，或写「约 43 个带题注表」 |
| 2 | 把「22 图」当设计成果 | 22 图 = 7 UI + 7 活动 + 3 用例 + 1 上下文 + 1 时序 + 1 定位 + 1 甘特 + 1 旅程；**设计结构图为 0** | Design Summary/答辩明说「设计新增图 N 张」 |
| 3 | 「移动优先 375 px」 | 七屏实现为 1600×1000 定宽、无 viewport/JS | 补移动方案，或显式声明桌面评审稿（CHG-10） |
| 4 | 「本机 OCR」 | SRS 2.3/FR-CR-01/7.3.4 措辞歧义（手机端 vs 服务器本地） | ADR-04 明确为私有部署服务器本地进程 |
| 5 | 归档编号回流 | 归档附录 C–H 含 BR-xx/US-xx/旧术语，v2.0 canon 已禁用 | 只取语义、ID 重映射；check_design 禁用词 |
| 6 | 图号撞车 | SRS 已占用图 3-1/4-1/5-x/8-x | Part II 新立 D-xx 图号 + 图目录 |
| 7 | PlantUML 不可复现 | `tools/vendor/` 被 gitignore，干净 clone 无 jar | 提交说明写明下载方式或随包附 jar |
| 8 | audit-v2 残留项当现存问题 | 报告主体写于 10-29、页数是旧构建；当前为 11-09 重建的 74 页 | 把审计当方法模板，不把 R 清单当现存问题 |

---

## 附录 A：Design Summary 结构（~500 words）

1. **一句话定位**（1 句）：从「事后维权」前移到「签约前风险清单 + 全程证据链 + 退租核算」的租客 agent。
2. **Part I 以来的变化**（5 条，每条 2 句）：① 从功能清单到「证据流水线」的重新定义；② 架构风格决策（模块化单体+六边形+异步）；③ agent 从「自由对话」收敛为「确定性状态机 + 有限分支」；④ 隐私成为架构边界（出域单收口 + 反向白名单）；⑤ 需求精化 13 条（举 2 个最重要的：保留/删除优先级、试点期 RPO 降级）。
3. **当前状态**（3 句）：架构/模型/ADR/UI 完成度；哪些 Accepted、哪些 Proposed。
4. **Part III 之前要验证的 3 件事**（3 条）：OCR 真实拍照件准确率、8 步/60k 与 180 s 的可行性、规则+LLM 混合 recall。
5. **一句话**：设计的价值不在图多，而在「每个关键决策都能被验证」。

## 附录 B：Annotated References 候选（10 条，每条 200–300 words）

| # | 文献 | 对设计的直接影响 |
|---|---|---|
| 1 | Brown, *The C4 Model*（c4model.com / 书） | 采用 C4 L1–L3 + 部署/动态视图组织架构叙述；决定「容器=部署单元」的切分 |
| 2 | Richards & Ford, *Fundamentals of Software Architecture* | 架构风格对比与 characteristics 优先级；ADR 格式与「trade-off 无处不在」 |
| 3 | Bass, Clements & Kazman, *Software Architecture in Practice* | 质量属性场景（刺激-响应-度量）方法；QAS-01~10 的写法 |
| 4 | Evans / Vernon, *DDD* | 限界上下文与聚合（Case 为聚合根、12 个聚合、16 条不变量） |
| 5 | Anthropic, *Building Effective Agents* | 「workflow vs agent」区分 → 确定性状态机的编排决策（ADR-02） |
| 6 | martinfowler.com *Harness Engineering* / arXiv 2601.01743（课程指定） | 护栏、可观测、人在回路、planner/executor 分离、harness 边界；agentic 9 项的理论依据 |
| 7 | 《住房租赁条例》（国令第 812 号）+《民法典》相关条 | 领域约束与规则库依据；「不提供法律意见」边界的来源 |
| 8 | RFC 3161（可信时间戳）+ AWS S3 Object Lock 文档 | `TimestampProvider` 抽象；governance vs compliance 模式选择；证据链设计依据 |
| 9 | OWASP ASVS（版本待核）+ Microsoft Presidio 文档 | 安全需求（TLS/AES/ACL/审计）与 PII 代名化/出域白名单设计依据 |
| 10 | PaddleOCR PP-StructureV3 / Docling 官方文档 | 文档处理双引擎与 `clause_id/page/bbox` 定位契约的依据 |

> 写作模板：**文献讲了什么（40%）→ 我们的哪个设计选择受它影响（40%）→ 我们做了哪些取舍/偏离（20%）**。每条 200–300 words，宁短勿超。

## 附录 C：变更日志模板

| 字段 | 要求 |
|---|---|
| ID | `CHG-01…` |
| 类型 | 新增/修改/删除/澄清（FR/NFR/UC/验收） |
| 变更内容 | 一句话，含新编号 |
| 为什么（设计证据） | 哪个设计问题暴露了它（引用图/ADR/场景） |
| 影响 | 影响哪些 UC/FR/NFR/架构组件/测试 |
| 追溯 | 原需求编号 + 新需求编号 |
| 状态 | Proposed / Accepted |

## 附录 D：ADR 模板

```
ADR-XX <标题>
Status: Proposed | Accepted | Superseded by ADR-YY
Context: <问题、约束、质量属性冲突；引用 UC/FR/NFR>
Options: A) <方案> — 优点/缺点; B) ...; C) ...
Decision: <一句话>
Consequences: <正面> / <负面与代价> / <引入的风险>
Related: <C4/CLS/SEQ/QAS/UC/FR>
六问: Why / Who / When / Where / What / What-if
```

## 附录 E：技术口径定版与已核验事实（供 design-canon 直接抄）

1. 编排：自研确定性状态机；LangGraph 为 Plan B（切换阈值：跨请求恢复+人工挂起自研 >3 人日）。不选 Temporal（最长等待仅 48 h 接单，可用任务表+定时扫描）、Dify（逻辑出 Git、pytest 失效）、Agents SDK（内建循环与 8 步硬上限冲突）。
2. 决策三段式：LLM 抽取 → 规则裁决 → LLM 解释；**条号只从规则库取并做存在性校验**；LLM-as-judge 只判解释质量。
3. OCR：PP-StructureV3（SRS 写的「PP-Structure」应更正为 V3）+ Docling 备；统一条款定位契约；OCR 独立进程 + 队列限流。
4. 出域：Egress Builder 单收口 + 反向字段白名单 + Presidio/自建中文 recognizer 代名化 + LiteLLM；失败阻断并 A2 建 Handoff；出域台账用户可见。
5. 证据：SHA-256（原始字节）+ 哈希链审计 + governance 对象锁 + legal hold；**不用 compliance**（连 root 都不能删，会违反删除义务）；TSA 接口化（mock→RFC 3161）。
6. 成本：LLM 单次 ¥0.07–0.15（¥0.60 上限 4–8 倍余量）；基础设施 ¥48–131/月；¥300 可行无余量；OCR 2C 满载会拖垮 P95 → 4C8G 更稳或限并发 1。
7. 可靠性：单机 Compose 的真实 RPO ≈24 h，与 NFR 15 min 冲突 → 试点降级 RPO 1 h（15 min WAL + 每小时对象快照）、可用性尽力而为；写在 ADR-11/CHG-13/OI-11。
8. 需核实（定稿前销项）：《民事诉讼证据的若干规定》94 条原文、OWASP ASVS 版本、阿里云报价（社区页）、OSS/带宽/TSA 单价、汇率假设、Presidio 中文召回、MinerU 许可证、LangGraph 当期 API、RFC 8785 是否需要、PP-StructureV3 镜像体积。

---

> **最后一句**：Part II 的胜负手不是画得多，而是**「每个关键决策都有替代方案、都有理由、都能被 Part III 验证」**。把这句话做成设计文档的骨架，6 分钟展示讲同一个故事，分数自然不会低。
