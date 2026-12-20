# 接口与独立开发样例

[启动指南](../DEVELOPMENT.md) · [OpenAPI 3.1](openapi.json) · [前端类型](../web/src/api.d.ts) · [服务端公共模型](../leaseguard/schema.py)

## 物件核对与重新规划

新样例和命令详见[第五轮物件接口](ITEMS.md)。`GET /info` 新增 `inventories`，`POST /reviews` 可用 `inventory` 指定服务端清单。`agent/actions` 新增 `select_focus`，物件问题的回答携带同一 `focus`。`evidence` 扩展 `archive_item` 和 `check_item`。原有合同样例和旧案件兼容下表的单张照片流程。

## 当前技术分工与模式

[Agent 联调约定](AGENT.md)列出完整字段、样例、异常和恢复步骤。`frontend` 用 Vite 模拟页面请求。`backend` 提供下表全部 all 路由，使用六份原有固定输入、四组物件输入和模拟编排，返回 `source=fixture`，任意其他文本返回 422。`agent` 可单独运行。`all` 调用 `agent.workflow.start/advance`，返回 `source=text`。旧场景 a 保留 `review_text`。

表中 a、b、c 是保留的审查、核算、材料三个场景开关，仅用于兼容旧版测试。前端模拟范围见[开发指南](../DEVELOPMENT.md)。

## 运行时接口

统一前缀 `/api/v1`。前端只用相对地址，由 Vite 转发给当前模式的 FastAPI。请求和响应采用 UTF-8 JSON，照片和文件下载除外。当前模式的 `/docs` 和 `/openapi.json` 只列出可用路由。仓库中的 OpenAPI 汇总全部模式，额外包含独立开发用的 `/samples/{name}`。

下表中 `{id}` 为服务端分配的案件号。同一案以 `review.caseId` 和 `snapshot.caseId` 关联。业务响应默认 HTTP 200，创建接口标明 201。

| 方法和路径 | 模式 | 请求 | 成功响应 |
|---|---|---|---|
| `GET /info` | 全部 | 无 | `mode`、可用文本 `examples`、可载入的上游样例名 `seeds` |
| `POST /reviews` | a、all | `{"text":"押金为6200元。乙方无需赔偿自然损耗。"}` | 201，`Case`，按文本新建 |
| `POST /samples/{name}` | b、c | 无必填请求体 | 201，`Case`，用指定上游输入新建 |
| `GET /cases/{id}` | 全部 | 无 | `Case`，服务端最新状态 |
| `POST /cases/{id}/agent/actions` | all | [回答追问](AGENT.md#材料缺口与追问)、[选择候选、申请或撤回内部复核](agent-actions.json) | `Case`，含更新的待办、进度及复核状态 |
| `GET /sample-photo` | b、all | 无 | 仓库自带的合成 JPEG |
| `POST /cases/{id}/calculate` | b、all | `{"inputRev":1}` | `Case`，含返还区间 |
| `POST /cases/{id}/confirm` | b、all | `{"inputRev":1,"reconVersion":1}` | `Case`，已确认当前核算 |
| `POST /cases/{id}/evidence` | b、all | `{"inputRev":1,"requestId":"photo-01","sourceChecked":true}` | `Case`，旧核算和确认同时失效。同一输入重试复用请求号 |
| `POST /cases/{id}/packets` | c、all | `{"inputRev":2,"reconVersion":2}` | 201，`Packet` 含版本、`packetId`、通道和只读 `body` |
| `POST /cases/{id}/packets/{packet_id}/export` | c、all | `{"facts":true,"amount":true,"purpose":true}` | `{"downloadId":"…"}`，同一草稿重试复用下载标识 |
| `GET /cases/{id}/downloads/{download_id}` | c、all | 无 | `text/plain` 附件，重新校验后返回 |

### 交接字段和状态

- `Case` 包含 `review`、`snapshot`、`claims`、`source`。`source=text` 表示服务端实际读了输入文本，`fixture` 表示用上游样例建案。三笔扣款、人工判断和时间线在各模式均使用合成数据。
- `*Fen` 用整数分，区间从低到高。押金缺失或有歧义时 `depositFen=null`，禁止用 0 或默认值代填。`depositRef` 与 `clauseRef` 是原句。`risk` 取 `hit`、`clear`、`review`，分别表示命中、未命中该条规则、待复核。`coverage=complete` 只表示已定位押金和条款。
- `inputRev` 表示核算依据版本，`evidenceVersion` 表示存证版本。`reconVersion`、`confirmedVersion` 和 `rangeFen` 在归档时同时清空。当前 PoC 令核算版本等于对应输入版本。传递时保留两个字段，不用金额或页面缓存推断版本。
- `nextAction` 从 `recalculate` 到 `confirm` 再到 `assemble`。补证后回到 `recalculate`。已确认的同一版重复计算不撤销确认。重新组装后需重新逐项核对。原有演示案只支持一次合成旧照归档。物件案可分项归档和核对，目前共用一个材料通道。
- 声明的请求体严格校验字段和类型。应用错误统一为 `{"code":"stale","message":"核算依据已更新，请刷新案件并重新确认。"}` 这类结构。404 表示找不到案件、材料或样例。422 表示入参不合法。409 表示不满足当前业务条件。
- 409 的 `stale` 要重新读取案件，`unconfirmed` 要先确认核算，`unchecked` 要完成逐项核对，`integrity` 要停下并复核原件。`missing_deposit` 提示补齐押金，`not_calculated` 要先核算首版，`duplicate` 表示样例旧照已归档。

## 从哪份数据开始

| 方向 | 独立输入 | 需要验证的逻辑 |
|---|---|---|
| 审查场景 a | [review.json](review.json) 的 `text` | 比较押金、原句、风险和缺失值。`expected` 只用于断言，案件号按实际分配结果核对。 |
| 核算场景 b | 审查样例 `base`、`changed`、`missing`、`negative`、`uncertain` 的预期审查和 [snapshots.json](snapshots.json) 的 `claims` | 改押金后核算应变化。主案按 `cases` 核对每一步状态。 |
| 材料场景 c | `snapshots.json` 的 `v1`、`pending`、`v2_wait`、`v2` 和 `materialContext` | 四种状态分别为首版已确认、补证待重算、新版待确认、新版已确认。每次载入生成独立案。跨页同案冲突用 `all` 复跑。 |

[requests.json](requests.json) 的十条操作是独立的策略测试。`checksComplete` 和 `integrityOK` 只模拟校验结果。真实组装、导出、下载均由服务端读取当前记录及文件字节，前端无权声明校验通过。

在 `IMPLEMENTATION/` 运行 `uv run --locked python contracts/check.py` 检查样例是否一致。改动接口后按[生成步骤](../DEVELOPMENT.md)更新两份契约产物，提交前用实际服务复跑。
