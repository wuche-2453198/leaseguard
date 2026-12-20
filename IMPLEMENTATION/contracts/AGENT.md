# Agent 联调约定 v1

统一从 `IMPLEMENTATION/` 启动。前端读 [TypeScript 类型](../web/src/api.d.ts)，后端读 [OpenAPI](openapi.json)，编排与后端共享 [Pydantic 类型](orchestration.py)。所有金额用整数分，时间用 Unix 秒。只输入合成信息。

| 开发方向 | 独立运行 | 可直接使用的内容 |
|---|---|---|
| 彭浩 · 前端 | `uv run --locked python dev.py frontend` | 5174 选“押金冲突”，用[样例](agent-fixture.json)调待办、暂缓、申请、撤回和核算。模拟服务保存在内存中 |
| 苏黄罡 · 后端 | `uv run --locked python dev.py backend` | 8015/docs 使用固定审查，实际执行 SQLite 事务、幂等检查和核算。按[三个命令](agent-actions.json)顺序调试 |
| Agent 编排 | `uv run --locked python -m agent --sample conflict --choose opt-2` | 不启动 Web 或存储，检查 `Decision` 和 `intent=calculate`。预期金额 650000 分 |
| 三方联调 | `uv run --locked python dev.py all` | 5170 页面连接 8010。读取实际文本，使用本地规则。独立模式不模拟全部风险策略，自动交接在此验证 |

## 一次可回放的 HTTP 操作

1. `GET /api/v1/info` 取 `examples.conflict` 的完整文本，以 `{"text":"…"}` 提交至 `POST /api/v1/reviews`。201 返回 `Case`。保存 `snapshot.caseId` 和 `snapshot.agent.runId`。待办未解决时，`review.depositFen` 为空，条款审查仍有结果。
2. 调用 `POST /api/v1/cases/{caseId}/agent/actions`。下列请求可直接选定第二个候选，替换真实的运行编号。暂不确定时不发请求。切换案件后清空选择。
3. 成功返回完整 `Case`。本例从 `inputRev=1, progressRev=1` 到 `inputRev=2, progressRev=3`，分别经历确认金额和核算完成两次状态变更。区间为 `[450000,530000]`。不要再发一次核算，也不能代替用户确认。
4. 用户看过结果后调用原有 `POST /api/v1/cases/{caseId}/confirm`，传 `{"inputRev":2,"reconVersion":2}`。补证后进入 v3，旧确认和下载失效，需要重算并重新确认。刷新用 `GET /api/v1/cases/{caseId}`。

```json
{
  "action": "resolve_deposit",
  "requestId": "pick-1",
  "runId": "example",
  "inputRev": 1,
  "expectedProgressRev": 1,
  "todoId": "deposit-1",
  "optionId": "opt-2"
}
```

同一接口也接受 `request_handoff`、`withdraw_handoff` 和 `adopt_handoff`（租客采纳 / 不采纳顾问回填：`{"action":"adopt_handoff","handoffId":"h-2","decision":"adopted"|"declined", …公共字段}`）。申请只传前五个公共字段，撤回再传当前 `handoffId`。若先申请再撤回，第三步选金额时进度为 3，核算后为 5。[顺序样例](agent-actions.json)中替换运行编号，每次都从最新响应读版本和对象编号。新操作用新请求号，网络重试复用原请求号和原参数。

| 字段 | 取值和使用约定 |
|---|---|
| `snapshot.agent` | 旧案允许为空。新案含 `runId/status/reasonCode/todos/steps/remainingSteps`。状态为 ready、waiting_user、reconciling、completed 或 failed。completed 只表示核算已确认 |
| `todos[]` | 读 `id/kind/message/blocks/options`。只有 resolve_deposit 需要选择候选。check_clause 提示核对，不单独阻止核算。supplement_deposit 需要补齐文本重新审查 |
| `options[]` | `id/amountFen/refs[]`。原句用 `text`，位置为 Unicode 码点的左闭右开区间 `[start,end)`。JS 定位时先用 `Array.from(text)`。同额多处保留所有出处。选定后保留 `selectedOptionId/selectedRefs` |
| `snapshot.inputRev / progressRev` | 前者随核算依据变化，后者随编排转移变化。前端提交时使用 `inputRev / expectedProgressRev`，不能自行推算。原 `nextAction` 和服务端版本检查继续生效 |
| `snapshot.handoff` | 可为空。含 id、reasons、sourceInputRev、createdAt、status。pending 待处理，queued 内部排队，accepted 接单，answered 回填，withdrawn 撤回。仅前两种可撤回。`answer` / `answeredAt` 是顾问回填；`adoption`（`adopted` / `declined`）与 `adoptedAt` 是租客采纳结果（A1，逐项确认，只能决定一次）。outdated 标记旧依据，escalated 标记超时，shared 固定为 false |
| `snapshot.facts` | 建案时可传 `facts`，例如 `{"disputeAmountFen":500001,"disputeRef":"合成扣款异议清单","proceeding":"none"}`。金额与出处成对，程序阶段另可选 litigation、arbitration。输入只作合成自报，未独立核验 |

金额交接条件严格大于 500000 分。诉讼、仲裁、租客主动申请均可触发。高风险组合须同时满足规则命中、高严重度与低抽取置信度，后两项仅允许内部事件提供。多个原因合并到当前任务。内部建单不会向外发送材料。

## 人工复核工作台（本机模拟，无登录校验）

| 接口 | 请求 | 结果 |
|---|---|---|
| `GET /api/v1/advisor/handoffs` | 无 | `Case[]`：带 `snapshot.handoff` 的案件，按 `createdAt` 升序（顾问队列） |
| `POST /api/v1/cases/{caseId}/advisor/accept` | `{"requestId":"a1","handoffId":"h-2"}` | `Case`：`pending/queued` 且未过期 → `accepted` |
| `POST /api/v1/cases/{caseId}/advisor/answer` | `{"requestId":"a2","handoffId":"h-2","answer":"…"}` | `Case`：`accepted` 且未过期 → `answered`（写入 `answer/answeredAt`，清除旧采纳） |
| `POST /api/v1/cases/{caseId}/agent/actions` | `action:"adopt_handoff"`、`handoffId`、`decision:"adopted"|"declined"` | `Case`：`answered`、未过期、未采纳 → 记录租客采纳（A1） |

- 顾问接单 / 回填用各自的 `requestId` 幂等；同一请求号换请求体返回 `request_conflict`。
- 只要 `inputRev` 前进，`handoff.outdated=true` 且旧采纳被清空：不能再被接单、回填或采纳；租客重新点「申请人工复核」会创建新的 `handoff`（而不是复用旧的一条）。
- `missing_answer`：回填为空；`not_adoptable`：非 `answered` / 已过期 / 已决定；都返回 409。空白 `answer` 在 422 被字段校验拦下。
- 页面：租客端在「案件助手」面板中采纳 / 不采纳；顾问端在 `/?advisor=1`（`人工复核工作台 · 本机模拟`）。本原型**没有**登录、角色或访问控制，`shared` 仍固定为 `false`；48 小时超时仍只在事件回放中验证。

## 异常与恢复

- 404 表示案件不存在。422 表示未知动作、额外字段、类型错误等。例如传入自填金额、风险级别，或把顾问命令发到 `/agent/actions` 会被拒绝（顾问命令走 `/advisor/*`）。
- 409 的 `stale`、`invalid_option`、`not_withdrawable` 需要重读案件并核对新状态。`request_conflict` 表示同一案的请求号被用于不同命令，不能直接重放修改后的参数。相同命令重试返回当前最新快照。
- `missing_deposit`、`blocked`、`budget_exhausted` 表示当前无法执行。以案件提示为准，避免自动重试。前端模拟只供页面开发，错误码、并发和事务以 FastAPI 测试为准。

## Python 调用与数据归属

`agent.workflow.start(text, case_id, run_id, event)` 接收 review_started。`advance(context, event, now=...)` 消费一次用户命令或可信事件，返回新的 `Decision`。原 `run()` 保留为固定对照。后端从案件重建 `CaseContext`，禁止把客户端提交的快照当成当前案。

- Agent 只决定状态、依据、下一步和是否创建内部待办。`intent` 为 none、calculate 或 check_outcome。结果未知时先核对，禁止盲目重复写入。
- 后端在单一事务中读取案件、核对请求号、执行变更、按需调用核算、写回状态和回执。归档由后端先增加输入版本并撤销旧确认，再发送 evidence_archived。Agent 不操作数据库、外部通知、授权和下载。
- [隔离样例测试](../tests/backend/test_actions.py)与[实案模拟测试](../tests/test_agent_flow.py)分别验证替代输入和完整联调。设计阶段的局部快照仅保留作变更记录，当前以本页和生成类型为准。
