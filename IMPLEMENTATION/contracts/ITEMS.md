# 物件与补证接口 · 第五轮

[启动与独立开发](../DEVELOPMENT.md) · [编排命令](AGENT.md) · [物件类型](items.py) · [合成清单](item-samples.json) · [OpenAPI](openapi.json) · [前端声明](../web/src/api.d.ts)

## 按同一份数据联调

前端通过 HTTP 读写。下文以 `/api/v1` 为前缀。所有金额均用整数分。服务端生成案件、物件、扣款和存证编号。名称只用于展示。完整工作台使用真实编排。独立前端和独立后端仅模拟编排，追问顺序及记忆以联调为准。

1. 从 `GET /info` 取 `inventories.lock` 的 `text` 和 `goal`，向 `POST /reviews` 提交这两项和 `"inventory":"lock"`。也可用 `fees`、`tile`、`windows`。独立后端与模拟前端使用所选样例的原文。联调时合同审查仍以传入文本为准。物件及合成证明只从服务端样例加载，不能传入自行认定的支持程度。
2. 读 `Case.inventory`。每行包含 `focus`、物件与位置、需要核对的材料种类 `required`、合成预览 `samples`、归档记录 `records`。费用行还会给出本地模拟核对完成时采用的预置人工判断 `checkedSupport`。该值与 `claims[].support` 当前判断分开。只有全部核对后才应用。
3. 将所选行的完整 `focus` 原样送回。相同物件的入住对照和扣款可以共用 `itemId`。入住对照的 `claimId` 为空，逐笔费用必须同时匹配两个编号。不能只按物件名或列表位置匹配。用户可切换、暂停和返回。
4. 每次使用响应里的最新 `snapshot` 覆盖前端状态。读取 `snapshot.agent.itemPlan` 的当前目标、版本 `sourceInputRev`、所选项目归档编号 `refs` 以及 `inventoryStatus`。追问本身在同级 `guidance`。临时能提供或缺失的回答只属于当前项目，不充当归档事实。
5. `GET /cases/{id}` 可恢复服务端快照。补证和核对后，旧核算、确认、材料草稿和下载凭证失效。用户需要按新版重新计算、确认后才能重新组装。

| 字段或状态 | 前端处理 |
|---|---|
| `inventory=null` | 兼容旧案件、六份原有内置合同或显式 `demo` 演示。沿用原地板照片流程 |
| `inventory=[]` / `uncollected` | 未选清单的自定义合同，或显式 `empty`。保留合同审查，暂停核算，不能调用旧照归档 |
| `choose` / `paused` | 等待选择或已暂停。用户可以切换，不自动跳到另一笔 |
| `missing` | 仍有未归档材料。展示当前追问或已回答的线索。缺项被明确排除时可能没有可问的问题 |
| `pending` | 本项材料均已归档，仍需逐项核对。停止索取已归档材料 |
| `checked` | 本项清单已核对，不再追问。该状态不认定损坏原因或法律责任 |

## 命令及返回

以下 TypeScript 片段示意如何从上次响应组装请求。每次新动作获取新请求号，重试保留原始参数和请求号。同一次操作只调用一个端点。所有写操作都返回新的 `Case`。

```ts
const s = current.snapshot;
const base = {
  requestId: crypto.randomUUID(), runId: s.agent!.runId,
  inputRev: s.inputRev, expectedProgressRev: s.progressRev
};
const focus = selectedRow.focus;
```

| 路径 | 在 `base` 上添加的字段 | 作用 |
|---|---|---|
| `POST /cases/{id}/agent/actions` | `{action:"select_focus", focus}` 或 `{action:"select_focus", focus:null}` | 选择物件或暂停，推进进度版本 |
| 同上 | `{action:"answer_question", focus, questionId:"breakdown", answer:"available"}` | 必须对应当前未答问题。缺失时用 `missing`。非物件追问不带 `focus` |
| `POST /cases/{id}/evidence` | `{action:"archive_item", focus, kind:"breakdown", sourceChecked:true}` | 用户确认合成来源后归档。只允许该项目预定义的材料 |
| 同上 | `{action:"check_item", focus, ref:record.ref, sourceChecked:true}` | 演示用户再次明确操作后，模拟人工核对指定归档记录。不能在请求中传支持程度、金额或审核结果 |

`photo` 和 `checklist` 用于入住对照，`invoice` 和 `breakdown` 用于费用。当前样例中的入住照片只提供文字说明。每一次归档和模拟核对都推进 `inputRev`、`evidenceVersion` 和 `progressRev`。单纯切换和回答只推进 `progressRev`。全案 `gaps` 列出待补或待核对项目，当前问题只看所选目标。若两种证明都在清单中，归档一种后会重看另一种。

## 失败与恢复

- `409 stale`、`invalid_focus`、`invalid_record` 时先刷新案件。切换物件后，即使新旧问题同名也不能沿用旧答复。另一个案件或物件的存证不能拿来核对。
- `409 request_conflict` 表示复用了不同命令的请求号。相同命令重试直接返回当前案件，不会再次更新版本。新请求号重复归档同种材料返回 `duplicate`。
- `409 unchecked` 表示未核对来源，`missing_inventory` 表示清单未提供，`integrity` 表示存证记录与原始内容不一致。未知动作、额外金额字段和不合法种类返回 422。
- 核算、确认和导出协议沿用[原约定](README.md)。旧版仅含 `inputRev/requestId/sourceChecked` 的归档请求仍只适用于传统样例，不能给物件案归档地板照片。

## 三方各自复测

- Agent 运行 `uv run --locked pytest -q agent/tests/test_items.py`，用同一物件的两笔扣款检验选择、暂停和回答记忆。
- 后端运行 `uv run --locked pytest -q tests/backend/test_item_contract.py`，无需 Agent 源码。真实联调再运行 `uv run --locked pytest -q tests/test_item_flow.py`。
- 前端运行 `npm --prefix web run test:frontend`，用共享清单模拟操作。全流程运行 `npm --prefix web run e2e`。本地已有默认服务时可用 `LG_E2E_OFFSET=100 npm --prefix web run e2e`，四个浏览器测试服务使用 5270–5273 和 8110–8113，单独的前端模拟仍用 5174。
