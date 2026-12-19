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

同一接口也接受 `request_handoff` 和 `withdraw_handoff`。申请只传前五个公共字段，撤回再传当前 `handoffId`。若先申请再撤回，第三步选金额时进度为 3，核算后为 5。[顺序样例](agent-actions.json)中替换运行编号，每次都从最新响应读版本和对象编号。新操作用新请求号，网络重试复用原请求号和原参数。

| 字段 | 取值和使用约定 |
|---|---|
| `snapshot.agent` | 旧案允许为空。新案含 `runId/status/reasonCode/todos/steps/remainingSteps`。状态为 ready、waiting_user、reconciling、completed 或 failed。completed 只表示核算已确认 |
| `todos[]` | 读 `id/kind/message/blocks/options`。只有 resolve_deposit 需要选择候选。check_clause 提示核对，不单独阻止核算。supplement_deposit 需要补齐文本重新审查 |
| `options[]` | `id/amountFen/refs[]`。原句用 `text`，位置为 Unicode 码点的左闭右开区间 `[start,end)`。JS 定位时先用 `Array.from(text)`。同额多处保留所有出处。选定后保留 `selectedOptionId/selectedRefs` |
| `snapshot.inputRev / progressRev` | 前者随核算依据变化，后者随编排转移变化。前端提交时使用 `inputRev / expectedProgressRev`，不能自行推算。原 `nextAction` 和服务端版本检查继续生效 |
| `snapshot.handoff` | 可为空。含 id、reasons、sourceInputRev、createdAt、status。pending 待处理，queued 内部排队，accepted 接单，answered 回填，withdrawn 撤回。仅前两种可撤回。outdated 标记旧依据，escalated 标记超时，shared 固定为 false |
| `snapshot.facts` | 建案时可传 `facts`，例如 `{"disputeAmountFen":500001,"disputeRef":"合成扣款异议清单","proceeding":"none"}`。金额与出处成对，程序阶段另可选 litigation、arbitration。输入只作合成自报，未独立核验 |

金额交接条件严格大于 500000 分。诉讼、仲裁、租客主动申请均可触发。高风险组合须同时满足规则命中、高严重度与低抽取置信度，后两项仅允许内部事件提供。多个原因合并到当前任务。内部建单不会向外发送材料，顾问接单、回填、48 小时超时目前仅在事件回放中验证。

## 异常与恢复

- 404 表示案件不存在。422 表示未知动作、额外字段、类型错误等。例如传入自填金额、风险级别或顾问接单命令会被拒绝。
- 409 的 `stale`、`invalid_option`、`not_withdrawable` 需要重读案件并核对新状态。`request_conflict` 表示同一案的请求号被用于不同命令，不能直接重放修改后的参数。相同命令重试返回当前最新快照。
- `missing_deposit`、`blocked`、`budget_exhausted` 表示当前无法执行。以案件提示为准，避免自动重试。前端模拟只供页面开发，错误码、并发和事务以 FastAPI 测试为准。

## Python 调用与数据归属

`agent.workflow.start(text, case_id, run_id, event)` 接收 review_started。`advance(context, event, now=...)` 消费一次用户命令或可信事件，返回新的 `Decision`。原 `run()` 保留为固定对照。后端从案件重建 `CaseContext`，禁止把客户端提交的快照当成当前案。

- Agent 只决定状态、依据、下一步和是否创建内部待办。`intent` 为 none、calculate 或 check_outcome。结果未知时先核对，禁止盲目重复写入。
- 后端在单一事务中读取案件、核对请求号、执行变更、按需调用核算、写回状态和回执。归档由后端先增加输入版本并撤销旧确认，再发送 evidence_archived。Agent 不操作数据库、外部通知、授权和下载。
- [隔离样例测试](../tests/backend/test_actions.py)与[实案模拟测试](../tests/test_agent_flow.py)分别验证替代输入和完整联调。设计阶段的局部快照仅保留作变更记录，当前以本页和生成类型为准。

## 可选的诉求排序

全流程建案支持可选的 `goal`，例如 `{"text":"押金6200元。押金6500元。自然损耗责任另议。","goal":"先看维修责任。"}`。限 1 至 120 字的非空合成文本。省略时保持原顺序。出现两项待办且填写诉求时，默认按关键词排序。前后端独立模式不调模型。

[同济平台](https://agi.tongji.edu.cn/models/hub/125)接入使用服务端配置。将 [tongji.env.example](tongji.env.example) 复制为 `IMPLEMENTATION/.env`，已有文件请保留原值。只在本机填写 `LG_API_KEY`。不要写入浏览器、测试输入、提交记录或命令行参数。每次只发送固定分类指令和诉求栏文字，请勿在该栏粘贴合同或个人信息。密钥只发送至同济指定 HTTPS 地址，不跟随重定向。

后端为 `agi.tongji.edu.cn` 单独创建直连请求，保留 HTTPS 证书校验，忽略 Python 读取到的系统代理和环境变量代理。无需手动关代理或修改全局 `NO_PROXY`。其他网络请求沿用原设置。若代理软件还在系统网络层接管流量（如 TUN 模式），此设置无法控制其路由。直连失败时回到规则排序，不会自动改走代理重发。

在 `IMPLEMENTATION/` 按需执行以下命令。第一条是单次验证，第二条最多调用 16 次，第三条仅为本次联调进程开启模型，可能使用同济平台积分。

```sh
uv run --locked python -m agent --planner provider --text "押金6200元。押金6500元。自然损耗责任另议。" --goal "先核实磨损谁负责。"
uv run --locked python -m agent.priority_poc
LG_PLANNER=provider uv run --locked python dev.py all
```

`inference.outcome` 的 accepted 表示采用合法选择，skipped 表示无须调用，unconfigured 表示配置不完整，timeout、unavailable 和 invalid 分别表示超时、调用失败和响应无效。失败时保持原待办与金额确认要求。批量实验遇到配置或服务故障会停止，检查实际执行条数和采纳数后再做比较。详见[第二轮实验记录](../evidence/agent/priority.md)。
