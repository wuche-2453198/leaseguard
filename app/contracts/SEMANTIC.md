# 合同条款专项追问

[本地核对](AGENT.md) · [请求与响应](semantic.py) · [风险审查](RISKS.md)

## 模型配置

在 API 进程环境或本机 `app/.env` 设置以下变量。进程环境优先。请勿将密钥放进浏览器、`VITE_` 变量或 Git。模型地址和名称由服务端按 provider 白名单限定。

DeepSeek 开放平台（默认，推荐普通对话模型）：

```dotenv
LG_PROVIDER=deepseek
LG_BASE_URL=https://api.deepseek.com
LG_MODEL=deepseek-flash
LG_API_KEY=
```

兼容保留的同济网关：

```dotenv
LG_PROVIDER=tongji
LG_BASE_URL=https://agi.tongji.edu.cn/v1
LG_MODEL=DeepSeek-V4.1-Flash
LG_API_KEY=
```

网关使用当前项目的 [provider.py](../agent/provider.py)。DeepSeek 仅允许官方 HTTPS 主机 `api.deepseek.com`（可带 `/v1`），走 OpenAI-compatible Chat Completions 和 Bearer 鉴权；`LG_MODEL` 可使用开放平台账号支持的安全模型 ID，默认 `deepseek-flash`。请求显式发送 `reasoning_effort: "none"`，避免 Flash 默认思考模式耗尽严格 JSON 任务的输出预算。同济地址和模型仍须与上方模板完全一致。两者均禁用重定向、直连目标，不改系统代理。不需要下载本地模型。未配置密钥时仍可使用本地合同核对。一次复核失败后当前运行保留失败状态，不自动重试。

## 适用范围

专项追问只用于合成材料。租客在确认合同前检查待发送片段，单独同意后才能调用模型。可以跳过追问，继续本地核对。保存原文修正会生成新的 `runId`，旧意见、回执和回答不会带到新版本。若要再次发送，须重新预览并同意。

## API 约定

沿用登录 Cookie、X-CSRF-Token 和当前案件租客的所有权校验。通过既有审查响应读取 agent.semantic。agent 为空、不可用或失败时不发起。接口 POST /api/v1/contract-reviews/{review_id}/agent/semantic 只接受下面两类请求。写入成功返回完整 ReviewResponse，前端整体替换最新审查。

```json
{
  "action": "review_semantics",
  "requestId": "unique-01",
  "runId": "replace-with-current-run-id",
  "inputRev": 1,
  "expectedProgressRev": 1,
  "syntheticConsent": true
}
```

```json
{
  "action": "answer_semantic",
  "requestId": "unique-02",
  "runId": "replace-with-current-run-id",
  "inputRev": 1,
  "expectedProgressRev": 2,
  "questionId": "version",
  "answer": "no"
}
```

runId、inputRev、expectedProgressRev 分别取自最新 agent 的 runId、inputRev 和 progressRev。questionId 必须等于当前 semantic.question.id。回答仅接受 yes、no、unsure。请求禁止携带合同原文、自由提问、金额或工具参数。原有选择金额仍使用 /agent/actions。

| semantic.status | 页面与服务端处理 |
|---|---|
| ready | 展示 snippets，每条含片段编号、原始页码、主题及筛选后的文本。只有请求中的 syntheticConsent 为布尔真才调用模型。 |
| blocked | 低置信页、疑似敏感内容、无相关片段或超过限额。保留本地流程，禁止外发。 |
| asking | 展示 readings、conflicts、history 及当前 question。三种回答均由服务端先校验。 |
| done | 本轮结束。可以继续本地核对，不能以同一版本再次启动模型。 |
| fallback | 无配置、超时、服务失败或响应校验不通过。原核算和规则仍生效。续问失败时保留已接受的第一轮判断和用户回答。 |

- 每条 reading.ref 指向片段编号。ruleMismatch 仅在同页且原文可定位、并与已知规则 R-LEASE-01/R-LEASE-02（历史审查兼容 R-DEMO-01/R-DEMO-02）存在分歧时标出；金额脱敏后的片段会先按原文金额模式归一化再比对。conflicts 的 first、second 指向不同片段。不得将“没有报告冲突”解释为合同没有风险。
- 复核只写编排状态与审计，每次提交推进 progressRev。金额依据 inputRev 不随模型建议变化。选择押金保留当前复核历史。确认审查后不再发起或继续模型对话。
- 同一轮同一请求号和内容重放返回当前状态。复用请求号但内容不同、旧版、并发处理或错误问题返回 409。没有登录返回 401，权限或 CSRF 不符返回 403，无效请求体返回 422。模型服务异常通常返回 200 和 fallback，前端需读取状态。
- 首次最多发送 6 段、共 360 字，每段最多 120 字。仅筛选自然损耗、维修和押金。能识别的数字押金替换为等值编号。首轮回答后仅发送主题、冲突类型、问题编号、选项回答及允许的下一问。服务端将模型选择映射为固定文案，第二次回答不调用模型。
- API 使用短事务登记 45 秒的处理中标记，随后释放数据库锁。模型返回后重新检查登录、案件归属、最新审查、进度与标记，旧结果不写回。进程异常退出时等待标记过期再刷新。本机制不保证进程崩溃时供应商只计费一次。
- 本功能仅用于合成样例。筛选机制不能保证消除中文人名、地点或隐含身份信息。不要上传真实合同或把复核输出用作法律结论。
