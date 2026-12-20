# 第八轮联调指南｜物件、材料类型与真实归档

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

## 材料证据目录的准入

`POST /cases/{case_id}/materials` 不再无条件列出全部已归档文件：

- 六类旧入住存证清单（`entry/living/bedroom/kitchen/bathroom/balcony`）的 `archived` 记录保持原有语义，继续进入证据目录。
- 物件/材料补证产生的其他存证（包括界面使用的 `item:<kind>`）只有在仍关联到某个核对项、该关联已由用户 `check`、SHA-256 与关联时一致且文件完整性校验通过时，才进入证据目录。
- 已解除关联、仅归档但未核对、模拟存证（`simulation`）或完整性异常的物件存证不会静默进入证据目录。`check` 或 `detach` 会立即使当前草稿/已确认材料失效，需要重新组装。
- 这里的准入只影响争议材料中的证据目录与时间线；押金核算仍按 `DepositClaim.evidence_item_id` 与合同依据计算，不会因为物件补证的 `check` 自动改变支持程度或金额。若要让核算使用某份材料，仍需在押金核算页显式关联主张并重新生成、确认核算。

## 边界与已知限制

- 本功能只使用合成文本和合成存证文件，不调用外部模型；原房授权/换房权属的本地关键词生成只用于演示，不能代替对真实产权、授权和合同效力的判断。
- `check` 是用户在本机页面上的“核对为相符”操作，不代表独立审核员、真实拍摄时间或法律结论。已归档存证仍沿用既有哈希链和导出逻辑；`simulation` 标记的合成存证不能用于扣款、材料组装或存证包导出。
- 既有六类入住存证清单和导出包保持不变；物件补证文件用 `item:<kind>` 作为内部 `checklist_key` 约定，不参与六类清单的“必拍缺口”统计。存证包导出会包含所有已归档存证，包括物件补证文件。
- 当前没有真实 OCR 准确率、真实用户走查或独立人工标注。关于脱敏局部图的本地 OCR 测试，见 [round8.md](../evidence/agent/round8.md)。
