# 前端 ↔ 后端对接检查（2026-12-20）

> 触发：用户要求「拉取最新内容，检查我们前端怎么对接后端」。本文只做检查记录，**没有改代码、没有合并**。

## 0. 拉取结果（本地 `frontend` 分支）

| 项 | 结果 |
|---|---|
| `git pull --ff-only`（`origin/frontend`） | Already up to date，`frontend` = `origin/frontend` = `ba28ebf` |
| `git fetch --all --prune` | 仅 `origin/agent` 前进：`3e9c8c8 → ae7d518`（12 个提交）；`origin/main` 仍是 `3e9c8c8`；`origin/ui-v2` 已被删 |
| 与 `origin/main` 的关系 | `frontend` 的 merge-base 就是 `origin/main`（`3e9c8c8`），即我们的分支没有落后 main |
| 与 `origin/agent` 的关系 | 两边各自从 `3e9c8c8` 分叉：`agent` 带来「第五轮 物件选择与补证 / 材料追问 / 诉求排序」，`frontend` 带来 UI 2.0 + B2 + 人工复核工作台 |

**最新内容在 `origin/agent`，尚未合入 `frontend`。** 用 `git merge-tree --write-tree HEAD origin/agent` 预演，会冲突 15 个文件：

- `IMPLEMENTATION/contracts/AGENT.md`、`contracts/README.md`、`contracts/openapi.json`、`contracts/orchestration.py`
- `IMPLEMENTATION/leaseguard/schema.py`
- `IMPLEMENTATION/records.md`
- `IMPLEMENTATION/web/agent-check.ts`（自动可合）
- `IMPLEMENTATION/web/e2e/prototype.spec.ts`
- `IMPLEMENTATION/web/mock-agent.ts`、`web/mock.ts`
- `IMPLEMENTATION/web/src/AgentPanel.tsx`、`api.d.ts`、`ledger/Ledger.tsx`、`main.tsx`、`materials/Materials.tsx`、`review/Review.tsx`
- `IMPLEMENTATION/web/src/agent.css`（modify/delete：我们已删，agent 有改动）

## 1. 现在的对接链路

```
浏览器（React SPA，5170–5173）
   │ fetch("/api/v1" + path)  ← web/src/shared.ts :: request()
   ▼
Vite dev server（5170+idx）
   ├─ dev.py all/a/b/c：proxy /api、/docs、/openapi.json → FastAPI 127.0.0.1:(8010+idx)
   └─ dev.py frontend（--mode mock）：Vite 中间件 web/mock.ts :: mockApi()，不发 HTTP
```

- 端口：`all` 5170↔8010、`a` 5171↔8011、`b` 5172↔8012、`c` 5173↔8013；`frontend` 仅 5174（模拟）；`backend` 仅 8015（`create_app(stub_review=True)`，mode=all）；`agent` 是 CLI。
- 环境变量：`dev.py` 给 uvicorn/vite 注入 `LG_MODE`、`LG_API_PORT`；`LG_E2E=1` 时后端用临时 SQLite；`agent` 分支另加 `LG_E2E_OFFSET`（测试端口偏移）。
- 请求层（`web/src/shared.ts`）：相对路径 `/api/v1`，`cache: "no-store"`；有 payload 时 `POST` + `Content-Type: application/json`；**没有 Cookie / Authorization / CSRF**；非 2xx 读取 `{"code","message"}` 抛 `ApiError`；`json<T>()` 直接返回 JSON。
- 类型来源：`contracts/openapi.json` → `npm --prefix web run types`（openapi-typescript）→ `web/src/api.d.ts`；页面里用 `Schema["…"]` 取请求/响应类型，不手写接口类型。
- 状态约定（所有写接口都返回完整 `Case`，前端 `setCase` 覆盖）：
  - `inputRev`（核算依据版本）、`progressRev`（编排进度）、`reconVersion` / `confirmedVersion` / `rangeFen` 由服务端维护，前端只回传最新响应里的值，不自行推算；
  - 每个命令用新的 `crypto.randomUUID()` 作 `requestId`，重试复用原请求号（服务端回执表判 `request_conflict` / 幂等返回最新快照）；
  - `stale / integrity / unconfirmed / not_withdrawable / invalid_option / request_conflict` 会触发 `blocked` 停用旧按钮并提示「重新读取案件」；
  - 下载：`export` 拿 `downloadId`，再 `GET /downloads/{id}` 取 `text/plain` blob，前端 `a[download]` 触发保存（文件名 `LeaseGuard-v{reconVersion}.txt`）；
  - 图片：存证图走 `/api/v1/sample-photo`（合成地板照）；入口装饰图走 Vite 静态 `/media/*`（Pexels，见 `web/public/media/CREDITS.md`）。
- 各模式可用路由（`leaseguard/app.py`）：

| 路由 | a | b | c | all | mock |
|---|---|---|---|---|---|
| `GET /info`、`GET /cases/{id}` | ✅ | ✅ | ✅ | ✅ | ✅ |
| `POST /reviews` | ✅ | — | — | ✅ | ✅ |
| `POST /samples/{name}` | — | ✅ | ✅ | — | ✅（模拟） |
| `POST /cases/{id}/calculate`、`confirm`、`evidence`、`GET /sample-photo` | — | ✅ | — | ✅ | ✅ |
| `POST /cases/{id}/packets`、`.../export`、`GET .../downloads/{id}` | — | — | ✅ | ✅ | ✅ |
| `POST /cases/{id}/agent/actions` | — | — | — | ✅ | ✅ |
| `GET /advisor/handoffs`、`POST /cases/{id}/advisor/accept|answer` | — | — | — | ✅ | ✅ |
| **`origin/agent` 新增的物件/追问字段** | — | — | — | ✅（仅 agent 分支） | 仅 agent 分支的 mock |

## 2. 我们前端现在调用的端点（本分支）

| 方法 + 路径（`/api/v1` 前缀） | 调用处 | 说明 |
|---|---|---|
| `GET /info` | `main.tsx` | mode、examples、seeds → 驱动步骤、样例、模式徽标 |
| `POST /reviews` `{text}` | `review/Review.tsx` | 按文本新建案件 |
| `GET /cases/{id}` | `main.tsx` | 刷新 / 打开深链接 |
| `POST /samples/{name}` | `main.tsx` | b/c 模式载入上游样例 |
| `POST /cases/{id}/agent/actions` | `AgentPanel.tsx` | `resolve_deposit`、`request_handoff`、`withdraw_handoff`、`adopt_handoff` |
| `POST /cases/{id}/calculate` `{inputRev}` | `ledger/Ledger.tsx` | 首版核算 / 补证后重算 |
| `POST /cases/{id}/confirm` `{inputRev, reconVersion}` | `ledger/Ledger.tsx` | 确认当前版 |
| `POST /cases/{id}/evidence` `{inputRev, requestId, sourceChecked}` | `ledger/Ledger.tsx` | 旧版单张合成旧照归档 |
| `POST /cases/{id}/packets` `{inputRev, reconVersion}` | `materials/Materials.tsx` | 组装材料 |
| `POST /cases/{id}/packets/{packetId}/export` | `materials/Materials.tsx` | 三项核对后导出 |
| `GET /cases/{id}/downloads/{downloadId}` | `materials/Materials.tsx` | 下载 TXT |
| `GET /advisor/handoffs`、`POST /cases/{id}/advisor/accept|answer` | `advisor/AdvisorWorkbench.tsx` | 本分支新增，**origin/agent 后端没有** |

前端模拟（`web/mock.ts` + `mock-agent.ts`）在 5174 内存里复现上述端点与 Agent/复核状态；重启即清空，不连 FastAPI。

## 3. 最新 `origin/agent` 的后端/契约变化（对照我们的前端）

来自 `contracts/ITEMS.md`、`contracts/AGENT.md`、`leaseguard/schema.py`、`leaseguard/review|ledger` 的 diff：

| 变化 | 影响 | 我们前端现状 |
|---|---|---|
| `GET /info` 新增 `inventories`（lock/tile/fees/windows/empty/demo：`text/label/goal`） | 选择「按物件核对」样例 | 未读取；Review 只渲染 `info.examples` |
| `POST /reviews` 新增可选 `inventory`、`goal` | 建物件案、传优先诉求 | 只发 `{text}`；仍兼容旧样例，但无法建物件案 |
| `Case.inventory: Item[] \| null`；`Item` 含 `focus{ itemId, claimId }`、`name/location/samples/required/records/checkedSupport` | 物件选择、归档、核对 | 未渲染、未使用 |
| `Claim` 新增 `itemId`、`claimId` | 扣款与物件关联 | Ledger 仍以 `name` 作 key/展示，未用新字段 |
| `AgentState` 新增 `itemPlan`（`inventoryStatus`、`focus`、`sourceInputRev`、`refs`、`order`、`answers` 等）与 `guidance`（`status/source/tool/gap/finding/questions/nextTip`） | 前端需要「本次核对哪一项」+「材料追问」面板 | `AgentPanel` 未处理 |
| `POST /cases/{id}/agent/actions` 新增 `select_focus`（`{focus}` 或 `{focus:null}`）与 `answer_question`（`{questionId, answer:"available"\|"missing"}`，有物件时带 `focus`） | 选择/暂停物件、回答追问 | `Intent`/`Action` 没有，mock 也不支持 |
| `POST /cases/{id}/evidence` 变为 `Archive \| ItemArchive \| ItemCheck` | 物件材料归档 / 模拟人工核对 | 只发旧 `Archive`；注意**物件案上旧 Archive 会被后端 409 `invalid_focus` 拒绝** |
| 新错误码 `invalid_focus`、`invalid_record`（另有 `missing_inventory`） | 需要进入 `blocked` 列表并提示刷新 | 当前 `main.tsx` 的 blocked 列表没有这两个（agent 分支的旧 UI 已加） |
| `RecordRow`/`ItemPanel` 交互（expand、sourceChecked 勾选、归档/模拟人工核对、`能提供`/`暂时没有`） | 新 UI 功能 | 无 |
| `origin/agent` 旧式前端改动：`web/src/ItemPanel.tsx`、`mock-items.ts`、`mock.ts`、`mock-agent.ts`、`agent-check.ts`（checkItems/checkQuestions）、`e2e/agent.spec.ts` | 需要移植进我们的 B2 UI | 未合入 |
| 旧的单照片流程、`/calculate`、`/confirm`、`/packets`、export、download、`/agent/actions` 原动作 | 兼容 | 已对接，无变化 |

补充：我们分支新增的 `Handoff.answer/answeredAt/adoption/adoptedAt`、`AdoptHandoff`、`/advisor/*` 也**不在** `origin/agent` 的契约与后端里；若只把 agent 分支的代码拿来跑我们的前端，「人工复核工作台」会 404，`adopt_handoff` 会 422。这部分需要与后端、Agent 负责人对齐后一起合入主干。

## 4. 对接/合并建议（待确认后执行）

1. **以 `frontend` 为保留 UI 的一方**：`git merge origin/agent` 后，`contracts/` 取并集（agent 的 items/guidance + 我们的 Handoff 回填/采纳 + advisor 路由），再按 `scripts/contracts.py` 与 `npm --prefix web run types` 重新生成 `openapi.json` / `api.d.ts`（不手改）。
2. **后端取并集**：取 agent 分支的 `leaseguard/items.py`、review/ledger/materials/store/schema 改动；保留我们的 `leaseguard/review/advisor.py`、`app.py` 的 advisor 挂载、`review/bridge.py` 的 AdoptHandoff 分支；`review/actions.py` 需同时保留 agent 的 `first_request` 回执与新 `TenantAction` 校验。
3. **Agent 取并集**：取 agent 分支的 items/guidance/priority/provider/engine；保留我们 `agent/engine.py` 里的 `AdoptHandoff` 与 `agent/policy.py` 的 `update_handoff` 变更。
4. **前端把新功能接进 B2 布局**（不是把 B2 回退到旧样式）：
   - `Review.tsx`：样例区加 `info.inventories` 的物件清单胶囊（选中时填 text+goal，编辑文本则清空）、可选 `goal` 输入，POST 带 `inventory/goal`；
   - `AgentPanel.tsx`：新增 `ItemPanel`（选择/暂停、逐项 `details`、`sourceChecked` 勾选、归档/模拟人工核对）与 `Questions`（`能提供`/`暂时没有`、`status=outdated` 停用、`source/tool/gap/finding`），动作带上 `focus`；`inventory=[]` 时按钮显示「确认合同金额」；保持把新面板放在右栏顶部；
   - `ledger/Ledger.tsx`：`inventory` 存在时展示按物件进度；`inventory=[]` 时计算按钮禁用并显示「等待本案清单」；表格 key 用 `claimId ?? name`；
   - `materials/Materials.tsx`：缺口文案按 `inventory` 区分；
   - `main.tsx`：blocked 错误码补 `invalid_focus`、`invalid_record`；
   - `mock`：移植 `mock-items.ts`、`guidance` 样例与 receipt 处理，并与我们的 `adopt_handoff`/`/advisor/*` 合并；`mock-agent.ts` 支持 `AnswerQuestion`；
   - 测试：移植 `checkItems`/`checkQuestions` 及 agent 分支的 e2e 用例时，**都要在 goto 根路径后调用 `enter(page)`**（因为我们的进入界面会拦截首屏）；保留 entry/advisor/B2 相关 16 条用例。
5. 完成后全量验证：`pytest -q`、`ruff check/format`、`contracts/check.py`、`scripts/contracts.py --check`、`types:check`、`npm run build`、`test:frontend`、`e2e`、`isolated.py`（三层），并补做 375px 截图。

## 5. 当前结论

- 拉取完成：`frontend` 与 `origin/frontend` 同步；最新的 `origin/agent` 尚未合并（15 个冲突文件）。
- 现有前端对旧后端（含我们分支的 advisor 后端）对接完整，测试全过；对 `origin/agent` 的新接口**只兼容旧流程，不支持物件/追问**。
- 需要用户确认是否要现在做「合并 `origin/agent` + 把物件/追问接进 B2 前端 + 对齐 advisor 后端」这一整步（工作量中等偏大），还是只对齐接口文档/先保留检查结论。
