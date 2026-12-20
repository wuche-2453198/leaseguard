# 彭浩 · Part III 前端工作规划

> 2026-12-20 · 分支 `frontend`（从 `main` @ `3e9c8c8` 切出）
> 依据：[DIVISION-OF-LABOR.md](../DIVISION-OF-LABOR.md)、[DEVELOPMENT.md](../DEVELOPMENT.md)、[course-map.md](../../../docs/course-map.md#part-iii)
> 角色：**前端**（租客全流程）。维护 `IMPLEMENTATION/web/src`、`web/mock.ts`、`web/frontend-tests`、`web/e2e`。

---

## 0. 我的边界

- **只改前端模块**；`leaseguard/`（后端）、`agent/`（Agent）、`contracts/`（共享契约）不动。需要改接口时先和后端对齐，再重新生成类型。
- 共享契约是 `contracts/review.py`；前端类型 `src/api.d.ts` 是生成物，**不手改**（`npm --prefix web run types`）。
- 只用合成数据；不提交真实合同/照片/密钥/数据库。
- 交付物里我主笔：**#1 Summary、#9 Contributions 汇总**，并负责 **#3 Prototype** 的前端部分与演示材料。

---

## 1. 现状基线（今天读代码的结论）

| 文件 | 已有 | 缺口（对照分工任务） |
|---|---|---|
| `src/review/Review.tsx` | 样例 chips、文本输入、审查按钮；结果区显示风险标签 / 规则版本 / 覆盖度 / 原句 / 押金 | ① 押金与月租没有分开表达 ② 风险只有一句标签，没有「含义 + 为什么」 ③ 待复核（review）没有强调「≠无风险」 ④ 缺押金时仍可点「审查并新建案件」，引导不够明确 |
| `src/ledger/Ledger.tsx` | 三笔扣款表（主张/金额/判断）、区间、计算/确认按钮、补证 checkbox + 归档、照片 | ① 没有把「押金 − 有依据 = 上限；上限 − 部分支持 = 下限」明细摆出来 ② 每项扣款的「当前依据」没有和上下限放一起 ③ 地板项「暂不计扣」只有一句泛泛的话，没有逐项解释 ④ 补证后旧确认的引导不够醒目 |
| `src/materials/Materials.tsx` | 区间、待补材料、nextAction 引导、组装、三项勾选、下载 TXT、文本预览 | ① 预览旁没有「核算版本 / 证据缺口 / 文件去向」 ② 过期响应处理依赖 `main.tsx` 的全局 `blocked`，不直观 ③ 确认项与「内容绑定、内容变则失效」的关系没讲出来 |
| `src/main.tsx` | 步骤条、`?case=` 深链、`history.replaceState`、`ApiError` 统一处理（stale/integrity/unconfirmed…）、错误条 + 「重新读取案件」链接 | 过期响应时「停用旧按钮」的视觉与文案需要强化 |
| 测试 | `frontend-tests/standalone.spec.ts`、`frontend-tests/agent.spec.ts`；`e2e/prototype.spec.ts`、`e2e/agent.spec.ts` | 缺「缺押金样例」「双页过期」「375px 长文本」的显式断言 |
| 证据 | 只有 `evidence/agent/` 与公共 evidence | **`evidence/frontend/` 还没建** |

> 已有验证（[three-layers.md](../evidence/three-layers.md)）：隔离后前端 2/2 组 Chrome 测试通过；完整仓库 45/45 Python 测试、4/4 组浏览器场景通过。

---

## 2. 任务清单

| ID | 任务 | 改哪 | 验收（通过条件） | 优先级 |
|---|---|---|---|---|
| **T1** | 审查页：押金与月租分开；风险卡 = 标签 + 含义 + 原句 + 规则版本 + 依据；待复核 ≠ 无风险；缺押金保留结果 + 明确回到输入 | `review/Review.tsx`（必要时 `style.css`） | 选**缺少押金**样例：原文与风险仍可查看，计算按钮停用，能回到文本输入 | P0 |
| **T2** | 核算与补证页：三笔扣款 + 支持程度 + 上下限 + 当前依据同屏；逐项计算明细；说明「地板项为什么暂不扣」；补证后清除旧确认并引导重算再确认 | `ledger/Ledger.tsx` | 押金 6200 → 6500：区间 4200–5000 变为 4500–5300；缺值不按零处理 | P0 |
| **T3** | 材料与恢复：预览旁显示核算版本 + 证据缺口 + 文件去向；逐项核对后才可下载；过期响应停用旧按钮 + 说明原因 + 重新读取案件并提示下一步 | `materials/Materials.tsx`、`main.tsx` | 两页同案：一页补证后，另一页再次导出显示过期原因；刷新后不保留旧勾选 | P0 |
| **T4** | 跨页与窄屏：保留案件链接、刷新读最新；375px 检查长原句/金额/下载；主按钮 ≥44px；桌面与窄屏无横向滚动 | 三页 + `style.css` | 1440 与 375 双尺寸走查通过，无溢出、无控制台错误 | P1 |
| **T5** | 测试与证据：补 `frontend-tests` / `e2e` 用例（缺押金、双页过期、375px、新版下载含新证据引用）；每条记录进 `evidence/frontend/` | 测试文件、`evidence/frontend/` | `npm --prefix web run test:frontend`、`e2e` 全绿；证据含输入/命令/输出/截图 | 贯穿 |
| **T6** | 交付物支持：#1 Summary 初稿、#9 Contributions 汇总、#3 Prototype 运行说明与截图、为 #6/#8 AI 反思供素材 | `docs/`、`IMPLEMENTATION/records.md` 等 | 汇报前可交；口径与 `course-map.md` 对应 | P1 |

### 三条联合验收场景（来自 DIVISION-OF-LABOR.md §联合验收）

1. **实际输入**：月租 6200、押金改 6500 → Agent 核对原句、后端 650000 分、前端上下限各 +300 元。
2. **旧版失效**：第二页组装并下载 v1；第一页归档旧照（不重算）；第二页重试导出、访问旧链接均被拒。
3. **恢复**：重算并确认 v2 → 重新组装、逐项勾选、下载；区间仍 4200–5000，文件含「入住旧照-01」。

---

## 3. 排期（倒排到 2027-01-01 19:00）

> 汇报在第 15 或 16 周（场次以 Canvas 为准）；按 **Week 15 就汇报** 准备，前三天必须出可演示路径。

| 日期 | 重点 | 产出 |
|---|---|---|
| 12-20（今天） | 分支、基线复跑、T1 开工 | 分支 `frontend`；现状截图进 `evidence/frontend/` |
| 12-21 | T1 收口 | 缺押金样例验收通过 |
| 12-22 | T2 收口 | 6200→6500 区间变化验收通过 |
| 12-23 | T3 收口 | 双页过期 + 新版下载验收通过 |
| 12-24 | T4 窄屏 + `all` 联调 + 走查 | 375/1440 走查记录 |
| 12-25 ~ 12-27 | T5 测试与证据补齐；汇报材料（演示脚本/截图） | 测试全绿、证据目录完整 |
| 12-28 ~ 12-30 | #1 Summary、#9 贡献；交叉复核 | 文档初稿 |
| 12-31 | 冻结、提交前检查 | 清单打勾 |
| 01-01 19:00 | Canvas 提交 | 九项 + 代码 + 设计文件 |

---

## 4. 命令与工作流

```sh
cd IMPLEMENTATION

# 前端独立开发（模拟接口）
uv run --locked python dev.py frontend            # http://127.0.0.1:5174
npm --prefix web run frontend                     # 只装 Node 也可

# 联调
uv run --locked python dev.py all                 # http://127.0.0.1:5170

# 检查
npm --prefix web run build
npm --prefix web run test:frontend                # 先停独立服务
npm --prefix web run e2e
uv run --locked python scripts/isolated.py frontend
```

- 分支：`frontend`（已从 main 切出）。
- 提交粒度：一个任务一提交；信息格式 `feat(frontend): …` / `test(frontend): …` / `docs(frontend): …`。
- 首次推送：`git push -u origin frontend`。
- 改到共享契约或需要后端配合时：先开 issue/群里对齐，别直接改 `contracts/`。
- 证据模板见 `IMPLEMENTATION/records.md` §1 实验表、§2 AI 辅助开发表。

---

## 5. 风险与前置

| 风险 | 应对 |
|---|---|
| 汇报周未定（W15 还是 W16） | 按 W15 准备；T1–T3 是演示主路径，先做完 |
| 前端页面目前较薄（各 2–3 KB），改动量大 | 优先改真实逻辑与状态，不先做视觉美化 |
| 后端接口可能变（`api.d.ts` 是生成物） | 改前对齐，生成后同步 mock 与用例 |
| 视觉风格 | 已定：采用 **shadcn/ui（Radix + Tailwind）** 作设计系统，页面参考 **Documenso**；见 [UI-DESIGN-CHOICE.md](UI-DESIGN-CHOICE.md)。LeaseLine 的 A1 闸机 / 追溯条作为行为需求保留 |
| 分工口径不完全一致（`STATUS.md` 仍写"三项职责均待认领"） | 跟团队确认；本计划按「彭浩 = 前端」写 |

---

## 6. 进度

- **2026-12-20 · T1 完成**：审查页改为 shadcn/ui 两栏卡片；风险卡五要素；缺押金告警 + 回到文本输入；待复核 ≠ 无风险。详见 [2026-12-20-t1-review.md](2026-12-20-t1-review.md)。
- **2026-12-20 · 设计系统落地**：Tailwind v4 + shadcn/ui（Nova/radix），品牌色板回填；旧样式隔离在 `legacy` 层。详见 [UI-DESIGN-CHOICE.md](UI-DESIGN-CHOICE.md)。
- **2026-12-20 · T2 完成**：核算与补证页改为 shadcn/ui 两栏；三笔扣款表 + 计算明细（上限/下限逐项公式）+ 地板项暂不计扣说明；补证后旧确认失效告警与重算引导。详见 [2026-12-20-t2-ledger.md](2026-12-20-t2-ledger.md)。
- **2026-12-20 · T3 完成**：材料与恢复页改为 shadcn/ui；预览旁显示核算版本 / 证据缺口 / 文件去向 / 通道；逐项确认后才可下载；过期响应停用旧控件并给出「重新读取案件」与下一步指引。详见 [2026-12-20-t3-materials.md](2026-12-20-t3-materials.md)。
- **2026-12-20 · T4 完成**：案件链接/刷新读最新状态、375px 三页无横向溢出、主按钮 ≥44px、长文本 `break-words`；新增 `crosspage-narrow.spec.ts` 2 条。详见 [2026-12-20-t4-crosspage-narrow.md](2026-12-20-t4-crosspage-narrow.md)。
- **2026-12-20 · T5 完成**：前端 13 条 Playwright 用例 + e2e 5 条全绿，isolated frontend 13 通过，ruff 通过；证据与复跑命令见 [2026-12-20-t5-test-evidence.md](2026-12-20-t5-test-evidence.md)。
- **2026-12-20 · T6 完成**：新增 [SUMMARY-draft.md](SUMMARY-draft.md)（#1）、[PROTOTYPE.md](PROTOTYPE.md)（#3）、[CONTRIBUTIONS-worksheet.md](CONTRIBUTIONS-worksheet.md)（#9，仅填前端、他人待本人填）、[AI-REFLECTION-material.md](AI-REFLECTION-material.md)（#6/#8）；`records.md` 补前端实验行、AI 辅助行与个人贡献（前端）。
- **2026-12-20 · 增补：申请人工复核对所有样例可用**：`web/mock.ts` 为普通样例也补 `AgentState`，与 `all` 模式对齐；新增 `handoff.spec.ts`；14 前端用例 / 5 e2e / 14 isolated 全过。详见 [2026-12-20-handoff-all-cases.md](2026-12-20-handoff-all-cases.md)。
- **2026-12-20 · 增补：人工复核工作台闭环**（跨模块）：契约加入 `answer/adoption` 与 `AdoptHandoff`；后端 `/advisor/handoffs|accept|answer`；前端 `/?advisor=1` 工作台 + 租客端采纳；pytest 78、frontend 15、e2e 6 通过。详见 [2026-12-20-advisor-workbench.md](../2026-12-20-advisor-workbench.md)。
- **2026-12-20 · 增补：UI 2.0「纸墨 · 薄荷」重新设计**：新设计 token、浅色顶栏、三步骤卡、图标化卡片、区间条、顾问工作台两列布局；删除旧 `style.css`/`agent.css`；15 前端用例 + 6 e2e + isolated 15 全过。详见 [2026-12-20-ui-redesign.md](2026-12-20-ui-redesign.md)。
- **2026-12-20 · 增补：B2 文档审阅台落地**：进入界面+幕布过渡（每会话首次）、三步骤迁入左栏、三页改「文档纸 + 右侧意见栏」、案件助手进右栏顶部、Pexels 配图入 `web/public/media/`；16 前端 / 6 e2e / isolated frontend 16 全过。详见 [2026-12-20-b2-doc-workbench.md](2026-12-20-b2-doc-workbench.md)。
- **2026-12-20 · 检查：拉取最新远程并对账前后端对接**：`frontend` 已与 `origin/frontend` 同步；`origin/agent` 前进 12 个提交（物件选择/补证、材料追问、诉求排序），尚未合入（预演 15 个冲突文件）；记录了现有代理/请求层/端点表与 agent 新接口差异，未改代码。详见 [2026-12-20-backend-integration-audit.md](2026-12-20-backend-integration-audit.md)。
