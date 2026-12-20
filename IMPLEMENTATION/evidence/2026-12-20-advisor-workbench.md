# 人工复核工作台闭环（2026-12-20）

> 范围：跨模块（契约 / 后端 / Agent 编排 / 前端），目标是把 Part II 里「顾问接单 → 回填 → 租客采纳」的**完整闭环**从"事件回放验证"推进到**可在浏览器里走通的本机原型**。
> 设计依据：`DESIGN/src/sections/02-adrs.md`（ADR-09 人工交接）、`DESIGN/src/sections/06-open-issues.md`、`docs/course-map.md#part-iii`。

## 1. 决策与备选

| # | 决策 | 备选 | 选它的理由与代价 |
|---|---|---|---|
| A | **回填内容 = 一段纯文本 `answer`**（≤2000 字，空白 422） | 结构化字段（建议/依据/风险等级） | 结构化的枚举与校验需要更多契约面；原型阶段先验证「顾问写下意见 → 租客逐项采纳」这条状态链。代价：不能逐条绑定到风险卡 |
| B | **采纳 / 不采纳做成租客的 `TenantAction`（A1）** | 作为顾问事件 `Event` 或自动生效 | 采纳是租客的决定，必须带 `runId/inputRev/progressRev` 版本校验；复用 `/agent/actions` 与既有回执表，语义与「A1 确认后执行」一致。代价：`TenantAction` 联合类型多一个分支 |
| C | **`outdated` 时旧意见与旧采纳一起失效**；重新申请会创建新的 `handoff` | 允许在旧 handoff 上直接重新回答 | 与「A1 绑定当前内容、内容变更后失效」一致；过期条目不接单、不回填、不可采纳，避免拿旧意见看新案件。代价：同一案会有多条历史 `handoff`，只保留最新一条在快照里 |
| D | **工作台只需 `GET /advisor/handoffs` 返回带任务的 `Case[]`**，不新建 DTO | 新建 AdvisorTask/队列模型 | 复用已生成的 `Case` 类型与 OpenAPI schema，前端零新增类型；代价：把整份 Case 暴露给顾问侧（本机原型无登录校验，这是已知边界） |
| E | **顾问命令独立成 `/advisor/*` 路由**，不混进 `/agent/actions` | 把顾问接单/回填作为 `TenantAction` 分支 | 角色语义不同（顾问 vs 租客），混用会让「租客不能替顾问接单」这条边界消失；测试里也已有把顾问事件发到 `/agent/actions` 会被 422 拒绝的历史断言 |

## 2. 契约与后端改动

- `contracts/orchestration.py`
  - `Handoff` 增加 `answer`、`answeredAt`、`adoption`（`adopted|declined`）、`adoptedAt`；
  - 新增 `AdoptHandoff` 租客动作（`action: "adopt_handoff"`, `handoffId`, `decision`），加入 `TenantAction` 联合；
  - `Event` 增加 `answer`（仅 `advisor_answered` 使用）；
  - `validate_action`：只有 `answered`、未过期、未被决定过的 handoff 才能采纳，否则 `Rejected("not_adoptable")`。
- `agent/policy.py`
  - `refer()`：过期手头不再合并原因，而是新建 `handoff`；
  - `update_handoff()`：`inputRev` 变化 → `outdated=true` 并清空旧采纳；`advisor_accepted` 接受 `pending|queued`；`advisor_answered` 需非空 `answer`（`missing_answer`）。
- `agent/engine.py`：`AdoptHandoff` 写入 `adoption/adoptedAt` 并记步骤。
- `leaseguard/review/advisor.py`（新）：`GET /api/v1/advisor/handoffs`、`POST /api/v1/cases/{case_id}/advisor/accept`、`POST /api/v1/cases/{case_id}/advisor/answer`；`advisor_receipts` 表做请求号幂等。
- `leaseguard/schema.py`：`AdvisorAccept` / `AdvisorAnswer`（`answer` 去空白后非空）。
- `leaseguard/review/bridge.py`：`_stub` 同步支持顾问事件与采纳（`backend` 独立开发模式）。
- `leaseguard/app.py`：`all` 模式挂载 advisor 路由。
- 契约产物：`scripts/contracts.py` 重新生成 `contracts/openapi.json`；`npm --prefix web run types` 重新生成 `web/src/api.d.ts`（未手改）。

## 3. 前端改动

| 文件 | 内容 |
|---|---|
| `web/src/AgentPanel.tsx` | 显示顾问回填内容与状态；`采纳复核意见` / `不采纳` 按钮（A1）；已采纳/未采纳/基于旧版的提示；过期时只保留「申请人工复核」入口 |
| `web/src/advisor/AdvisorWorkbench.tsx`（新） | `/?advisor=1` 顾问工作台：队列列表（案件号、状态、触发原因、依据版本）、接单、填写并回填意见、查看采纳结果、刷新队列 |
| `web/src/main.tsx` | 「顾问工作台 ↗」入口；`?advisor=1` 渲染工作台；`import.meta.glob` 排除 advisor 目录避免重复打包 |
| `web/mock.ts` / `web/mock-agent.ts` | 模拟模式补齐 `/advisor/*` 与 `adopt_handoff` 回放，供前端独立开发与用例使用 |

## 4. 验证

| 命令 | 结果 |
|---|---|
| `uv run --locked pytest -q` | **78 passed**（新增 `tests/test_advisor_flow.py` 2 条；`test_flow` 路由清单更新） |
| `uv run --locked ruff check .` / `ruff format --check .` | 通过 / 70 files already formatted |
| `npm --prefix web run build` | 通过（tsc + vite） |
| `npm --prefix web run test:frontend` | **15 passed**（新增 `advisor.spec.ts`：申请→接单→回填→采纳闭环） |
| `npm --prefix web run e2e` | **6 passed**（新增 `e2e/advisor.spec.ts`，真实后端联调） |
| `uv run --locked python scripts/isolated.py` | 全三层通过：frontend 15 / backend 18 / agent 34 |
| `uv run --locked python contracts/check.py`、`scripts/contracts.py --check`、`npm run types:check` | 通过 |
| 375px 顾问工作台 | 溢出 0 |

覆盖的关键分支（见 `tests/test_advisor_flow.py`）：

1. 租客申请 → 队列可见 → 未接单不能回填（409）；接单幂等、换参复用请求号 → `request_conflict`；空白回填 422；回填后租客未决定 → 错误 `handoffId` 不可采纳；采纳后重复决定 409；
2. 回填后输入版本变化（选押金）→ `outdated=true`、旧采纳清空；旧意见不可采纳、顾问不可再回填；重新申请生成新的 `handoff`。

截图（`evidence/frontend/screenshots/`）：`advisor-queue.png`、`advisor-accepted.png`、`advisor-answered.png`、
`tenant-answered.png`、`tenant-adopted.png`、`advisor-adopted.png`、`advisor-375.png`。

## 5. 边界与遗留

- **没有登录 / 角色 / 访问控制**：任何人打开 `/?advisor=1` 都能接单；`shared` 仍固定为 `false`，`GET /advisor/handoffs` 返回完整 `Case`（含合成原文与证据引用），仅限本机演示，不能当作真实授权设计。
- **没有真实顾问人**：接单、回填由本机页面操作，界面上写「本机模拟」；`accepted/answered` 不再只靠测试注入，但仍不代表有顾问服务。
- **48 小时 `escalated`** 仍只在事件回放中验证，没有后台定时器；通知/升级未做。
- **采纳不改变案件结果**：租客采纳只记录 `adoption`，不会自动改写区间、材料或合同；材料里暂不写入回填意见（后续若要可做，但会涉及材料版本语义）。
- 仅 `all` 模式（`dev.py all`）与前端模拟（`dev.py frontend`）有顾问接口；`a/b/c/backend` 固定样例模式没有该接口。
