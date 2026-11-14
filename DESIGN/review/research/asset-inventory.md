# 租安 LeaseGuard · Part I 现有资产盘点与 Part II 差距矩阵

> **阶段**：Assignment 1（Part I: Ideate & Requirements Analysis）已定稿 → Assignment 2（Part II: Design，占 30%，最终提交 2026-11-20 19:00）
> **调研日期**：2026-11-09 · **调研人**：assets-inventory（只读调研，不修改仓库任何文件）
> **用途**：供 Lead 做 Part II 架构决策与排期；本文件中的每一条结论都能追溯到实际文件或实测命令
> **路径约定**：均相对仓库根 `/Users/huangsirsmacbookairm5/Public/code/project/system analysis and design`
> **判定口径**：`已有` = 可直接支撑交付；`部分可复用` = 有素材但需改写/重绘/重基；`缺失` = 仓库中不存在；工作量 `S ≤2h`、`M 2–6h`、`L 6–16h`（单人当量，粗估）

---

## 0. 结论速览（先看这 12 条）

1. **Part I 的 22 图里没有一张设计结构图。** 按实际文件点算，22 图构成是：上下文 1 + 用例 **3** + 活动 7 + 时序 1 + 定位/甘特/旅程各 1 + UI 原型 7 = 22（`SRS/models/MODELLING.md` 的图目录、`SRS/models/README.md`）。注意 `MODELLING.md:21` 写"用例图 4 张"，与图目录的 3 张（M-02/03/04）不符、全部类目相加为 23；`STATUS.md:18` 同样写"用例 4"，均属口径笔误。**类图、组件图、部署图、C4 L2/L3、包图、状态图、ER/数据模型、ADR 全部为零**（全仓库无可编辑的此类图源或 ADR 文件；仅有历史文档中的文字提及）。
2. **22 图中能直接进入 Part II 的只有 3 类设计用途**：M-01 上下文图（可作 C4 L1 底稿）、M-15 租客旅程图（可作 UI/UX journey）、M-16–M-22 七屏 UI（可作界面基线）；M-02/03/04 仅作为需求上下文保留，用例图与活动图本身不是设计图。
3. **全仓库唯一一张"准架构图"藏在 `IDEA/v2/page3.svg`（IDEA v2 第 3 页）**：容器级技术架构 + 技术栈 + 私有部署边界 + 外部系统，语义完整但是 A4 海报的一部分，不是独立 C4/组件图，且没有替代方案与决策理由（文字见 `IDEA/v2/idea-brief-v2.md:69-81`）。
4. **类图/领域模型的最佳种子不在 SRS，而在归档区的 v1.1 附录 C**：`SRS/archive/previous/C-data-dictionary.md` 有 **21 个实体**（User、LeaseCase、Contract、ContractPage、Clause、Rule、RuleVersion、RiskCard、MissingTerm、EvidencePack、EvidenceItem、DepositClaim、DeductionItem、Reconciliation、DisputePacket、Deadline、Handoff、Notification、AuditLog、EvaluationSet、EvaluationRun），含字段类型、PK/FK、关系主线，可直接派生 class diagram——但必须先按 v2.0 canon 重基（编号、术语、人工交接口径均已变化）。
5. **需求基线完整度足够支撑 Part II**：16 UC（5 个详细规格）+ 48 条 EARS FR + 34 条 NFR + 13 条授权记录 + 用例—需求—验收追溯矩阵（`SRS/src/sections/05-usecases.md`、`SRS/src/appendices/A-ears-fr.md`、`B-agency-record.md`）。Part II「Updated Requirements」主要是**重构表述 + 变更日志**，不是重新发现需求。
6. **UI/UX 可直接复用七屏与设计系统，但不是完整交付物**：七屏是 1600×1000 定宽、无 JS、无 viewport 的静态桌面 HTML（`SRS/mockups/mockup.css:44,49`；7 个 HTML 均无 `<script>`），与 SRS 8.1 宣称的"移动优先、375 px 起"不一致；缺 user flow 图、移动端/响应式方案、UC-01 登录屏、UC-15 规则治理屏、UC-16 顾问工作台。
7. **agentic 关注点覆盖 4/6**：角色、工具白名单、人类监督/handoff、A0–A3 自主等级很强（5.6 节、7.3.3、附录 B、M-05/M-12）；**memory/state 设计、orchestration（planner/executor 拓扑）、tool interface 契约（8 工具 schema）缺失**，课程 lecture A 已明确点出这些是 agentic 设计必答题。
8. **工具链可复用到 Part II 文档生产，但要换入口**：`md2docx.py`（封面/两遍目录/图片/横排/页眉页脚/字体映射/构建报告）与 `render_puml.sh`/`render_html.sh`/`render_svg_pdf.sh` 可直接用；`build_fallback.py` 与 `check_srs.py` 是 SRS 专用，Part II 需新建构建入口/检查器（`tools/README.md` §1–§8）。
9. **无演示幻灯片资产**：仓库无 `.pptx`/`.key`/slides 源文件；Assignment 2 要求 Week 9 或 Week 10 课堂 6 分钟展示、上课前上传 Canvas（作业原文见 `.tmp/design-analysis/assign2.txt:38-44`）。若本周即 Week 9，这是当前第一排期风险。
10. **文档数字口径有偏差，Part II 不要盲抄**：SRS 自述"48 表"（`README.md:6`、`交付说明.md:9`、`SRS/README.md:13`），实测 SRS 源文件 **44 个 Markdown 内容表**（43 个带题注 + 0.1 节 1 个无题注）；PDF 唯一题注 43 个；DOCX 表格对象 47 个（含引用框转 1×1 表）。"17 图、74 页、建模 26 页、22 图"均实测成立。
11. **评审资产的最终版结论要重新核对**：`SRS/review/audit-v2-report.md` 主体写于 2026-10-29，其 §11 的"75 页"是旧构建；当前交付是 2026-11-09 重建的 **74 页**（`pdfinfo` 实测、commit `96b8f21`）。审计残留 R-01~R-08 中已有若干被 11-09 重建修掉（如 2.4 重复段、UC-11 触发语重复），不要继续当作现存问题。
12. **可复用面比看上去大**：归档附录 C–H（数据字典/业务规则/风险登记册/敏捷工件/画像旅程/变更日志，共 1,027 行）、`_shared/v2-canon.md`（含未进 SRS 的技术栈）、讲义 `course/lectures/5` 与 `course/lectures/A`、Lead 已提取的文本与关键页截图（`.tmp/design-analysis/`）都能直接降低 Part II 的前期成本。

### 0.1 体量基线（实测）

| 资产 | 实测值 | 核对方式 |
|---|---|---|
| SRS 提交版 PDF | 74 页、A4 595×842 pt、嵌入图 **17** 张 | `pdfinfo` + `pdfimages -list` |
| SRS 提交版 DOCX | 522 段、47 个表格对象、17 图 | `python-docx` 实测 |
| SRS 源文 | 13 个 section + 2 个附录共 1,112 行、24,515 汉字 | 脚本统计 |
| 建模文件 PDF | 26 页、嵌入图 **22** 张 | `pdfinfo` + `pdfimages -list` |
| 建模源 | PlantUML **12** 个 + HTML/CSS 自制图 **3** 个 + PNG **15** 张 | `ls SRS/models/{puml,png,figs}` |
| UI 原型 | 7 HTML + 7 PNG（3200×2000）+ 1 CSS + DESIGN.md | `ls SRS/mockups` + Pillow 尺寸 |
| AI 工件 | 9 个提示词/任务书 + README | `ls SRS/ai-artifacts/prompts` |
| 评审 | v1 审计报告（74 项不一致）+ v2 报告（含最终复验） | `SRS/review/` |
| 归档 | v1.1 PDF/DOCX + 附录 C–H 6 篇（1,027 行）+ 旧 review 8 篇 + 方案报告 | `SRS/archive/previous/` |
| 工具 | 9 个脚本 + README + test fixtures + vendor/plantuml.jar（未入库） | `ls tools` + `.gitignore` |
| 提交包 | `dist/` 8 个文件 | `ls dist` |
| 结构自检 | `python3 tools/check_srs.py` → **PASS 14 / WARN 0 / FAIL 0** | 2026-11-09 实测 |

---

## 1. SRS v2.0 盘点

### 1.1 交付件与结构

| 交付件 | 路径 | 规模 | 说明 / 实测 |
|---|---|---|---|
| SRS PDF | `SRS/LeaseGuard-SRS-v2.0.pdf` | 74 页、4.8 MB | 11 章 + 附录 A/B；17 图；封面无页眉页脚 |
| SRS DOCX | `SRS/LeaseGuard-SRS-v2.0.docx` | 4.9 MB | 可编辑版；宋体/黑体声明 |
| 建模文件 PDF | `SRS/LeaseGuard-建模文件-v2.0.pdf` | 26 页、4.2 MB | 22 图 + M 编号目录 + 源文件索引 |
| 建模源包 | `dist/LeaseGuard-建模文件源文件-v2.0.zip` | 6.0 MB | PlantUML、PNG、HTML/CSS、索引 |
| 源文件包 | `dist/LeaseGuard-sources-v2.0.zip` | 5.2 MB | `SRS/src`、`_shared`、tools、brand（不含 vendor jar） |
| 补充包 | `dist/LeaseGuard-supplementary-v2.0.zip` | 49 KB | AI 工件 + 评审报告 |
| 前序 | `IDEA/v2/idea-brief-v2.pdf` | 4 页 | 含第 3 页容器级架构图、第 4 页 AI 使用披露 |

版本事实：SRS v2.0 定稿 2026-10-29；最终重建于 **2026-11-09 14:14**（commit `96b8f21`，删除文档说明 0.2 修订叙述并重排 0.2–0.4、重建 PDF 与 dist）。Part I 的 3 点老师反馈（缺建模文件、太长、转人工口径不一致）均已处置（`README.md:21-27`、`交付说明.md:27-33`）。

### 1.2 11 章 + 附录 A/B 的实际内容

| 章 | 实际内容（关键点） | 对 Part II 的价值 |
|---|---|---|
| 0 文档说明 | 0.1 文档控制（无题注表）；0.2 需求表示与编号约定（UC/FR/NFR/A-JR 编号规则）；0.3 提交物；0.4 **明确给出 Part II 阅读路径：第 5 章 → 附录 A → 第 7 章 → 附录 B** | 编号与术语规则可直接继承；阅读路径可作设计文档导航 |
| 1 目录 | 构建器两遍渲染生成（`<!-- toc -->`） | 无 |
| 2 引言 | 问题与二手证据（表 2-1）、四段 MVP 范围与 In/Out（表 2-2）、用户与干系人、成功判据、约束/假设/依赖、自 Idea 变化 | Design Summary 的"问题与范围"段落素材；2.6 约束是架构约束输入 |
| 3 战略分析 | 6 条 SMART（表 3-1）、SWOT（表 3-2）、TOWS（表 3-3）、竞品与定位（表 3-4、图 3-1）、价值主张与商业模式假设、战略→需求映射（表 3-5） | 仅作 Design Summary/展示背景；不是设计模型 |
| 4 路线图 | R0.1/R0.5/R1.0 发布计划（表 4-1）、S0–S5 Sprint（表 4-2）、里程碑与甘特（图 4-1）、DoR/DoD（表 4-3）、Epic 映射（表 4-4）、范围变更与降级 | Part III 验证计划的输入；**ADR 的"何时做决策"可引用 just-in-time 原则** |
| 5 用例与业务流程 | 参与者与边界（表 5-1、图 5-1）；16 UC 清单（表 5-2、图 5-2/5-3）；5 个详细规格（UC-02/03/08-09/10/11，含 GWT）；5 张活动图（图 5-4~5-8）；agent 工具白名单与人工交接（表 5-3/5-4）；追溯矩阵（表 5-5） | **Part II 设计模型的主要需求输入**（use-case realization 的源） |
| 6 术语表 | 18 条术语（表 6-1），含中英文与关联需求 | 类名/领域模型命名的权威口径 |
| 7 补充规约 | 6 类常规 NFR（表 7-1/7-2，共 22 条）；AI 与 agent 四专项（准确率表 7-3、延迟成本表 7-4、自主性表 7-5/7-6、隐私出域表 7-7）；验证计划（表 7-8） | **质量属性（ASR）的全部量化来源**；架构设计的验收口径 |
| 8 UI 原型 | 设计原则与信息架构；7 屏说明（图 8-1~8-7）；屏幕→UC→需求映射（表 8-1）；可用性验证计划（8.9） | Part II UI/UX 的直接基线 |
| 9 参考文献 | 6 条（2 法规 + 2 书 + 2 论文），每条附 30–60 words 注释（法规 R1/R2、Kendall R3、Sommerville R4、Arora R5 委托自主、Alves R6 ML 需求工程） | Part II 需扩到 200–300 words/条并补架构类文献 |
| 10 团队贡献 | 3 人角色（表 10-1）、贡献明细 36%/33%/31%（表 10-2）、贡献声明 | Part II 贡献表的结构模板 |
| 11 AI 工具反思 | 工具链（表 11-1）、成本与人工工时（表 11-2）、优缺点（表 11-3）、验证方式、增强与修正、工件（表 11-4）、AI 使用声明 | Part II「AI Tools Reflection」的六段结构模板 |
| 附录 A | 48 条 EARS FR（表 A-1~A-8）：CR 8 / EV 6 / DR 6 / DP 6 / AG 8 / RL 5 / AC 6 / NT 3，均标优先级与关联 UC | 功能设计的输入与可测试验收 |
| 附录 B | 自主等级定义（表 B-1）+ **13 条授权记录 A-JR-01~13**（表 B-2，含委托理由、等级、监督点、失败降级、关联 NFR） | agentic 设计（自主边界/护栏）的核心证据 |

### 1.3 图表清单（按章）

| 章 | 图 | 表（编号 + 题名） |
|---|---|---|
| 0 | — | 表 0-1 提交物（另有 0.1 文档控制表无题注） |
| 2 | — | 表 2-1 问题与需求证据；表 2-2 范围边界 |
| 3 | 图 3-1 市场定位 | 表 3-1 SMART；3-2 SWOT；3-3 TOWS；3-4 竞品；3-5 战略→需求 |
| 4 | 图 4-1 甘特图 | 表 4-1 发布计划；4-2 Sprint；4-3 DoR/DoD；4-4 Epic 映射 |
| 5 | 图 5-1 上下文；5-2 租客用例；5-3 治理用例；5-4 交接泳道；5-5 审查主流程；5-6 存证；5-7 核算；5-8 争议 | 表 5-1 参与者；5-2 用例清单；5-3 Agent 任务/工具/确认点；5-4 自主等级；5-5 追溯矩阵 |
| 6 | — | 表 6-1 术语表（18 条） |
| 7 | — | 表 7-1 质量属性总览；7-2 常规 NFR；7-3 AI 质量门禁；7-4 延迟与成本；7-5 自主等级；7-6 动作映射；7-7 数据出域；7-8 验证计划 |
| 8 | 图 8-1~8-7 七屏 | 表 8-1 屏幕映射 |
| 9 | — | 无表（6 条文献） |
| 10 | — | 表 10-1 成员与角色；10-2 贡献明细 |
| 11 | — | 表 11-1 工具链；11-2 成本与工时；11-3 优缺点；11-4 工件 |
| A | — | 表 A-1~A-8（48 条 FR） |
| B | — | 表 B-1 自主等级；B-2 授权记录（13 条，横排） |

> 实测：全 SRS 源文 44 个 Markdown 内容表（43 带题注 + 1 无题注）、17 图。**"48 表"是顶层 README/交付说明的旧口径**，与正文/canon 预算（canon §3 合计 45 表）也不一致，Part II 引用前必须重新点算。

### 1.4 对 Part II 的硬边界

- SRS §2.1 明确写「**不定义视觉细节、接口协议与部署拓扑**；后三者由第 7、8 章从需求侧给出约束」（`SRS/src/sections/02-introduction.md:7`）。这句话就是 Part II 的交付边界：**接口、部署、技术选型、结构模型必须由 Design 补齐**。
- 但第 8 章实际已给出相当细的视觉与组件规范（`SRS/mockups/DESIGN.md` 146 行），因此 Part II 的 UI/UX 应以"复用 + 补流程 + 补角色屏"为主，而不是重做视觉。
- SRS 0.4 给 Part II 的推荐阅读顺序是 第 5 章 → 附录 A → 第 7 章 → 附录 B（`SRS/src/sections/00-preface.md:41`）。

---

## 2. 建模文件 v2.0：22 图逐一盘点

### 2.1 M-01～M-22 全表

> 图号/源文件/PNG 路径均以 `SRS/models/` 为基准（前 15 张）或 `SRS/mockups/`（7 张 UI）；对应 SRS 图号引自 `SRS/models/MODELLING.md` 与 `SRS/models/README.md`。

| M | 图名 | 类型 | SRS 图号 | 源文件 | PNG | 用途（浓缩） | Part II 复用判断 |
|---|---|---|---|---|---|---|---|
| M-01 | 系统上下文图 | 上下文图 | 图 5-1 | `puml/fig5-1-context.puml` | `png/fig5-1-context.png` | 界定租客/顾问/运营/管理员 + LLM/通知/12315/时间戳外部系统；房东中介为线下接收方 | **可直接作 C4 L1**（改图例/标注即可，S） |
| M-02 | 租客侧用例图 | 用例图 | 图 5-2 | `puml/fig5-2-usecase-tenant.puml` | `png/fig5-2-usecase-tenant.png` | 14 个租客 UC 及 include/extend 关系 | 需求上下文保留；可作 use-case realization 索引（S） |
| M-03 | 治理与人工侧用例图 | 用例图 | 图 5-3 | `puml/fig5-3-usecase-governance.puml` | `png/fig5-3-usecase-governance.png` | UC-11/15/16 的参与者与依赖 | 同上（S） |
| M-04 | 合同审查子用例图 | 用例图（补充） | 不进 SRS | `puml/fig5-3-usecase-contract-review.puml` | `png/fig5-3-usecase-contract-review.png` | 细化 UC-02–05 与 UC-15，含 UC-02 内部步骤 | 可提入 Part II 作为 realization 输入（S） |
| M-05 | agent 工具调用与人工交接泳道图 | 泳道活动图 | 图 5-4 | `puml/fig5-4-handoff.puml` | `png/fig5-4-handoff.png` | 编排器授权检查→白名单调用→阈值判断→自动创建 A2 交接→顾问 A1→租客采纳 | **改造成 guardrails/human-in-loop 设计图**（M） |
| M-06 | 合同审查主流程 | 活动图 | 图 5-5 | `puml/fig5-5-activity-contract-review.puml` | `png/fig5-5-activity-contract-review.png` | 上传→本地 OCR→抽取→规则比对→风险卡/缺失条款/修订建议 | 派生 UC-02 realization 场景（M） |
| M-07 | 合同审查异常与重试子流程 | 活动图（补充） | 不进 SRS | `puml/fig5-6-activity-review-exception.puml` | `png/fig5-6-activity-review-exception.png` | OCR 失败/低置信重试 3 次→自动交接或告知，保留请求 | 支撑 reliability/降级设计（S–M） |
| M-08 | 入住存证流程 | 活动图 | 图 5-6 | `puml/fig5-6-activity-evidence.puml` | `png/fig5-6-activity-evidence.png` | 逐项拍摄→本地哈希+时间戳→缺口→补拍 A2→确认归档 A1 | 派生 UC-06/07 realization 与存证服务设计（M） |
| M-09 | 退租押金核算流程 | 活动图 | 图 5-7 | `puml/fig5-7-activity-deposit.puml` | `png/fig5-7-activity-deposit.png` | 提取押金/可扣项→房东主张→三列对照→应退金额 A0→超阈值 A2 交接 | 派生 UC-08/09 realization 与核算组件（M） |
| M-10 | 争议材料与人工交接流程 | 活动图 | 图 5-8 | `puml/fig5-8-activity-dispute.puml` | `png/fig5-8-activity-dispute.png` | 选通道→时间线/证据目录/草稿→逐项确认→阈值交接→租客导出提交 | 派生 UC-10/11 realization 与文书组件（M） |
| M-11 | 规则库版本发布与回归 | 活动图（补充） | 不进 SRS | `puml/fig5-10-activity-rule-release.puml` | `png/fig5-10-activity-rule-release.png` | 规则变更→自检/回归（recall/precision/F1）→门禁→管理员 A1→灰度 A2→全量 A1 | **可大幅复用为发布流水线设计**（S–M） |
| M-12 | agent 编排与人机交接时序图 | 时序图（补充） | 不进 SRS | `puml/fig5-11-sequence-agent-handoff.puml` | `png/fig5-11-sequence-agent-handoff.png` | 参与者已含前端/API 网关+编排器/工具服务/LLM/规则库/人工复核；一次审查的完整调用序列 | **最接近设计交互图**，可改造为 design-level sequence（S–M） |
| M-13 | 市场定位：立场 × 干预深度 | 定位图（HTML） | 图 3-1 | `figs/fig3-1-positioning.html` | `png/fig3-1-positioning.png` | 六类竞品定位，租安落"租客立场 × 条款与证据级" | 不用于设计；可进 Design Summary/演示（—） |
| M-14 | 16 周交付计划与里程碑 | 甘特图（HTML） | 图 4-1 | `figs/fig4-1-gantt.html` | `png/fig4-1-gantt.png` | M0–M6、R0.1/R0.5/R1.0 时间对应 | 不用于设计；更新后可用于 Part II 排期展示（—） |
| M-15 | 租客旅程图（7 阶段） | 旅程图（HTML） | 不进 SRS | `figs/figG-1-journey.html` | `png/figG-1-journey.png` | 找房→看房→签约→入住→在租→退租→争议，标情绪/痛点/介入点 | **直接用于 UI/UX journey 与 user flow 叙事**（S） |
| M-16 | 上传与解析进度 | UI 原型 | 图 8-1 | `../mockups/html/01-upload.html` | `../mockups/png/01-upload.png` | 三入口上传、五步进度、OCR 重试、数据处置说明 | 直接复用为界面基线（S） |
| M-17 | 风险清单 | UI 原型 | 图 8-2 | `../mockups/html/02-risk-list.html` | `../mockups/png/02-risk-list.png` | 分级统计、筛选/搜索、缺失条款分列、A1 标注 | 直接复用（S） |
| M-18 | 风险卡详情 | UI 原型 | 图 8-3 | `../mockups/html/03-risk-card.html` | `../mockups/png/03-risk-card.png` | 左侧原文高亮 + 右侧依据/改法/证据/置信度 | 直接复用（S） |
| M-19 | 入住存证 | UI 原型 | 图 8-4 | `../mockups/html/04-evidence.html` | `../mockups/png/04-evidence.png` | 6 区域 14 项核验、哈希短串、缺口与补拍 | 直接复用（S） |
| M-20 | 押金核算 | UI 原型 | 图 8-5 | `../mockups/html/05-deposit.html` | `../mockups/png/05-deposit.png` | 主张/依据/证据三列、应退金额、时效卡 | 直接复用（S） |
| M-21 | 争议材料包 | UI 原型 | 图 8-6 | `../mockups/html/06-dispute.html` | `../mockups/png/06-dispute.png` | 材料完整度/时间线/文书预览三栏、不代提交 | 直接复用（S） |
| M-22 | 自主边界与数据设置 | UI 原型 | 图 8-7 | `../mockups/html/07-autonomy.html` | `../mockups/png/07-autonomy.png` | A0–A3 等级表、动作授权表、交接条件、数据/审计 | 直接复用（S） |

### 2.2 结构统计与复用分级

| 分类 | 数量 | 清单 |
|---|---|---|
| 直接可用（作为 Part II 基线，最多重排版/重标注） | 12 | M-01、M-02、M-03、M-04、M-15、M-16、M-17、M-18、M-19、M-20、M-21、M-22 |
| 需改造后才能用于设计 | 8 | M-05、M-06、M-07、M-08、M-09、M-10、M-11、M-12 |
| 与 Part II 设计无关 | 2 | M-13（定位）、M-14（甘特） |
| **设计结构图/架构图** | **0** | 无类图、组件图、部署图、包图、状态图、C4 L2/L3、ER |

> 复核：22 张 PNG 与 `MODELLING.md` 的 22 个图片引用全部存在（脚本逐条校验通过）；PNG 宽度 1,189–2,912 px；PlantUML 统一 `!pragma layout smetana`、PingFang SC、dpi 200，可直接改源码重渲染。

### 2.3 SRS 17 图与 22 图的对应

`SRS/` 采用的图号：图 3-1、4-1、5-1~5-8、8-1~8-7（共 17 张）；建模文件额外收录 M-04、M-07、M-11、M-12、M-15 五张补充证据（不进 SRS）。**Part II 必须另立图号体系**（例如 D-01…），不能与 SRS 图号混用，否则两份文档互相引用会冲突。

---

## 3. UI 原型与设计系统

### 3.1 七屏清单

| 屏 | 文件 | 导出图 | 主 UC（SRS 表 8-1） | 实际内容 / 关键设计点 | Part II 复用 |
|---|---|---|---|---|---|
| 01 上传与解析 | `SRS/mockups/html/01-upload.html` | `png/01-upload.png` | UC-02 | 4 统计块 + 上传卡 + 五步进度 + 右栏数据处置/隐私说明 | 直接用（S） |
| 02 风险清单 | `02-risk-list.html` | `png/02-risk-list.png` | UC-03、UC-04 | 4 统计块 + Seg 筛选 + 搜索 + 风险行 + 右栏缺失条款/口径 | 直接用（S） |
| 03 风险卡详情 | `03-risk-card.html` | `png/03-risk-card.png` | UC-03~05 | 合同文档卡 + 右栏批注卡：原文高亮、依据/改法/证据/置信度、底部免责 | 直接用（S） |
| 04 入住存证 | `04-evidence.html` | `png/04-evidence.png` | UC-06、UC-07 | 6 区域 14 项、EX 编号与哈希、证据缺口、补拍 | 直接用（S） |
| 05 押金核算 | `05-deposit.html` | `png/05-deposit.png` | UC-08、UC-09 | 4 统计块 + 对账表（主张/依据/证据/结论）+ 时效/协商步骤 | 直接用（S） |
| 06 争议材料包 | `06-dispute.html` | `png/06-dispute.png` | UC-10~12 | 材料清单/完整度 + 事实时间线 + 文书草稿预览三栏 | 直接用（S） |
| 07 自主边界与数据设置 | `07-autonomy.html` | `png/07-autonomy.png` | UC-13、UC-14（M-22 记为 UC-11/13/14） | A0–A3 表 + 动作授权表 + 交接条件 + 数据/审计 | 直接用（S） |

### 3.2 设计系统要点（`SRS/mockups/DESIGN.md`，146 行）

- **参考锁定**：用户提供的 shadcn/ui 风格「clinical blueprint on frosted paper」；不使用 Refero MCP（当时环境未配置）。
- **Token**：canvas `#f5f5f5`、paper `#ffffff`、surface-alt `#fafafa`、ink `#0a0a0a`、mid-gray `#737373`、hairline `#e5e5e5`、ember `#e7000b`（仅删除/禁用）。
- **字阶 8 档**：12/14/16/18/24/30/36/48；400/500/600 三种字重；统计数字 48px tabular-nums。
- **形状**：按钮/输入/徽章 18px 圆角、卡片 24px、嵌套 10px、小件 6px；卡片轻阴影，按钮无阴影。
- **版式**：240px 侧栏 + 1280px 主内容（1600px 画布）；页面左右 40px、卡片间距 24px、卡内 20px。
- **组件**：主/次/outline/quiet 按钮、三态 Badge、Seg 切换、表格（数字右对齐）、进度条、开关、文档卡；**风险等级不依赖颜色**（实心/浅灰/描边 + 文字）。
- **质量门**：无渐变/彩色阴影/emoji/第二强调色；对比度验证（正文 ≈20:1、灰字 ≈4.8:1）；`prefers-reduced-motion` 已实现（`mockup.css:299`）。
- 以上可直接作为 Part II「UI/UX Design」的设计系统章节与前端实现约束。

### 3.3 复用判断与硬限制

| 维度 | 结论 | 证据 |
|---|---|---|
| 视觉基线 | **可直接复用**：七屏 + token 已构成完整 monochrome 设计系统 | `DESIGN.md`、`mockup.css` |
| 响应式 | **不可直接复用**：`html,body{width:1600px;height:1000px;overflow:hidden}`，7 个 HTML 均无 viewport meta，无 JS | `SRS/mockups/mockup.css:44,49`；`grep "<script"` = 0 |
| 实际视口 | 桌面 1600×1000，导出 @2x（3200×2000） | Pillow 实测七张 PNG |
| 与 SRS 口径 | SRS 8.1 称"移动优先，375 px 起单列"；实现是桌面定宽 | `SRS/src/sections/08-mockups.md:7` vs `mockup.css:44` |
| 交互能力 | 静态单帧；空/加载/错误/无权限/低置信状态只在 Ch.8 文字描述，没有可视化 | `08-mockups.md` 各屏"状态与需求"段 |
| 覆盖用例 | 覆盖 13/16 UC；缺 **UC-01 登录/授权**、**UC-15 规则库治理**、**UC-16 顾问工作台** | 表 8-1 并集 |
| 免责与 A0–A3 | 每屏底部固定免责、对外动作标"需确认/不代提交"、07 屏 A3 锁定 | `mockups/README.md:36-40` |

### 3.4 缺失的 UI/UX 内容（Part II 必补）

1. **User flow 图**：四段主流程 + 人工交接的端到端用户流程（现有只有活动图与旅程图，不是界面级 flow）。
2. **角色屏**：UC-01 登录/隐私同意、UC-15 规则发布台（可能设计为 Git/CI 而非 UI，需决策）、UC-16 法律顾问工作台。
3. **移动端/响应式方案**：至少给出 375 px 关键屏的设计决策（可只做 2–3 屏 + 响应式规则）。
4. **状态与异常可视化**：空/加载/错误/无权限/低置信五态的界面证据（Ch.8 只有文字）。
5. **可用性验证与 Part II 的衔接**：8.9 的 5 人测试计划可直接继承，但需标注"设计阶段未执行、待 Part III 验证"。

---

## 4. 工具链能力与复用点

### 4.1 脚本清单

| 脚本 | 实际能力 | 对 Part II 的复用点 | 改造量 |
|---|---|---|---|
| `tools/md2docx.py` | Markdown→A4 Word：封面、静态目录行、表格（9pt/表头底纹/跨页重复）、图片三根路径回退、引用框、`<!-- landscape -->` 横排分节、页眉页脚、`--pdf-out --pdf-font-map auto` 字体替换、`--report-json` 构建报告、`--index-pdf` 页码索引 | **Part II 设计文档主渲染器**，几乎不用改 | S |
| `tools/build_fallback.py` | SRS 专用：固定章节合并顺序→两遍目录（H1+H2）→md2docx→LibreOffice PDF→输出 v2.0 命名 | 作为 `build_design.py` 的模板（换文件清单/输出名/元数据） | S–M |
| `tools/check_srs.py` | SRS 结构自检 14 项：11 章、≥16 UC、≥5 详规、≥4 活动图、术语、原型、文献注释、AI 六项、图片存在、puml 已渲染、TODO、交叉引用 | 自检方法论可复用；检查项需整体替换为 Part II 交付物清单 | M |
| `tools/render_puml.sh` | 批量 `.puml`→PNG（smetana 免 Graphviz、绝对输出目录、`--only`/`--out`/`--check`、失败非零退出） | **直接用于新架构图渲染** | S |
| `tools/render_html.sh` | Chrome headless HTML→PNG（默认 1600×1000、可 2x、file:// 支持、临时 profile 清理、尺寸校验） | 直接用于 mockup 截图与 HTML 图（如 journey/flow） | S |
| `tools/render_svg_pdf.sh` | 多页 A4 SVG → A4 PDF（Chrome print-to-pdf，页数校验） | 可直接用于幻灯片/单页图的 PDF 化 | S |
| `tools/polish_docx.py` | docx 排版统一：项目符号改序号、首行缩进、段距/行距、孤行控制、题注同页 | 直接复用 | S |
| `tools/make_submission_zip.sh` | 生成 `dist/`：主提交 4 件 + 建模源 zip + 补充 zip + 源码 zip + 提交说明 | 改文件清单/命名即可用于 Part II 提交包 | S |
| `tools/build_v11.py` | v1.1 历史构建器（Word COM + PyMuPDF） | 不用于 Part II | — |
| `tools/vendor/plantuml.jar` | PlantUML 1.2025.4 本地 jar | 可直接用，但**未入库**（`.gitignore` 含 `tools/vendor/`） | — |

### 4.2 复现环境与注意事项（来自 `tools/README.md`）

- 依赖：Python 3 + python-docx、LibreOffice（macOS 需 `HOME="$PWD/.tmp/home"`）、Poppler、Chrome、Java + PlantUML jar、思源宋体/黑体。
- 已知坑：PlantUML `-o` 相对路径是相对输入文件目录；宽表用 `<!-- landscape -->`；表格 ID 列有专门最小宽度算法防断行；页眉右侧用 1×2 无框表格实现（LibreOffice 忽略制表位）；`check_srs.py` 是 SRS 专用，不要直接当 Part II 验收器。
- **可复现性缺口**：`SRS/models/MODELLING.md:212` 称"jar 已随仓库提供"，但 `.gitignore` 排除了 `tools/vendor/`、`dist` 源包也不含 jar → 干净 clone 无法离线重渲染 PlantUML，Part II 提交时须说明下载方式或随包附 jar。

---

## 5. AI 工件与评审资产

### 5.1 AI 工件（`SRS/ai-artifacts/`）

| 资产 | 内容 | 对 Part II 的用途 |
|---|---|---|
| `README.md` | 工件清单 + 工作流结构：v1.1 = Lead + 7 工作流；v2.0 = Lead + 4 并行重写 + 1 独立 QA | **"Lead + 专业分工 + 独立 QA"可直接复刻为 Part II 协作模式** |
| `prompts/01-shared-canon.md` | 共享事实底座与章节方案任务书 | 模板可复用（换设计事实底座） |
| `prompts/02-lead.md` | 主线/统稿角色 | 角色任务书模板 |
| `prompts/03-toolsmith.md` | 构建管线角色 | 工具链任务书模板 |
| `prompts/04-strategist.md` | 第 2/3/4 章与附录 G | 需求/战略素材 |
| `prompts/05-modeller.md` | 第 5 章与附录 C/F（图/流程/故事） | 建模流程模板 |
| `prompts/06-spec.md` | 第 6/7 章与附录 A/B/D | NFR/需求模板 |
| `prompts/07-mockups.md` | 第 8 章与 7 屏原型 | UI/UX 任务书模板 |
| `prompts/08-idea.md` | IDEA v2 | 前序材料 |
| `prompts/09-reviewer.md` | 独立评审 | **Part II 独立 QA 任务书可直接改写** |

> 说明：以上为"任务书整理版"，不是逐字聊天记录（`SRS/ai-artifacts/README.md:18`）。Part II 的 AI 反思应披露真实使用（工具、贡献、局限、核验方式），不能照抄 Part I 内容。

### 5.2 评审资产与结论

| 资产 | 结论摘要 | 对 Part II 的价值 |
|---|---|---|
| `SRS/review/audit-v1-findings.md`（264 行） | 对 v1.1 定位 74 项不一致（严重 16 / 中 31 / 轻 27），含"转人工"11 项严重问题；给出逐条位置与建议 | **不一致清单方法论**（ID/位置/原文/问题/建议）可直接用于 Part II 自查 |
| `SRS/review/audit-v2-report.md`（413 行） | 首轮 20 FAIL + 5 构建 + 2 PENDING；最终复验 0 阻断，"可提交（建议）"；残留 R-01~R-08 为建议项 | 评审流程（内容/数字/编号/构建/禁用词/视觉抽查）是 Part II QA 的模板；**但其页数/残留状态写于 10-29，须按 11-09 现状重核** |
| `SRS/archive/previous/review/`（8 篇） | 旧版独立评审、100 分制 rubric、合规检查清单、合并评审、待确认清单 | rubric 与 checklist 可改造成 Part II 的 design review rubric |

### 5.3 可复用的方法论（三条）

1. **事实底座先行**：先定 canon（身份/数字/术语/编号），再并行写作；Part II 应新编 `design-canon`（架构组件名、接口名、图号、技术选型、ADR 编号）。
2. **机器检查 + 人工审计双轨**：check_srs（结构）+ audit（一致性）在 Part I 把问题压到 0 阻断；Part II 需要对应的 `check_design.py` 与独立 QA。
3. **可执行验证**：PlantUML 实际渲染、7 屏截图、docx→PDF 逐页核对；Part II 的架构图必须真的渲染出来并目检，不能只交源码。

---

## 6. 其他高价值但易被忽略的资产

### 6.1 归档区附录 C–H（v1.1，`SRS/archive/previous/`）

> 这些文件**不在 SRS v2.0 提交范围**（v2.0 明确"附录只留 A/B"，canon §8 禁用附录 C–H 与 BR-xx/旧编号），但仍在磁盘与 git 中，是 Part II 最快的内容种子。

| 文件 | 行数 / 内容 | Part II 用途 | 重基风险 |
|---|---|---|---|
| `C-data-dictionary.md` | 422 行 / **21 实体**，含字段类型、PK/FK、关系主线、六组分组（A 账户案件、B 合同规则、C 风险、D 存证、E 核算、F 争议运营） | **class diagram / domain model 的直接种子**；可反推聚合与仓储边界 | 高：NFR 编号（如 NFR-PR-04）、部分术语与 v2.0 不同；需逐项对照 48 FR/34 NFR |
| `D-business-rules.md` | 46 行 / 20 条 BR-01~20 + 9 类风险卡 RC-01~09，含法条依据 | 规则引擎/规则库设计、风险卡类型（架构中的规则服务） | 高：**BR-xx 编号被 v2.0 canon 禁用**，内容可复用、ID 必须重映射或删号 |
| `E-risk-register.md` | 39 行 / R-01~R-13 项目级风险（概率×影响、应对策略、触发信号、负责人） | 「Architectural risks / Open issues」的种子 | 中：项目风险≠架构风险，需增补技术/架构级风险 |
| `F-agile-artifacts.md` | 341 行 / Story Map、9 Epic、**36 用户故事 + 8 enabler**、Gherkin、DoR/DoD、INVEST | 需求精化、use-case realization 场景、Design Summary 的 backlog 背景 | 中：US/EN 编号非 v2.0 体系，不能直接引用 |
| `G-personas-journey.md` | 96 行 / 3 个合成画像 + 7 阶段旅程 + 共情地图 + 到 UC/NFR 的追溯 | **UX persona + journey + user flow 的直接素材** | 低–中：画像为合成，需在 Part II 标注"非真实受访者" |
| `H-feedback-changes.md` | 83 行 / 反馈吸收日志、13 条变更、15 条评审修复、**8 条未决事项 O-01~O-08** | 「Updated Requirements 变更日志」与「Open Issues」的写法模板/素材 | 中：写于 10-23，部分未决项已关闭或口径变化 |

### 6.2 IDEA v2 第 3 页：仓库中唯一的容器级架构

- 文件：`IDEA/v2/page3.svg`（12.6 KB，矢量可编辑）+ 文字源 `IDEA/v2/idea-brief-v2.md` §5（`IDEA/v2/idea-brief-v2.md:69-81`）。
- 已含内容：租客 Web/小程序 → API 网关（FastAPI，鉴权/限流/审计）→ 本地脱敏 → agent 编排器；四个工具服务（合同解析 PaddleOCR+LLM、规则引擎、存证服务、核算与文书）；数据层（PostgreSQL、对象存储、版本化规则库、标注回归集）；边界外（LLM 供应商、短信/邮件、12315/调解/律师人工通道）；私有部署与"仅脱敏文本出域"边界。
- 价值：**可直接派生 C4 L2 container 图**，是 Part II「logical architecture」最省力的起点。
- 局限：它是 A4 海报的一部分（图例/版式面向 ideation），不是标准 C4/UML 图；无组件责任清单、无接口契约、无部署节点、无替代方案与 trade-off；技术栈在 SRS 正文中完全未出现。**必须重绘，不能整页截图当架构图。**

### 6.3 `_shared/` 三件套

| 文件 | 行数 | 内容 | 用途 |
|---|---|---|---|
| `SRS/_shared/v2-canon.md` | 314 行 | 身份、问题证据、用户边界、四段 MVP、16 UC、agent 边界、关键指标、路线图、**技术栈（§4.9：React+TS、Python FastAPI、PostgreSQL+对象存储、PaddleOCR、Docker Compose、Redis+Celery、YAML+Git、pytest+Playwright）**、法规依据、术语、人工交接口径、A0–A3、编号规范、图表分配、文件所有权 | **Part II 事实底座与术语/编号的起点**；技术栈是唯一成文的选型线索，但"不展开设计"，需补替代方案与 ADR |
| `SRS/_shared/brief.md` | 327 行 | Part I 作业拆解、章节方案、写作规范、图表约定 | 设计文档大纲可参考其"每章必须回答的问题"结构 |
| `SRS/_shared/outline.md` | 291 行 | v1.0 章节级 outline（含 7.7 可维护性中的 ADR、semver、feature flag、可观测性等线索） | 可改造为 Part II design outline 模板 |

### 6.4 品牌、提交包与其他

| 资产 | 路径 | 用途 |
|---|---|---|
| 品牌资产 | `brand/`（14 文件：12 PNG + preview.html + README） | 幻灯片/文档封面/原型品牌位（现七屏已用 Page Shield 图标） |
| 提交包脚本 | `tools/make_submission_zip.sh` + `dist/` 8 文件 | Part II 提交包模板（需改文件名/版本号/文件清单） |
| 课程讲义 | `course/lectures/` 6 个 PDF（未入库）：1 课程导论、2 项目与敏捷、3 敏捷需求、4 OOAD/UP/UML、**5 Moving into Design**、**A Glimpse of Building an Agent** | Part II 方法指导；Lead 已提取文本 `.tmp/design-analysis/l5-design.txt`（446 行）、`lA-agent.txt`，并把 lecture 5 的 p10/11/17/18/20/21/24 截图到 `.tmp/design-analysis/ocr/`（架构定义、架构实践、架构决策要素、ADR 示例、Agile Architect、Architecture 0 视图） |
| 作业原文 | `System Analysis & Design Assignment_2.pdf`（3 页） | 9 项交付物与 A/B 说明；Lead 已提取 `.tmp/design-analysis/assign2.txt`（130 行） |
| 提取工作区 | `.tmp/design-analysis/`（assign1/assign2/l1/l3/l4/l5/lecture A 文本 + ocr 截图） | 非交付物、已 gitignore；供队友快速查阅 |

### 6.5 课程材料给出的 Part II 方法清单（来自 lecture 5 / A）

- **架构定义**：架构 = 难以更改的决策；组件/连接件/约束/质量 trade-off；设计 = 框架内结构；Agile = design just enough, just in time（`l5-design.txt:47-56`）。
- **架构决策**：结构、跨功能特性、依赖、接口、构造技术；用 spike 低成本试探；**ADR 示例**（`l5-design.txt:97-121`，截图 `ocr/l5p18-18.png`）。
- **架构视图**：Architecture 0 五视图——subsystems/components、concurrency/resource、distribution、dependability、deployment（`l5-design.txt:173-181`，截图 `ocr/l5p24-24.png`）。
- **建模**：C4（context/landscape/component/dynamic view）、常见架构风格（N-Tier、微服务、事件驱动、Web-Queue-Worker、Hexagonal、Microkernel）、DDD、API 设计（`l5-design.txt:182-390`）。
- **Use-case realization**：Identify objects → allocate responsibilities → model messages → describe processing → model class relationships；产出 sequence/communication + class diagrams（`l5-design.txt:306-329`）。
- **agentic 设计题**（lecture A）：Spec vs chat 的事实源、Model+Harness、context 工程、agent 责任分离、orchestration 拓扑（pipeline/supervisor/swarm）、验证/恢复/成本/权限边界（`lA-agent.txt:44-65`）。
- 这些正好对应 Assignment 2 A/B 的评分点，可直接用作 Part II 的章节骨架与评审 checklist。

---

## 7. Part II 关键关注点覆盖度评估

> 覆盖度 = 现有资产对 Part II 该关注点的直接支撑程度（● 强 / ◐ 部分 / ○ 缺失），依据列给出处。

| # | Assignment 2 关注点 | 现有资产 | 覆盖度 | 缺口 |
|---|---|---|---|---|
| 1 | Logical architecture（子系统/组件/职责/关系） | M-01 上下文、M-12 时序中的 6 个参与者、SRS 5.1/5.6 边界、IDEA 第 3 页容器图 | ◐ | 无 C4 L2/L3 或组件图；无组件责任清单与接口 |
| 2 | Deployment architecture（运行时环境/节点/分布） | SRS 7.1 提及"试点单节点私有部署"、7.3.4 出域边界；canon §4.9 提 Docker Compose | ○ | 无部署图、无环境划分、无网络/信任边界、无容量与伸缩设计 |
| 3 | Technology architecture（语言/框架/平台/模型 + 替代方案） | canon §4.9、IDEA §5；SRS 正文无技术栈 | ◐ | 有成文选型但无版本、无替代方案对比、无选型理由（ADR） |
| 4 | Key decisions / ADR | 隐含决策散落于 SRS（规则引擎+LLM、本地 OCR、A0–A3、8 工具白名单） | ○ | 无决策日志/ADR；无 alternatives、consequences、status |
| 5 | Quality attributes（优先级 + 架构如何满足） | SRS 表 7-1/7-2/7-3/7-4/7-5/7-6/7-7：34 条 NFR 全量化 | ●（需求层） | 无质量属性场景（6 要素）、无架构战术/模式映射、无 QA 与组件的对应 |
| 6 | Architectural risks（关键风险 + 缓解） | SRS 3.2 SWOT、4.6 降级、归档 E 风险登记册 R-01~R-13 | ◐ | 无架构级风险（技术债、供应商锁定、单点、数据一致性、隐私边界）；无失效模式分析 |
| 7 | System-level diagram（≥1 张 + 叙事） | M-01（上下文）；IDEA page3（容器级） | ◐ | 可作为 L1；**L2+ 必须新建** |
| 8 | Agentic concerns（角色/工具接口/memory/state/orchestration/guardrails/人在回路/自主等级） | 5.6 节（8 工具白名单、≤8 步、≤60k token、不可信数据）、7.3.3 自主性、7.3.4 出域、附录 B 13 条、M-05/M-12 | ◐ | 角色/护栏/自主等级强；**tool schema、memory/state、planner/executor 结构、context 管理、失败恢复状态机缺失** |
| 9 | Design models（domain/structural/interaction） | UC 模型、活动图、M-12 时序 | ◐ | 无 class diagram、无 domain model、无对象职责分配、只有 1 张时序 |
| 10 | Privacy / egress architecture（数据出域与信任边界） | SRS 7.3.4 + 表 7-7（数据出域规则） | ◐ | 只有规则表，无出域数据流图（Egress DFD）、无信任边界/网络分区图 |

**一句话**：Part I 把「要做什么、什么算合格」写得很好，但「系统由哪些部分构成、如何交互、如何部署、为什么这样选」几乎是空白——这正是 Part II 的主体工作量。

---

## 8. 差距矩阵：Assignment 2 九项交付物 × 现有资产

### 8.1 判定口径

- **已有**：现有资产可直接支撑交付，无需重写（最多重排版/换标题）。
- **部分可复用**：有素材，但需改写、重绘、重基或补缺。
- **缺失**：仓库中无可直接使用的素材，需从零创建。
- 工作量：S ≤2h / M 2–6h / L 6–16h（单人当量；含写作、绘图、校验，不含评审返工）。

### 8.2 九项主矩阵

| # | 交付物（作业原文） | 现有对应资产 | 判定 | 缺口说明 | 主要动作 | 量级 |
|---|---|---|---|---|---|---|
| 1 | **Design Summary（~500 words）**：Part I 以来的进展、变化及原因、当前状态 | SRS §2.7、`README.md`/`STATUS.md`、`交付说明.md`、audit 报告、`.tmp/design-analysis/assign2.txt` 要求 | 部分可复用 | 全部素材是 Part I 视角；Part II 的设计进展/变更理由/当前状态尚不存在 | 新写 500 words（英文或中英），引用设计决策与变更日志 | S |
| 2 | **Architecture and Key Decisions**：logical/deployment/technology + 理由 + ADR + 质量属性 + 架构风险 + ≥1 系统级架构图 + agentic 关注点 | M-01、M-12、SRS 5.6/7.3/7.1/7.3.4、附录 B、canon §4.9、IDEA page3 | 部分可复用 | 缺 L2/L3、部署图、技术选型理由/替代方案、ADR、QA 场景/战术、架构风险；agentic 的 memory/state/orchestration/tool schema 缺失 | 新绘 3–5 张图；写 8–12 条 ADR；写 quality attribute scenarios 与 tactics；写架构风险表；写 agent 设计章 | **L（20–30h）** |
| 3 | **Design Models**：domain/structural/interaction；class diagram（关键抽象/职责/属性）；interaction diagram（实现重要用例） | UC 图 3 张（M-02/03/04）、活动图 7 张（SRS 图中 5 张 + 补充 2 张）、M-12 时序 1 张、术语表、48 FR、归档 C 数据字典 | 部分可复用 | **无 class diagram、无 domain model、无组件图、无协作/时序（除 M-12）**；职责分配未做 | 以归档 C 的 21 实体为种子画 class diagram；画 3–5 张 use-case realization 时序图（UC-02/06/08-09/10-11/16）；补对象职责与接口 | **L（10–16h）** |
| 4 | **Updated Requirements**：Part I 需求精化 + 变更日志（改了什么、为什么） | 16 UC、48 FR、34 NFR、13 A-JR、表 5-5 追溯、SRS §2.7、归档 H 变更日志 | 部分可复用 | 需求基线齐全；**缺 Part II 视角的 refinements 与 change log**；设计暴露的冲突未记录（如"本机 OCR"歧义、顾问工作台缺失） | 建「Part I → Part II 需求变更」表（增/改/删/不变），每条给设计动因与影响；同步更新编号/追溯 | M（4–6h） |
| 5 | **UI and UX Design**：关键交互的界面原型 + 用户流程 | 7 屏 HTML/PNG、DESIGN.md、表 8-1、M-15 旅程、归档 G 画像 | 部分可复用 | 界面原型可直接用；**缺 user flow 图、移动端方案、UC-01/15/16 屏、五态可视化、Part II 设计说明** | 复用 7 屏 + 设计系统；补 2–4 张 user flow；补 1–3 屏关键界面（登录/顾问台/规则台按需）；写 UI/UX 设计决策 | M（6–10h） |
| 6 | **Open Issues and Risks**：未决问题、设计不确定性、留给 Part III 原型/PoC 验证的决策 | SRS §2.6 约束假设、§4.6 范围降级、归档 E 风险登记册、归档 H 的 O-01~O-08、audit 残留项 | 部分可复用 | 没有"设计级 open issues + Part III 验证清单" | 建 Open Issues 表（问题/影响/候选方案/验证方式/owner/截止）；建 Part III 验证项（对应关键决策） | M（3–5h） |
| 7 | **AI Tools Reflection**：AI 工具使用、贡献、局限、批判性评估 | SRS 第 11 章六段结构、`ai-artifacts/prompts` 9 份任务书、audit 报告 | 部分可复用 | 现有内容是 Part I 的；Part II 的 AI 使用（架构/建模/UI/文档）需重新记录与评估 | 复用六段框架与证据纪律，重写内容；保留成本/工时表结构，更新 Artifacts | S–M（2–4h） |
| 8 | **Annotated References（每条 200–300 words）** | SRS 第 9 章 6 条（每条注释 30–60 words） | 部分可复用 | 注释深度差 5–10 倍；缺架构/agentic 设计类文献（C4、ADR、ATAM/QA、DDD、agentic patterns） | 扩写 6 条到 200–300 words；新增 3–6 条设计类文献；每条说明"对设计选择的影响" | M（4–6h） |
| 9 | **Team member contributions**：分析/建模/设计/决策贡献 | SRS 第 10 章（角色 + 36/33/31 贡献表 + 声明） | 部分可复用 | 只有 Part I 贡献；Part II 的架构/建模/UI/决策分工未记录 | 复用表结构，重写 Part II 贡献明细与决策归属 | S（1–2h） |

### 8.3 九项之外的必做项（不交会直接扣分/做不完）

| 项 | 现状 | 说明 | 量级 |
|---|---|---|---|
| **6 分钟课堂展示 + 幻灯片** | **缺失**（仓库无 .pptx/.key/slides） | 作业要求 Week 9/10 展示、上课前上传 Canvas；可用 M-01/M-12/IDEA page3/七屏做素材，但需重新组织叙事与排版 | M（4–6h） |
| **Part II 文档壳与构建** | 部分（2026-11-09 14:41 队友已新建 `DESIGN/README.md`，690 行执行方案 v1.1；但 `DESIGN/src/` 提交稿骨架仍未建立） | 建议 `DESIGN/src/sections/*.md` + `build_design.py` + `check_design.py`；复用 md2docx；`DESIGN/README.md` 是并行方案，不是提交稿 | S–M（2–4h） |
| **图号/表号体系** | 缺失 | SRS 图号已被 Part I 占用；Part II 需新建图号（如 D-01）与图目录，避免冲突 | S（1h） |
| **提交包与命名** | 部分（make_submission_zip.sh 可改） | Part II 提交物清单、文件命名、Canvas 截止 11-20 19:00 | S（1h） |
| **独立一致性审计** | 部分（audit 模板可复用） | Part I 靠独立 QA 把 74→0 阻断；Part II 同样需要 | M（3–5h） |

### 8.4 专题：22 图「可直接用 / 需改造 / 完全缺失」

**可直接用（12 张）**

| 图 | Part II 中的角色 |
|---|---|
| M-01 | C4 L1 System Context（重绘为 C4 风格） |
| M-02/M-03/M-04 | UC 索引附录；use-case realization 的 UC 来源 |
| M-15 | UX journey / 用户流程叙事 |
| M-16~M-22 | UI/UX 界面原型主证据（7 屏） |

**需改造（8 张）**：M-05（→guardrails/handoff 设计图）、M-06/M-08/M-09/M-10（→use-case realization 场景，各派生 1 张时序图）、M-07（→失败/降级设计证据）、M-11（→规则发布流水线/CI 设计）、M-12（→design-level sequence，组件与接口命名）。

**完全缺失（必须新建）**

1. C4 L2 Container diagram（或 UML component diagram）。
2. C4 L3 Component diagrams（至少 agent 编排器 / 规则与评测 / 存证 三个子系统）。
3. Deployment diagram（客户端、API、worker、DB、对象存储、LLM 供应商、通知网关、时间戳服务、信任边界）。
4. Class diagram / domain model（21 实体种子 + 聚合/服务划分）。
5. State model（LeaseCase 生命周期、Handoff 状态、任务状态机）。
6. Use-case realization 时序/协作图 3–5 张。
7. Agent 设计模型：planner/executor 分离、tool interface（8 工具 schema）、memory/state、context 管理、失败恢复与降级、guardrails 分层。
8. Quality attribute scenarios（性能/安全/隐私/可靠性/可维护性/准确性，6 要素格式）+ 战术映射。
9. ADR / decision log（8–12 条）。
10. 技术架构与替代方案对比（LLM 供应商、OCR 引擎、规则引擎、队列、存储、部署形态）。
11. 数据出域数据流图（Egress DFD）/ 信任边界图：SRS 7.3.4 只有出域规则表（表 7-7），没有可视化的数据流与信任边界；隐私是产品差异化卖点，建议补一张。
12. Design Summary、Part II change log、Open Issues、Annotated References、Slides。

### 8.5 专题：七屏原型能否直接当 UI/UX 交付物？

**结论：能当"界面原型"基线，不能当完整的 UI/UX 交付物。**

| 交付要求 | 现有 | 判断 |
|---|---|---|
| Interface mockups（关键交互界面） | 7 屏高保真 + 设计系统 | ✅ 可直接用 |
| User flows（用户流程） | 只有活动图/旅程图；无界面级 flow | ❌ 需新建 |
| 关键交互覆盖 | 覆盖 4 段主流程 + 自主边界；缺登录、顾问台、规则台 | ◐ 需补 1–3 屏或说明范围 |
| 响应式/移动端 | 定宽桌面 1600×1000，无 viewport | ❌ 需补决策或移动稿 |
| 状态设计 | 文字描述完整，视觉证据缺 | ◐ 可选补 2–3 个状态帧 |
| 设计理由 | DESIGN.md 146 行 + Ch.8 每屏说明 | ✅ 可直接用（需转成 Part II 叙述） |
| 可用性验证 | 8.9 计划未执行 | ✅ 可标注为 Part III 验证项 |

---

## 9. 复用 / 改造 / 新建清单（含 S/M/L）

### 9.1 可直接复用（S，最多重排版/换标题）

| # | 资产 | 在 Part II 中的用法 |
|---|---|---|
| 1 | 七屏 HTML/CSS/PNG + `DESIGN.md` | UI/UX 界面原型与设计系统章节 |
| 2 | M-01 上下文图 | C4 L1 底稿（重绘/重标注） |
| 3 | M-15 旅程图 + 归档 G 画像 | UX journey / persona / user flow 叙事 |
| 4 | 16 UC + 5 详规 + 48 FR + 34 NFR + 13 A-JR + 表 5-5 | Updated Requirements 基线与追溯 |
| 5 | A0–A3、8 工具白名单、四类交接阈值、数据出域规则 | agentic 设计边界/护栏需求 |
| 6 | 18 条术语表 + `v2-canon.md` | 领域命名与口径统一 |
| 7 | `md2docx.py` / `render_puml.sh` / `render_html.sh` / `render_svg_pdf.sh` / `polish_docx.py` | 设计文档与图的生产 |
| 8 | `tools/README.md` 环境与排障知识 | 构建复现 |
| 9 | 第 11 章六段结构 + `ai-artifacts/prompts` 模板 | AI 反思与任务书 |
| 10 | 第 10 章角色框架 + 表 10-1/10-2 | 团队贡献表 |
| 11 | 归档 E 风险登记册、归档 H 变更日志/未决项 | Open Issues & Risks 素材 |
| 12 | `brand/` 品牌资产、`make_submission_zip.sh` 骨架 | 幻灯片/封面/提交包 |
| 13 | 讲义 lecture 5/A + Lead 提取文本/截图 | 设计方法与 agentic 设计问题清单 |

### 9.2 需改造（M）

| # | 资产 | 改造内容 | 量级 |
|---|---|---|---|
| 1 | M-05/M-06/M-07/M-08/M-09/M-10/M-11/M-12 | 从"需求流程"改造成"设计交互/组件协作"；命名改为设计元素（服务/接口/类） | M（合计 6–10h） |
| 2 | M-02/M-03/M-04 | 降为附录索引；或转成 use-case realization 的 UC 目录 | S |
| 3 | SRS 第 7 章 NFR | 转成 quality attribute scenarios（刺激/来源/制品/环境/响应/度量）并映射战术 | M（3–5h） |
| 4 | SRS 5.6 + 附录 B | 扩成 agent 设计章（角色/工具契约/记忆状态/编排/护栏/失败恢复） | L（8–12h，其中含新建） |
| 5 | 归档 C 数据字典 | 校验/重基为 v2.0 的 21 实体 class model；删除旧 NFR/术语引用 | M（4–6h） |
| 6 | 归档 D 业务规则 | 提取规则服务设计素材；**BR-xx 编号不得出现在 Part II** | S–M |
| 7 | 归档 F 敏捷工件 | 只取 Gherkin 场景作 use-case realization 输入 | S |
| 8 | IDEA page3 架构图 | 重绘为 C4 L2，并补组件责任/接口/部署边界 | M（4–6h） |
| 9 | SRS 第 9 章文献 | 每条扩到 200–300 words + 新增架构类文献 | M（4–6h） |
| 10 | SRS 11/10 章内容 | 按 Part II 实际重写 AI 反思与贡献 | S–M |
| 11 | 七屏原型 | 补 user flow、移动端决策、UC-01/15/16 屏（按需） | M（4–6h） |
| 12 | `build_fallback.py`/`check_srs.py`/`make_submission_zip.sh` | 复制改造成设计文档构建/检查/打包入口 | M（4–6h） |
| 13 | `v2-canon.md` | 新增 Part II canon（组件名、接口名、图号、ADR 编号、技术选型） | S–M |

### 9.3 需新建（M/L）

| # | 工作项 | 说明 | 量级 |
|---|---|---|---|
| 1 | ADR / decision log（8–12 条） | 每条：背景/备选方案/决策/理由/后果/状态/验证方式 | L（6–10h） |
| 2 | C4 L2 + L3 图（3–5 张） | Container + 关键子系统 Component；PlantUML 或 HTML | L（8–12h） |
| 3 | Deployment diagram | 节点/容器/网络区/信任边界/环境（dev/test/pilot） | M（3–5h） |
| 4 | Class diagram / domain model | 21 实体 + 聚合/领域服务；或精简为 10–12 个核心类 | M（4–8h） |
| 5 | 状态模型 | LeaseCase/Handoff/Task 状态机 | S–M（2–4h） |
| 6 | Use-case realization 时序图（3–5 张） | UC-02、UC-06、UC-08/09、UC-10/11、UC-16 | L（6–10h） |
| 7 | Agent 设计模型 | planner/executor、tool schema（8 工具）、memory/state、context、guardrails 分层 | L（8–12h） |
| 8 | 技术架构与替代方案 | 前端/后端/OCR/LLM/队列/存储/部署/可观测性；含 alternatives 与理由 | M–L（4–8h） |
| 9 | Quality attribute scenarios + 战术映射 | 6 类场景 + 每个场景对应的架构战术/组件 | M（4–6h） |
| 10 | 架构风险与缓解表 | 供应商锁定/数据一致性/隐私出域/单点/评测漂移/成本超限等 | S–M（2–4h） |
| 11 | Design Summary（~500 words） | 进展/变化/当前状态 | S（1–2h） |
| 12 | Part II 需求变更日志 | 增/改/删 + 动因 + 影响 | M（3–5h） |
| 13 | Open Issues + Part III 验证清单 | 未决项、候选方案、验证方式、owner、截止 | M（3–5h） |
| 14 | Annotated References（200–300 words × 6–10） | 扩写 + 新增 | M（4–6h） |
| 15 | 幻灯片（6 分钟）+ 讲稿 | Canvas 上课前上传 | M（4–6h） |
| 16 | User flows（2–4 张） | 四段主流程 + 交接 | M（3–5h） |
| 17 | 设计文档壳 + 构建/检查/打包 | `DESIGN/` 目录、图号体系、check_design.py | S–M（3–5h） |

### 9.4 工作量汇总与关键路径

| 工作流 | 估算 |
|---|---|
| A. 架构与决策（矩阵 #2 + 新建 1/2/3/8/9/10） | 30–50h |
| B. 设计模型（#3 + 新建 4/5/6/7） | 22–36h |
| C. 需求/摘要/Open Issues/文献/贡献（#1/#4/#6/#7/#8/#9） | 16–26h |
| D. UI/UX（#5 + 新建 16） | 9–15h |
| E. 文档、构建、打包、QA（新建 11/12/13/17 + 8.3） | 10–18h |
| F. 幻灯片（新建 15） | 4–6h |
| **合计（单人当量）** | **约 91–151h** |

> **产能对照**：SRS 记录团队产能 3 人 × 10 h/周 = 30 h/周（`SRS/src/sections/02-introduction.md:58`）。从 2026-11-09 到 11-20 约 1.5 周 ≈ **45 h**；即使按实打实的 30h/周 × 2 周 ≈ 60h，也低于上述估算。**结论：必须做范围裁剪**——优先保「系统级架构图 + ADR + class/时序 + 变更日志 + Open Issues + 幻灯片」，其余按 rubric 权重降级。
>
> 关键路径：**若展示在本周（Week 9），幻灯片与讲稿必须最先做**（素材已足够：M-01/M-12/M-05 + 七屏 + IDEA page3）；若展示在 Week 10，则可先做架构与模型，展示前 1 天做幻灯片。

---

## 10. 口径陷阱与风险提示（Part II 不要继承的错误）

| # | 陷阱 | 事实 | 建议 |
|---|---|---|---|
| 1 | "48 表" | 顶层 README/交付说明/SRS README 写 48 表；实测 SRS 源 44 个 Markdown 内容表（43 带题注 + 1 无题注）、PDF 43 个题注、DOCX 47 个表格对象 | Part II 引用前重新点算，或写"约 43 个带题注表" |
| 2 | audit-v2 的页数/残留状态 | 报告主体写于 10-29（§11 为 75 页旧构建）；当前交付为 11-09 重建的 74 页；R-02/R-07 等已被修掉 | 把 audit 当方法模板，不把 R 清单当现存问题 |
| 3 | 22 图 ≠ 22 张设计图 | 22 图 = 7 张 UI 原型 + 7 张活动图 + 3 张用例图 + 1 张上下文图 + 1 张时序图 + 1 张定位图 + 1 张甘特图 + 1 张旅程图；其中设计结构图为 0 | 在 Design Summary/答辩中明确"设计新图数量"，不要把 22 当设计成果 |
| 4 | "移动优先 375px" | SRS 8.1 如此宣称；七屏实现为 1600×1000 定宽、无 viewport、无 JS | Part II 要么补移动方案，要么在设计决策中显式说明"桌面优先、移动端待 Part III" |
| 5 | "本机 OCR"歧义 | SRS 2.3/FR-CR-01/7.3.4 说"本机/本地 OCR"；IDEA 第 3 页的 PaddleOCR 位于"本地/私有部署边界"内（服务端）；未明确是手机端还是私有服务器 | 这是 Part II 必须解决的架构冲突（影响部署图、隐私边界、性能预算），应写成 ADR |
| 6 | 归档 BR-xx / US-xx / 附录 C–H | v2.0 canon §8 明确禁用附录 C–H、BR-xx 编号 | 复用归档内容时只取语义，ID 全部重映射或删除 |
| 7 | SRS 图号复用 | SRS 已占用图 3-1/4-1/5-1~5-8/8-1~8-7；Part II 若沿用会撞号 | 新立 D-xx 图号 + 图目录 |
| 8 | dist/ 被 README 称为"不入库" | `.gitignore` 未包含 dist，`git ls-files dist` 显示 8 个文件都已跟踪；README 说法与仓库实际不一致 | Part II 提交包更新前先与 Lead 确认是否继续跟踪 dist |
| 9 | PlantUML jar 不可复现 | `tools/vendor/` 被 gitignore、dist 源包不含 jar；文档却称"已随仓库提供" | 在 Part II 提交说明写明下载方式，或把 jar 放入提交包 |
| 10 | SRS 已提交、不可回改 | Part I 已于 10-29 定稿；11-09 只做了 00-preface 重排的重建 | Part II 的需求变更写入自己的 change log，不要回改 SRS 造成版本混乱（除非 Lead 明确决定） |
| 11 | 07 屏 UC 映射不一致 | SRS 表 8-1 写 UC-13/14；MODELLING M-22 与 mockups/README 写 UC-11/13/14；8.8 正文又提 UC-13/14 | Part II 引用屏幕→UC 映射前先统一口径 |
| 12 | 归档 G 的画像为合成 | `G-personas-journey.md:3` 明确"不是真实受访者" | Part II 引用时必须保留该声明，避免评审误读 |

---

## 11. 建议的 Part II 工作分解（供 Lead 排期，不含决策）

| 顺序 | 工作流 | 具体产出 | 依赖 | 估算 | 备注 |
|---|---|---|---|---|---|
| 0 | 决策会（半天） | 架构风格、部署形态、OCR 位置、LLM 供应商策略、范围裁剪 | 本盘点 + 讲义 | 3h | 先解决"本机 OCR"歧义与技术栈取舍 |
| 1 | A. 架构 | C4 L1/L2/L3、部署图、技术架构、ADR 8–12 条、QA 场景、架构风险 | 决策会 | 30–50h | 可复用 M-01 + IDEA page3 + 附录 B |
| 2 | B. 设计模型 | class diagram（归档 C 种子）、状态机、3–5 张 use-case realization 时序 | A 的组件划分 | 22–36h | 可复用 M-06/08/09/10/12 的流程与参与者 |
| 3 | C. 需求与记录 | 变更日志、Design Summary、Open Issues、AI 反思、文献、贡献 | A/B 并行 | 16–26h | 需求基线已齐，主要是写 |
| 4 | D. UI/UX | 七屏复用 + user flows + 1–3 屏补齐 + 设计说明 | 需求基线 | 9–15h | 视觉已定，不要重做 |
| 5 | E. 文档与 QA | 设计文档构建、图号体系、独立审计、打包 | A–D | 10–18h | 复用 md2docx + audit 模板 |
| 6 | F. 展示 | 幻灯片 + 6 分钟讲稿 + 彩排 | A 的前半 | 4–6h | **若本周展示，提前到第 0 位** |

> 若时间不足，优先级建议：① 系统级架构图 + ADR + 技术/部署决策（作业权重最高）；② class + 1–2 张关键时序（Design Models 硬要求）；③ 变更日志 + Open Issues（易交付、显性得分）；④ 文献扩写与贡献（低风险补分）；⑤ 移动端/额外屏（可降级为 Open Issues 留给 Part III）。

---

## 12. 来源清单与核查记录

### 12.1 主要来源文件

| 文件 | 用途 |
|---|---|
| `.tmp/design-analysis/BRIEF.md`（48 行） | 阶段背景与输出规范 |
| `DESIGN/README.md`（690 行，2026-11-09 14:41 由队友新建） | Part II 执行方案；非 Part I 资产、非提交稿，本盘点只登记其存在、未评估其内容 |
| `README.md`、`STATUS.md`、`交付说明.md`、`SRS/README.md` | 交付件、规模、版本与缺口声明 |
| `SRS/src/sections/00-preface.md` ~ `11-ai-reflection.md`（13 文件，1,112 行） | SRS 全部章节内容与图表 |
| `SRS/src/appendices/A-ears-fr.md`、`B-agency-record.md` | 48 FR / 13 授权记录 |
| `SRS/models/MODELLING.md`（243 行）、`README.md`（60 行） | 22 图索引与说明 |
| `SRS/models/puml/*.puml`（12）、`png/*.png`（15）、`figs/*.html`（3） | 图源与导出图 |
| `SRS/mockups/DESIGN.md`（146 行）、`README.md`（40 行）、`mockup.css`（299 行）、`html/*.html`（7）、`png/*.png`（7） | UI 原型与设计系统 |
| `tools/README.md`（345 行）、`md2docx.py`、`build_fallback.py`、`check_srs.py`、`render_puml.sh`、`render_html.sh`、`render_svg_pdf.sh`、`polish_docx.py`、`make_submission_zip.sh` | 工具链能力 |
| `SRS/ai-artifacts/README.md` + `prompts/01~09`（9 文件） | AI 工件 |
| `SRS/review/audit-v1-findings.md`（264 行）、`audit-v2-report.md`（413 行） | 评审结论 |
| `SRS/archive/previous/C~H`（6 文件，1,027 行）+ `review/*`（8 文件） | 归档可复用资产 |
| `SRS/_shared/v2-canon.md`（314 行）、`brief.md`（327 行）、`outline.md`（291 行） | 事实底座与写作规范 |
| `IDEA/v2/idea-brief-v2.md`、`page3.svg`、`page4.svg` | 唯一架构线索与 AI 披露 |
| `brand/`（14 文件）、`dist/`（8 文件） | 品牌与提交包 |
| `course/lectures/`（6 PDF，未入库）与 `.tmp/design-analysis/{assign2.txt,l5-design.txt,lA-agent.txt,l5-pages.txt,ocr/*.png}` | 课程要求与设计方法 |
| `System Analysis & Design Assignment_2.pdf`（3 页） | 9 项交付物原文 |

### 12.2 实测核查记录（2026-11-09）

| 检查 | 结果 |
|---|---|
| `python3 tools/check_srs.py` | PASS 14 / WARN 0 / FAIL 0 |
| `pdfinfo SRS/LeaseGuard-SRS-v2.0.pdf` | 74 页，A4 595.3×841.9 pt |
| `pdfimages -list SRS/LeaseGuard-SRS-v2.0.pdf` | 17 张 |
| `pdfinfo SRS/LeaseGuard-建模文件-v2.0.pdf` | 26 页 |
| `pdfimages -list SRS/LeaseGuard-建模文件-v2.0.pdf` | 22 张 |
| SRS 源文图片引用 | 17/17 存在（相对 `SRS/` 根） |
| `MODELLING.md` 图片引用 | 22/22 存在（相对 `SRS/models/` 根） |
| SRS 源文 Markdown 表 | 44 个（43 带题注 + 1 无题注） |
| DOCX 表格对象 | 47 个（`python-docx`） |
| `models/png` / `models/puml` / `models/figs` | 15 / 12 / 3 |
| `mockups/html` / `mockups/png` | 7 / 7（PNG 均 3200×2000） |
| `ai-artifacts/prompts` | 9 |
| 全仓库 HTML mockup `<script>` | 0 |
| `mockup.css` 媒体查询 | 1（仅 `prefers-reduced-motion`） |

> 说明：本文件为只读调研产物，未修改仓库任何其他文件；所有数字均可按上表命令复现。若“48 表”等旧口径与本文冲突，以本文实测为准或重新点算。
