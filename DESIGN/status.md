# Part II 设计产物状态追踪（Artifact Tracker）

> 2026-11-09 · 状态：⬜ 未开始 / 🟨 写作中 / 🟦 初稿 / 🟩 评审通过 / ✅ 定稿
> 提交：2026-11-20 19:00 · 展示：下周（Week 10）

| # | 交付物（Assignment 2） | 文件 | 负责人 | 状态 | 预算 | 验收要点 |
|---|---|---|---|---|---|---|
| 1 | Design Summary（~500 words） | `src/sections/00-summary.md` | 成员1 | 🟩 | 1 页 / ≈900 中文字 | 变化有 why；当前状态；Part III 3 件事 |
| 2 | Architecture & Key Decisions | `src/sections/01-architecture.md` + `02-adrs.md` | 成员2（成员1审口径） | 🟩 | 8–10 页 + ADR 8–10 页 | 三视角 + 8 必答项 + 14 ADR + QAS + 风险 + agentic 9 项 |
| 3 | Design Models | `src/sections/03-models.md` + `models/**` | 成员3（成员2复核时序/状态） | 🟩 | 8–10 页 / 11 图 | 4 类图 + 4 顺序图 + 3 状态机 + 用具实现五步 + 工具契约 |
| 4 | Updated Requirements | `src/sections/04-requirements.md` | 成员1（成员2复核） | 🟩 | 4–5 页 | 13 条 CHG，每条「改了什么/为什么/影响/追溯」 |
| 5 | UI and UX Design | `src/sections/05-uiux.md` | 成员3 | 🟩（视觉待 D3 回填） | 4–5 页 | 7+3 屏 + 4 条流程 + 移动线框 + A1 确认点 |
| 6 | Open Issues and Risks | `src/sections/06-open-issues.md` | 成员2 | 🟩 | 3–4 页 | 15 条，每条 PoC 验证方法 + 成功判据 |
| 7 | AI Tools Reflection | `src/sections/08-ai-reflection.md` | 成员3（统稿：成员1） | 🟩 | 2 页 | 六项 + 纠错实例 + 人工判断 |
| 8 | Annotated References | `src/sections/07-references.md` | 成员3统筹（成员1/成员2各 3 条） | 🟩 | 5–6 页 | 10 条 ×200–300 words，写对设计的影响 |
| 9 | Team member contributions | `src/sections/09-contributions.md` | 成员1 | 🟩 | 1–2 页 | 分析/建模/设计/决策四类 + 36/33/31 |

## 三方向主责（详见 `DIVISION-OF-LABOR.md` v1.1）

- **A. 展示负责 · 成员1**：交付物 1/4/9 + 幻灯片/提交包/统稿；复核 05、06。
- **B. 前段模型负责 · 成员3**：交付物 3/5/7/8 统筹；复核 02 图、06 用户可见问题。
- **C. Agent 负责 · 成员2**：交付物 2/6 + agentic；复核 01、03 时序/状态、04 追溯。

## 主文档瘦身（D5 修订，2026-11-09）

- 背景：全量构建 124 页（正文 11.3 万字），超出 D5 ≤40 页上限；全量版已存档 `DESIGN/src/detail/`。
- 目标：主文档 38–42 页；各章预算见 task-12～15。
- 分配：成员2 压缩 01/02（≤7,500 字）；成员3 压缩 03（≤2,800 字）；成员1 压缩 04/06（≤4,500 字）；成员3 压缩 05/07/08/09（≤9–10 页）。
- 验收：`python3 tools/check_design.py` PASS，`python3 tools/build_design.py` 页数 ≤42，图 17/17 嵌入。

## UI 重设计工作流（D3）

| # | 工作项 | 文件 | 负责人 | 状态 | 说明 |
|---|---|---|---|---|---|
| U1 | 设计 brief 与约束 | `ui-redesign/README.md` | 成员1 | ✅ | 已建 |
| U2 | 参考调研 + 3 个候选方向 | v1 已归档 `.local/archive/ui-redesign-v1/` | requirements-digest | ❌ | 3 方向均被团队否决，清空 |
| U3 | 2 屏样张（风险清单 + 风险卡，含移动端） | v1 已归档 `.local/archive/ui-redesign-v1/` | assets-inventory(复用) | ❌ | 3×2 屏 + 状态带已出，团队不满意，清空 |
| U4 | 全量 7+ 屏重设计 | `ui-redesign/` | — | ⏸ | 暂停（2026-11-09 决定先收口其他交付物） |
| U5 | 回写 `05-uiux.md` 与新设计系统 | `src/sections/05-uiux.md` | 成员3 + Lead | ⏸ | 等 UI 重启 |

## 其他必做（不交会扣分）

| 项 | 负责人 | 状态 | 说明 |
|---|---|---|---|
| 封面 / 文档说明 | 成员1 | 🟨 | 团队名、版本、免责声明 |
| 设计模型文件 PDF（独立成件） | 成员2 + 成员1 | ⬜ | C4/UML/契约/图索引，≤30 页 |
| 幻灯片（11 页 + 3 备用） | 全员 | 🟦 | 材料见 `DESIGN/slides/`，按 `PPT-PROMPT.md` 制作 |
| `tools/check_design.py` | 成员1 | ⬜ | 九项/图号/ADR/CHG/QAS/OI/REF/数字白名单/禁用词 |
| `tools/build_design.py` | 成员1 | ⬜ | 由 `build_fallback.py` 改造，图/目录/PDF |
| 一致性审计（独立） | 全员交叉 | ⬜ | 数字、术语、A0–A3、图号、引用 |
| 课堂反馈处置表 | 成员1 | ⬜ | 展示后 24 h 内出 `review/feedback-disposition.md` |

## 依赖关系

- 01/02 依赖 `DECISIONS.md` D1–D4 确认（未确认前按推荐写，标 Status: Proposed）。
- 03 依赖 01 的限界上下文与 02 的 ADR 编号。
- 04 依赖 03 的领域对象（CHG-04/05 等）与 D1。
- 05 依赖 01 的确认点（A1）与 D3。
- 06 依赖 01 的风险表与 04 的变更。
- 07/08/09 最后写，等前面定稿。

## 里程碑

| 日期 | 里程碑 | 判定 |
|---|---|---|
| 11/10 | 决策冻结（D1–D10） | DECISIONS 状态改「已确认」 |
| 11/12 | 九项初稿齐 | 本表全部 🟦 |
| 11/13 | 内部评审 | 九项 + 12 易漏点逐条打勾 |
| 11/15 | 两件 PDF 初版 | 主文档 + 设计模型文件 |
| 11/17 | 幻灯片 v1 + 彩排 1 | 计时 ≤6:00 |
| 下周 | 课堂展示 | 全员、6 分钟、提前上传 |
| 11/18 | 机检 PASS | check_design 全绿 |
| 11/19 | 上传 | `dist/` |
