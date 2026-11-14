# Part II（Design）调研共享简报

> 供 4 名队友并行调研使用。工作目录：`/Users/huangsirsmacbookairm5/Public/code/project/system analysis and design`

## 1. 项目与阶段
- 课程：System Analysis and Design（同济大学，2026–2027 第一学期）。
- 项目：**租安 LeaseGuard** — 面向个人住宅租客的「租房合同风险审查与押金维权 agent」。
  MVP 四段：合同审查、入住存证、退租押金核算、争议材料；输出信息整理与风险提示，**不提供法律意见**。
- 已完成：Idea v2、SRS v1.0/v1.1（已提交，收到老师 3 点反馈）→ **SRS v2.0（2026-10-29 定稿）+ 独立《建模文件 v2.0》**（22 图）。
- 现在进入：**Assignment 2 = Part II: Design，占 30%**；课堂展示 Week 9 或 Week 10（6 分钟，全员在场，幻灯片须在上课前上传 Canvas）；最终提交截止 **2026-11-20 19:00**。
- 今天：2026-11-09（周一）。若 Week 10 = 11/16–11/20，则本周即 Week 9 —— **展示可能就在本周，需团队立即上 Canvas 确认排期**。

## 2. Assignment 2 的 9 项交付物（原文要点）
1. Design Summary（约 500 words）：Part I 以来的进展、变化及原因、当前状态。
2. Architecture and Key Decisions：逻辑架构 / 部署架构 / 技术架构 + 决策理由（决策日志或 ADR）+ 质量属性 + 架构风险 + 至少一张系统级架构图（C4/UML/SysML 等）+ **agentic 系统专属关注点**。
3. Design Models：领域/结构/交互模型；类图（关键抽象、职责、重要属性）、交互图（顺序/协作，实现重要用例）。
4. Updated Requirements：Part I 需求精化 + **变更日志**（改了什么、为什么）。
5. UI and UX Design：关键交互的界面原型 + 用户流程。
6. Open Issues and Risks：未决问题、设计不确定性、留给 Part III 原型/PoC 验证的决策。
7. AI Tools Reflection：AI 工具的使用、贡献与局限、批判性评估。
8. Annotated References（每条 200–300 words）：参考文献及其对设计选择的影响。
9. Team member contributions：每人贡献。

## 3. 课程偏好（讲义与本作业反复强调）
- 设计质量 > 文档篇幅；少而准、可指导实现、显式写出假设/权衡/弱点。
- 问题驱动：先理解问题与约束，再选方案；替代方案对比 + 为什么（要能讲清 trade-off）。
- 重「关键决策」而非所有决定；ADR/决策日志；敏捷架构 = just enough, just in time。
- 推荐但非强制：C4、UML、SysML、用例实现（use-case realization）；鼓励更高效的图形化表达。
- agentic 专属：agent 角色、工具接口、记忆与状态、编排（planner/executor 分离）、护栏（guardrails）、人在回路与自主等级。
- Part III 将用 agentic development 做原型/PoC 验证设计 → 本阶段要标出「哪些决策将被原型验证」。

## 4. 现有资产位置（重要）
- `SRS/LeaseGuard-SRS-v2.0.pdf` / `.docx`：SRS 提交版（11 章 + 附录 A/B，74 页，17 图）。
- `SRS/src/sections/*.md`：SRS 全部章节源文（02 引言、03 战略、04 路线图、05 用例、06 术语、07 补充规约、08 原型、09 参考、10 贡献、11 AI 反思）。
- `SRS/src/appendices/`：A = 48 条 EARS 功能需求（表 A-1~A-8）；B = 13 条授权记录（A1/A2/A3）。
- `SRS/models/`：`MODELLING.md`（22 图索引）、`README.md`、`puml/`（12 个 PlantUML 源）、`png/`、`figs/`。
- `SRS/mockups/`：7 屏 HTML/CSS/PNG + `DESIGN.md`（自制 monochrome 设计系统）。
- `SRS/_shared/v2-canon.md`：**唯一事实底座**（身份、数据、范围、术语、人工交接口径、图号表号分配、AI 使用披露）。
- `SRS/review/`：audit-v1-findings.md、audit-v2-report.md；`SRS/ai-artifacts/`：AI 提示词与工件说明。
- `tools/`：`md2docx.py`（Markdown→DOCX→PDF，含图片/目录/横排表）、`build_fallback.py`、`check_srs.py`（结构自检）、`render_puml.sh`、`render_html.sh`、`make_submission_zip.sh`。
- `course/lectures/`：1 课程导论、2 项目管理与敏捷、3 敏捷需求、4 OOAD/UP/UML、5 Moving into Design、A Glimpse of Building an Agent。
- 老师对 SRS 的 3 点反馈：缺独立建模文件；内容太多难读；前后不一致（转人工口径）。v2.0 已处置。

## 5. 输出规范（所有队友）
- **只写自己的输出文件**（`.tmp/design-analysis/<你的文件名>.md`）；**不得修改仓库其他文件**。`.tmp/` 已在 .gitignore。
- 输出用**中文**，技术名词保留英文；多用表格；每条结论尽量标注来源路径。
- 不要复述全文，只给「可供 Lead 做架构决策与排期」的浓缩结论；目标 300–600 行以内。
- 完成后用 `send_message` 给 `lead`：≤250 字摘要 + 文件路径 + 3–5 条最关键发现。不要粘贴全文。
