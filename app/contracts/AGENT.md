# 合同审查和押金核对联调指南

[运行环境](../README.md) · [请求类型](orchestration.py) · [响应类型](review_output.py) · [前端调用](../src/api.ts) · [PoC 与复测](../evidence/agent/round6.md)

第八轮的物件、材料类型、真实归档与用户核对接口见 [EVIDENCE.md](EVIDENCE.md)。

## 第九轮新增的金额核对步骤

以下接口均以 `/api/v1` 开头。上传和审查任务不变。页面文本、正式字段、识别候选分开传输。

- `pages[].amount_hints[]` 可缺省。每项包含 `field`（`monthly_rent` 或 `deposit`）、`candidate_fen`（整数分或 null）、`votes`、`attempts`、`variants[{fen,votes}]` 及 `box`（左、上、右、下像素坐标）。同一张图的多次裁切只用来提示不确定性。局部识别失败时 `amount_retry_failed=true`，页面仍须核对。
- `GET /contract-reviews/{review_id}/pages/{page}/amounts/{index}` 仅供案件所有者读取。页码从 1 开始，候选序号从 0 开始。服务端校验文件摘要后按已保存的坐标返回 PNG，禁止缓存。越权返回 403，页码或序号越界返回 404，文件校验失败返回 409。
- 对有局部候选的页面，用户对照原件编辑正文并勾选核对后，才可调用 `POST /contract-reviews/{review_id}/pages/{page}/correct`。提交 `{"text":"修正后的整页文字","amounts_reviewed":true}`、CSRF 令牌和当前 `X-Review-Version`。缺少确认、版本缺失或过期均返回 409。首次修正保留 `ocr_text` 和原识别分数，修改生成新修订，清除旧合同确认与依赖结果。合同确认仍是单独操作。
- `amount_hints` 不写入 `fields`、语义复核片段或核算输入。正文中出现多笔押金时，仍从正文引用中选择。只有局部候选时，不能拿候选填补 `agent.depositFen`。参见[图像实测](../evidence/agent/round9.md)。

## 先跑通一个案件

1. 在 app 目录按 README 准备数据库和依赖。已有数据库先备份，执行 npm run db:migrate。迁移 af6100de0001 在 contract_reviews 上增加可空 JSONB 列 agent_state。API 和 Worker 都要重启到同一版。沿用原数据库，无需另建 Agent 服务或配置模型密钥。
2. 以租客身份新建案件，在合同审查页上传 [双押金样例](../demo/演示上传文件/01_合同审查/Agent双押金合同-6200与6500元.txt)。等待 Worker 完成。应显示两个金额和各自的合同原句。此时不能确认合同，也不能生成核算。
3. 按样例假设，租客已核实 6,500 元与付款记录相符，选择该项。刷新页面、重新进入同案，选择仍在。再核对自然损耗条款，必要时申请顾问复核。选择金额与确认合同是两个操作。
4. 确认审查，进入押金核算。只读金额应为 6,500.00 元。生成核算需另行操作。回到合同将补充协议修正为 6,800 元并保存，旧选择和确认失效，旧核算被取代，草稿和已确认材料失效。核算前需重新选择并确认。

## 服务端与编排边界

沿用 Cookie 会话和写请求的 X-CSRF-Token。合同上传、Worker 轮询和顾问申请路径不变。合同审查完成或逐页修正时，[适配模块](../backend/review_agent.py) 将各页按顺序用换行连接，调用 agent.workflow.start。页码按原文字符位置换算。选项提交调用 advance，传入空清单抑制自动核算。业务层负责事务、权限、核算和审计。

| 接口，前缀 /api/v1 | 约定 |
|---|---|
| GET /cases/{case_id}/contract-reviews | 最新创建的审查排在第一位。历史合同只读。 |
| GET /contract-reviews/{review_id} | 保留原有字段，增加 agent。待处理任务和未重新分析的旧记录为 null。 |
| POST /contract-reviews/{review_id}/agent/actions | 仅合同所属租客可提交 resolve_deposit，成功返回更新后的整份 ReviewResponse。 |
| POST /contract-reviews/{review_id}/pages/{page}/correct | 修正后重新提取，revision 加一，重新生成 runId。清空旧回执、选择和确认。 |
| POST /contract-reviews/{review_id}/confirm | 低置信页、金额冲突、分析失败或超限时阻止确认。仅缺少金额时允许确认审查并查看修订函，禁止核算。 |
| POST /cases/{case_id}/reconciliations | 对已接入编排的合同，要求最新审查已确认且 deposit_amount 与服务端选择一致。无合同案件可手动输入，未重新分析的历史合同仍走旧金额流程。 |

新前端对页面修正和审查确认发送 X-Review-Version，例如 1.2 表示 revision=1 且 progressRev=2。若没有可用编排进度，后一段用 0。除上述有局部候选的页面修正外，为兼容旧客户端，此请求头可省略。缺省时无法识别同一合同的旧页面。Agent 动作始终校验 runId、inputRev、expectedProgressRev。审查修订号和编排进度各自计数。

## 前端请求示例

以下为选择第二项的示意数据。实际编号均从最新审查读取。新操作创建新的 requestId，网络重试沿用同一份请求。

```json
{
  "action": "resolve_deposit",
  "requestId": "example-01",
  "runId": "replace-with-agent-runId",
  "inputRev": 1,
  "expectedProgressRev": 1,
  "todoId": "deposit-1",
  "optionId": "opt-2"
}
```

- 前端遍历 agent.todos。resolve_deposit 的 options 提供 id、amountFen 和 refs，每个引用有 page 和 text。输入不得附加金额、原文、角色或其他工具参数。
- 选择成功后，用返回值整体替换当前审查。agent.depositFen 为整数分，字段 fields.deposit.value 和核算请求 deposit_amount 用元。金额冲突时移除原始提取的首笔值，严禁使用默认值填充缺失。
- check_clause 只提示核对条款，由租客核对后确认审查。supplement_deposit 引导补全或更正合同。check_tool、failed 和 unavailable 需要人工排查。agent.clauseRisk 只针对自然损耗，不能代替 findings 的整份规则结果。
- 同一修订内重复相同选择返回当前记录，不重复写审计。旧版本、已切换的合同、无效候选或复用同一请求号提交不同选择返回 409。非案件所有者或缺少 CSRF 令牌返回 403。请求类型或字段错误返回 422。
- 最新接口模型可通过运行中的 FastAPI /docs 和 /openapi.json 查看。内部 agent_state 和请求回执不直接返回给页面。

本轮仅对合成数据验证。未把上传原文发送给外部模型，未授权 Agent 自行选择金额、确认、提交顾问意见或导出材料。

## 下一步建议与追问（旧 Agent 编排接入）

`POST /api/v1/contract-reviews/{review_id}/agent/guidance` 复用 `agent.guidance.assist` 与 `agent.engine.advance` 的 `AnswerQuestion` 分支，返回整份 `ReviewResponse`，其中 `agent.guidance` 可能为 null。

请求一：生成建议

```json
{
  "action": "request_guidance",
  "requestId": "unique-guide-01",
  "runId": "replace-with-current-run-id",
  "inputRev": 1,
  "expectedProgressRev": 1,
  "goal": "先核对押金是否实际支付",
  "syntheticConsent": false
}
```

请求二：回答当前追问

```json
{
  "action": "answer_question",
  "requestId": "unique-guide-02",
  "runId": "replace-with-current-run-id",
  "inputRev": 1,
  "expectedProgressRev": 2,
  "focus": null,
  "questionId": "receipt",
  "answer": "available"
}
```

- `goal` 1 至 120 字。`syntheticConsent` 必须为布尔值；只有 `true` 才尝试模型服务，未配置、超时或非法响应会回退本地规则。默认 `false` 不调用 provider。
- 当前合同审查支持合同内三类事项：押金与付款凭据（payment）、签署版本（version）、自然损耗责任（wear，仅 `clauseRisk=review` 时）；照片、交接清单和扣款凭据会返回 422，请到入住存证页处理。
- 生成与每次回答都会推进 `progressRev` 并写请求回执；同一请求号相同内容重放返回当前记录，改内容复用请求号返回 409。`asking` 状态的新生成请求返回 409，须先回答；`available/unresolved/outdated` 可重新生成。
- 选押金后旧 guidance 自动变为 `outdated`，旧回答返回 409；修正页面后 runId 改变、旧建议和同意状态失效。已确认审查、待核对页、未保存文字修改或非最新审查不能生成建议。
- `guidance.source` 为 `provider/rules/fallback/fixture`；界面分别显示“模型建议/本地规则/已回退本地/辅助建议”，不显示供应商名称。回答只记录线索，不改变押金、字段、风险结果或核算状态。
- 预算随旧 `assist` 自然递减，不因重生成重置；预算耗尽返回 422 专用提示，但不会阻止后续选押金。规则模式无结果不消耗预算、不持久化；真实 provider 已调用但未生成问题时保存回执与步骤，返回 200 且 `guidance=null`，防止重放重复外呼。
