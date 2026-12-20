# 物件、材料类型与真实归档联调指南

[运行环境](../README.md) · [请求与响应类型](evidence.py) · [前端调用](../src/api.ts) · [后端适配](../backend/evidence_agent.py) · [本地规划](../agent/evidence_plan.py) · [实测与局限](../evidence/agent/round8.md)

## 演示步骤

1. 在 `app/` 先备份已有数据，执行 `npm run db:migrate`。迁移 `b8100de00002` 在 `cases` 上增加可空 `item_context` JSONB 列，合并 prototype 后应升级至 `ca0925940001`；API 和 Worker 必须重启到同一版。沿用第六、七轮的 PostgreSQL、登录与案件权限，无需另建服务或模型密钥。
2. 租客进入「入住存证」，面板显示「物件与材料补证」。可手动添加两个扣款项（例如换锁、水管维修，扣款主张可关联也可不关联），也可在「用一句合成陈述生成核对项」中输入合成陈述。包含转租/授权的陈述生成「原房出租权限」，包含换房/产权的陈述生成「换房与交接」；两项分别要求上游租约/授权/权属和换房书面约定/交接记录/权属。
3. 选中一个核对项后，页面按材料类型逐项追问。选择「能提供」或「暂时没有」只写入 `answers`，不会归档或改变核算。上传文件后先成为暂存存证：面板显示「待归档（仅暂存）」，此时不是已归档证据，也不能核对。点击「确认归档」后由既有 `evidence_archive` Worker 写入哈希链；完成后状态变为「待核对」，用户再点「核对为相符」才成为「已核对」。
4. 补齐、归档或核对一份材料后，当前项的 `missing/pending/checked`、追问和下一个缺口由服务端重新推导；另一个核对项保持自己的缺口与回答。归档或核对后，页面重新读取计划，旧版本按钮会被 409 拦截并提示刷新。

## API 约定

前缀 `/api/v1`。沿用 Cookie 会话和写请求的 `X-CSRF-Token`；仅案件所有者可读写，其他账号返回 403。上传仍走 `POST /cases/{case_id}/files`（`kind=evidence`），暂存走既有 `POST /cases/{case_id}/evidence`，归档走既有 `POST /evidence/{evidence_id}/archive`。物件补证新增：

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/cases/{case_id}/agent/items` | 读取服务端 `Plan`，包含物件、缺口、回答、存证引用和当前追问 |
| POST | `/cases/{case_id}/agent/items` | 提交一个带 `expectedRev`、`requestId` 的 `Command`，返回更新后的 `Plan` |

`Command.action` 取值：

| action | 额外字段 | 作用 |
|---|---|---|
| `add` | `label`、`topic`，可选 `claimId` | 手动添加物件/扣款；`claimId` 仅允许 `deduction` 且属于本案 |
| `statement` | `text`（1–800 字） | 记录合成陈述，用本地关键词生成待核对项；不认定事实 |
| `focus` | `itemId` 或 `null` | 选择或暂停当前核对项 |
| `answer` | `itemId`、`kind`、`answer`（`available`/`missing`） | 回答当前 `nextKind`；仅记录线索 |
| `bind` | `itemId`、`kind`、`evidenceId` | 把本案存证关联到该物件的材料缺口 |
| `check` | `itemId`、`evidenceId` | 用户核对已归档、完整且非模拟的存证 |
| `detach` | `itemId`、`evidenceId` | 解除关联；不删除文件或存证记录 |

`topic` 为 `condition/deduction/payment/authority/access/relocation`，材料类型 `kind` 为 `photo/checklist/invoice/breakdown/transfer/signed/upstream/authorization/ownership/notice/messages/rider/handover`。具体必需要求见 [evidence.py](evidence.py) 与 [evidence_plan.py](../agent/evidence_plan.py) 的 `REQUIRED`。

## 状态与推导

- `ItemView.status`：有 `missing` 为 `missing`，否则有 `pending` 为 `pending`，否则 `checked`。`missing` 包含已暂存但尚未归档的材料；`pending` 只包含已归档但用户尚未核对的材料。
- `Reference.status`：`staging` 表示存证项尚未归档；`pending` 表示已归档、哈希链存在但未核对；`checked` 表示用户已核对；`invalid` 表示记录不存在、文件内容与关联时 SHA-256 不一致、完整性校验失败或模拟材料。
- 存证引用从服务端 `EvidenceItem`、`StoredFile` 与 `item_context` 推导，客户端不能提交“已归档/已核对/支持程度/金额”等字段。`evidence_agent.references()` 每次读取都重新检查文件哈希与存证状态。
- `Plan.revision` 是补证计划的单调版本。`expectedRev` 不等于当前版本返回 409；同一 `requestId` 与相同请求体重放返回当前计划，不重复写；同一 `requestId` 换请求体返回 409。归档任务完成时若存证被某个核对项关联，会在同一事务内推进 `revision` 并记录 `lastEvent=archive`。
- 关联同一文件内容（SHA-256 相同）到第二个核对项返回 409；需先解除原关联。暂存记录可解除；已核对记录解除后覆盖状态会回退，旧计划版本失效。
- 每个案件最多 50 个核对项、50 条陈述。超限返回 422；未知 action、类型不匹配、跨案存证返回 422；未选择该物件先提交 `answer/bind/check/detach` 返回 409。

## 删除与重新规划

六类区域面板可以批量删除。物件面板的 `detach` 只解除关联，不删除原件。`DELETE /api/v1/cases/{case_id}/evidence` 接收 `{"evidence_ids":["…"]}`。服务端在同一事务内清理被删存证的所有物件引用。只要涉及已关联文件，计划版本就增加一次，`lastEvent` 为 `delete_evidence`。再次读取计划可见恢复的缺口与下一问，旧版本操作返回 409。其他物件、已有回答与焦点保留。

删除已归档材料会重排剩余存证的哈希链，使旧核算与争议材料失效。仅删除暂存项不使核算失效。删除案件会清理整个案件及其物件上下文，其他案件仍引用的文件保留。请只用独立测试库运行包含删除的浏览器回归。

## 第九轮的统一准入规则

`GET /cases/{case_id}/evidence` 的每项增加 `admission={eligible,reason,claim_id}`。存证页、主张写入、核算和材料组装均由服务端重新判定。文件须属于本案，类型为 evidence，状态为 stored，内容 SHA-256 正确，归档链从起点到当前节点有效。文件完整性只能证明记录与所存文件相符。

| reason | 能进争议目录 | 可用于扣款主张的条件 |
|---|---|---|
| legacy | 是 | 六类区域清单已归档，且没有转入物件管理。由用户明确选择 |
| checked | 是 | 物件仍关联且用户已核对。有 claim_id 时仅可选给该主张，其他已核对文件需用户指定用途 |
| staging / pending | 否 | 分别需要完成归档、用户核对 |
| unlinked | 否 | 需要重新关联物件并核对。区域照片转入物件管理后解除关联也保留此限制 |
| invalid / simulation | 否 | 文件或链校验异常、模拟材料均不可用。相同内容不能借其他清单类别绕过限制 |

新增主张沿用 `POST /cases/{case_id}/claims`。指定给已有主张的证据不能被新主张引用。已有主张可用 `PUT /claims/{claim_id}/evidence`，请求示例如下。

```json
{"previous_evidence_item_id":null,"evidence_item_id":"00000000-0000-0000-0000-000000000001"}
```

两个字段都要传，分别是页面读取的旧 ID 和期望的新 ID。null 表示无关联。使用案件所有者会话及 CSRF 令牌。返回更新后的主张。旧值不符返回 409，证据不合格或指定给另一条主张返回 422。前端刷新后再提交。若要把已用于核算的区域照片改成物件补证，先在核算页解除引用。

核对文件不会自动扣款。核算只看显式关联的合格存证和合同依据，保持原演示公式。有效证据目录可以包含未用于扣款的文件。更换主张引用或解除已被引用的物件关联会使核算和材料失效。后者还会清除受影响的主张引用。仅目录发生变化时也要重新组装材料。

组装结果保留 `content.evidence_directory`，新增 `content.evidence_manifest`，逐项返回 id、name、sha256、reason、claim_id。这里的 claim_id 是物件限定范围，实际用于哪些主张需查核算结果的 `claims[].evidence_item_id`。确认核算、组装、确认材料、导出都会复查相关输入。旧核算或材料失效时，列表分别显示 superseded 或 invalidated，旧确认和导出请求返回 409。详见[开发与验证记录](../evidence/agent/round9.md)。

## 边界与已知限制

- 物件计划的本地演示使用合成存证文件，公开报道陈述单独回放。两者均不调用外部模型。原房授权/换房权属的本地关键词生成只用于演示，不能代替对真实产权、授权和合同效力的判断。
- `check` 是用户在本机页面上的“核对为相符”操作，不代表独立审核员、真实拍摄时间或法律结论。已归档存证仍沿用既有哈希链和导出逻辑；`simulation` 标记的合成存证不能用于扣款、材料组装或存证包导出。
- 既有六类入住存证清单和导出包保持不变；物件补证文件用 `item:<kind>` 作为内部 `checklist_key` 约定，不参与六类清单的“必拍缺口”统计。存证包独立于争议材料，包含已归档物件补证。发现模拟材料时按原规则阻断导出。
- 当前没有真实 OCR 准确率、真实用户走查或独立人工标注。关于脱敏局部图的本地 OCR 测试，见 [round8.md](../evidence/agent/round8.md)。
