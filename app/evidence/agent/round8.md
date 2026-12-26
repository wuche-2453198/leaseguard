# 第八轮 PoC｜物件 + 材料类型的缺口与真实归档任务

2026-12-20 · [接口与复现步骤](../../contracts/EVIDENCE.md) · [第六轮基线](round6.md) · [第七轮语义复核](round7.md)

## 结论

本轮把 `agent-integration` 上的物件补证从内存/离线规则推进到 PostgreSQL 案件与真实归档任务：租客先选物件或扣款、按材料类型回答“能提供/暂时没有”，上传后只暂存，点击确认归档由既有 `evidence_archive` Worker 写哈希链，最后再由用户核对。补齐一份材料后当前项的缺口和追问会重新推导，另一个物件保持原缺口；同一文件内容不能同时填两个缺口。原房授权和换房权属是两个独立核对项。

**以上是合成材料和本机工程验证，不是真实档案验证，也不是 OCR 或风险识别准确率验证。**

## 设计与开发记录

起点是 `agent-integration` @ `071ec13` 上 Codex 中断留下的未提交草稿：`contracts/evidence.py`、`agent/evidence_plan.py`、`backend/evidence_agent.py`、`item_context` 迁移、`mvp_api` 的 `agent/items` 路由、上传/归档/核对的初步衔接以及脱敏图的本地 OCR 复核脚本。接续时核对代码与测试，确认草稿的“物件 + 材料类型”和“原房授权 / 换房权属”已落地，但还缺完整测试、前端界面、文档和真实 E2E；本轮补齐并修正了以下边界：

| 变更 | 理由 |
|---|---|
| `Context.receiptId` 与同请求号换内容返回 409 | 原先只比较最后一次命令摘要；复用同一请求号提交不同内容且版本恰好一致时会被当成新命令。保留同请求号同内容重放幂等 |
| 前端 `EvidenceAgentPanel` 接入入住存证页 | 页面逐项显示缺口、回答、暂存/归档/核对/失效状态；上传/归档调用真实 API 和 Worker，不用 mock |
| `check` 只允许 `pending` 且非模拟；失效引用显示 `invalid` | 归档成功不等于用户核对；模拟材料或完整性异常不能被核对成事实 |
| 归档任务完成后只在关联存证上推进计划版本 | 避免未关联的异步归档抢走当前焦点或凭空改变计划 |
| 新迁移 `b8100de00002` | `item_context` 作为服务端 JSONB 状态，与可编辑的 `Case.state` 分开 |
| 删除扣款主张时移除关联核对项 | 防止旧扣款主张对应的补证计划残留 |

主要文件：[evidence.py](../../contracts/evidence.py) · [evidence_plan.py](../../agent/evidence_plan.py) · [evidence_agent.py](../../backend/evidence_agent.py) · [EvidenceAgentPanel.tsx](../../src/views/EvidenceAgentPanel.tsx) · [test_evidence_plan.py](../../backend/tests/test_evidence_plan.py) · [evidence-smoke.mjs](../../scripts/evidence-smoke.mjs)

## 状态机与边界

- 计划版本 `revision` 随每次有效写入递增；所有命令必须带当前 `expectedRev`。同请求号同内容重放返回当前计划，同请求号不同内容返回 409。
- `missing` 包含暂存文件，`pending` 只包含已归档但未核对，`checked` 只有用户核对后才出现。`Reference.status` 为 `staging/pending/checked/invalid`，由服务端存证状态、哈希链、文件 SHA-256 和关联记录重新推导。
- 文件上传与存证归档仍使用既有接口：`POST /cases/{id}/files`（`kind=evidence`）、`POST /cases/{id}/evidence`、`POST /evidence/{id}/archive`。归档 Worker 写入 `chain_hash/archived_at` 后，关联存证会让计划 `revision` 增加并记录 `lastEvent=archive`。
- 同一个 SHA-256 的文件不能关联到两个核对项；先 `detach` 才能重新关联。`detach` 不删除文件或存证记录。
- 前端旧页面提交旧 `expectedRev` 会收到 409；面板重新读取计划并显示提示，用户需重新选择/确认。
- 权限：仅案件所有者可读写；其他账号返回 403；无 CSRF 返回 403；未知 action、材料类型不匹配、跨案存证返回 422；当前问题已变化或状态不允许返回 409。
- 本地关键词只生成待核对项，不认定产权、授权或责任；用户可手动添加/覆盖。单案上限 50 项、50 条陈述。

## 验证

环境：macOS、Python 3.12.13、PostgreSQL 16.10、Node 26.3.0、Chrome 158（puppeteer-core 26.3.0）。后端测试使用独立测试库；E2E 使用独立临时库 `lg8_round8_e2e` 与独立端口 5428/8528，不改开发库。

| 命令/操作 | 结果 |
|---|---|
| `backend/.venv/bin/python -m pytest backend/tests -q` | **56 passed**，含本轮 10 项新测试与既有 46 项；1 条 Starlette AnyIO 弃用警告 |
| `npm test` | **7 passed**（既有文件 3 + 本轮 evidence 视图辅助 4） |
| `npm run build` | `tsc -b && vite build` 通过 |
| `node scripts/evidence-smoke.mjs`（隔离全栈） | 通过：两个扣款物件缺口分离 → 回答 → 上传暂存 → Worker 归档 → 用户核对 → 补证后重规划 → 旧版本 409 刷新 → 陈述生成原房授权/换房项 → 375px 无横向溢出 → 刷新恢复 |
| `node scripts/browser-smoke.mjs`（既有流程，隔离全栈） | 通过：租客四项业务 → 顾问授权 → 回填 → 租客采纳 → 数据管理 |
| 新增静态检查 | 改动/新增 Python 文件 `ruff check` 通过；既有文件中的旧 lint 问题未改动 |

本轮新增的后端测试覆盖：

- 两条扣款物件（换锁、水管维修）的 `missing/pending/answers/refs` 相互独立；同一文件内容关联第二个核对项返回 409；跨案存证 422；错误材料类型 422。
- 上传后仍为 `staging`，Worker 归档后变 `pending` 且 `revision` 递增，用户 `check` 后变 `checked`；归档前旧版本请求被 409 拒绝；重复核对被拒绝。
- 篡改存证摘要后引用变 `invalid`，不能被核对；`simulation` 存证不能核对、不能关联扣款主张，也不能导出存证包。
- 陈述同时生成 `authority` 与 `relocation`，原房授权要求 `upstream/authorization/ownership`，换房要求 `rider/handover/ownership`；两项目标不同，回答不串项。
- 删除扣款主张后关联核对项移除、计划版本递增；无 CSRF/非所有者 403；请求号重放与冲突。

**环境说明**：既有 `browser-smoke.mjs` 原先未传 `--no-sandbox`，本机 macOS 无头 Chrome 在 `setViewport` 时关闭页面；给脚本补上该启动参数后通过。`evidence-smoke.mjs` 使用相同启动参数。这是本机无头 Chrome 的环境适配，不是业务功能变更。运行 E2E 时 CLI 子进程也必须继承隔离库的 `DATABASE_URL`，否则 `bootstrap-admin` 会写入 `.env.local` 的默认开发库；本轮已避免并在发现后清理了误创建的测试管理员。

## 脱敏局部图的 OCR 部分验证

> 来源更正（2026-12-20，整合版复核）　下段保留当时的记录。其中“合成/脱敏局部合同图”应归为**报道公开照片的本地脱敏衍生图**。此前的合成测试与本次公开资料回放分开统计。见[来源、独立审查、分段陈述与模拟补证](round8-public.md)。

Codex 之前用一张已遮掉姓名、地址、签名等字段的合成/脱敏局部合同图做过一次本机 RapidOCR 试跑，图像与原始输出保存在仓库外（`.local/round8-private/`，不入库）。图像 SHA-256：`4a6c91afb854c965697b75662766feed89ee7814823d5bb6bf50b60cdee7c3da`。本轮只读取结果元数据，没有把图像或 OCR 全文写入仓库，也没有发送到任何外部模型。

| 运行 | 页面置信度 | `needs_review` | 识别出的字段 | 说明 |
|---|---:|---|---|---|
| `baseline.json` | 0.9703 | false | `penalty` | 租金误读、押金未识别，但没有被标记为需人工核对 |
| `retest.json` | 0.9703 | true | `repair`、`penalty` | 加入金额异常检查后会被要求人工核对；押金仍未识别 |

本轮补了 `ocr_needs_review` 的合成文本单测（缺失押金、异常金额、正常押金文本、低置信页、`修复`措辞），并在 `retest` 中确认高页均置信度不能掩盖押金缺失或金额异常。**这只是一次局部图和启发式检查，不能推断完整真实合同、扫描件或 OCR 准确率；租金误读与押金未识别仍是人工核对项。**

外部资料边界：公开报道仅作已核对的部分资料，例如新京报 2026-11-08 报道 <https://m.bjnews.com.cn/detail/1794127917168431.html>；合同图片与报道后续隔离，不把报道后验叙述喂给 OCR，不伪造缺失原件，不上传含个人信息的原图。

## 尚未验证

- 真实合同、真实身份信息、真实用户走查与独立人工标注；本轮的“核对为相符”是页面上的模拟用户操作。
- 完整 PDF/扫描件 OCR 准确率、跨页/跨合同推理、真实文件类型安全扫描、律师或审核员身份与授权。
- 大量并发、跨进程崩溃恢复、对象存储/队列替换、生产部署；当前仍使用本机 PostgreSQL + 进程内 Worker 队列。
- 旧六类入住存证清单与物件补证之间的完整业务统一；本轮保持两套入口并存，只通过既有存证表和导出逻辑衔接。

## 复现

在 `app/` 使用已安装依赖的 `backend/.venv`：

```sh
backend/.venv/bin/python -m pytest backend/tests -q
npm test
npm run build

# 需先启动隔离 API/Worker/Vite，且让 CLI 子进程继承隔离 DATABASE_URL
LEASE_GUARD_URL=http://127.0.0.1:5428/ \
CHROME_PATH='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
node scripts/evidence-smoke.mjs
```

真实模型与第七轮语义复核不参与本轮回归；默认不调用外部模型，不消耗额度。

## 补记：材料证据目录准入回归

演示中曾把 `app/demo/演示上传文件/02_入住存证照片/01_玄关-入住照片.png` 作为换锁维修凭证上传、归档但未核对，随后解除关联；押金核算没有关联它，但 12315 材料草稿的 `evidence_directory` 仍列出了它。原因是 `assemble_material` 原先把本案所有 `archived` 且非 `simulation` 的存证都列入材料，没有检查第八轮的物件关联与用户核对状态。

现在的规则（见 [EVIDENCE.md](../../contracts/EVIDENCE.md#材料证据目录的准入)）：

- 六类旧入住存证清单的 `archived` 记录保持原有语义，继续进入材料。
- `item:<kind>` 等物件补证存证只有在“仍有关联 + 用户已 `check` + 关联时 SHA-256 一致 + 文件完整性校验通过”时才进入证据目录与时间线。
- 归档未核对、已 `detach`、`simulation` 或完整性异常的文件被排除；`check`/`detach` 会使当前草稿或已确认材料失效，需要重新组装。
- 此规则只影响争议材料证据目录；押金核算仍按 `DepositClaim.evidence_item_id` 和合同依据计算，不会因物件补证的 `check` 自动改变支持程度或金额；要用于核算仍需在押金核算页显式关联并重新生成、确认。

新增回归测试 `test_unchecked_or_detached_item_evidence_is_not_listed_in_material` 与 `test_checked_item_evidence_and_legacy_archive_are_listed_in_material` 覆盖：未核对不进入、解除关联后不进入且旧材料失效、已核对物件证据与旧清单证据继续进入。全量后端测试现为 **56 passed**。

## 补记：UI 2.0/B2 对齐进度

在用户批准后，已从 npm 官方 registry（`https://registry.npmjs.org`）仅在 `app/` 项目内安装并接入：`tailwindcss` 4.3.5、`@tailwindcss/vite` 4.3.5、`radix-ui` 1.9.1、`shadcn` 4.24.1（dev）、`lucide-react` 1.94.0、`class-variance-authority` 0.7.1、`@fontsource-variable/geist` 5.3.1、`tw-animate-css` 1.5.0。新增 `app/components.json`、`app/src/index.css`、`app/src/components/ui/*`，并在 Vite 中启用 Tailwind 插件；`src/index.css` 在旧 `styles.css` 之前加载，保留现有认证、合同审查、材料和版本状态逻辑。

本轮在真实 API 之上补了租客侧栏的**三步案件进度**（合同审查 / 押金核算 / 争议材料），数据来自 `listContractReviews`、`listReconciliations`、`listMaterials`，不是 mock；现有七项导航未删除。新增的 `AdvisorWorkbenchView.tsx` 使用 shadcn `Card/Badge/Button/Textarea` 和 `lucide-react` 重写顾问工作台视图，仍走当前真实登录、案件授权、CSRF 和 `/api/v1/handoffs`，没有移植 frontend 的 `?advisor=1` 无登录入口；租客端仍使用既有 `HandoffView`。

修复的 UI 实际问题：

- 核算页右侧两个数值框与左侧输入框不协调：原因是 `.field-label input`、`.field-label select`、`.claim-form select` 没有共享控件样式；已统一 `min-height`、padding、边框、圆角和背景，并为 select 增加非原生外观、箭头和最小宽度。
- 入住存证页 API 不可用时一直显示“正在读取入住存证…”：原因是 `EvidenceView` 在 `data` 为空时忽略了 `error`；已改为显示错误信息和“重新读取入住存证”按钮，重试成功后恢复页面。
- 新增 `ui-regression-smoke.mjs`：检查三步进度数量、核算页右侧数值框与左侧输入框的高度/圆角/宽度、两个 select 的 computed `appearance`，并模拟存证 GET 连接失败后显示错误与重试恢复。

仍存在的缺口：

- 当前 Review/Ledger/Materials 页面仍保留 prototype-ui 的页面实现与自定义 CSS，未整体替换为 frontend 分支的 `Review.tsx`、`Ledger.tsx`、`Materials.tsx` 原组件；B2 的精确文案、布局和部分交互没有全部复刻。
- `CaseProgress` 已提供三步状态，但没有 frontend `Progress.tsx` 的“另开同案/刷新案件”链接。
- `AdvisorWorkbenchView` 是保留当前认证的角色工作台，不是 frontend 的无登录 `?advisor=1` 工作台；frontend 的 `mock.ts`/`mock-agent.ts` 没有进入当前运行链路。
- B2 静态样稿/截图没有移植；旧 `AppHeader`、`Progress.tsx` 等原组件也没有逐文件复制。

**不能把本轮称为 frontend 分支的完整 UI 2.0/B2 验收。** 平台验证范围仅为本机 macOS、Node 26.3.0、Chrome 158、PostgreSQL 16.10；没有进行 Windows 测试，也没有修改现有 Windows 启动脚本。

补记后的隔离浏览器复跑通过 `evidence-smoke.mjs`（两个扣款物件缺口分离 → 回答 → 上传暂存 → Worker 归档 → 用户核对 → 补证重规划 → 旧版本 409 刷新 → 陈述生成原房授权/换房项 → 375px → 刷新恢复）、`browser-smoke.mjs`（租客四项业务 → 顾问授权 → 回填 → 采纳 → 数据管理）和 `ui-regression-smoke.mjs`（三步进度、表单控件、存证 API 连接失败恢复）。**解除关联后的材料证据目录回归只在后端 pytest/API 层验证，没有在 UI 端到端中验证；真实业务数据、真实 OCR 和 frontend 分支完整 UI 2.0/B2 也不在本轮 E2E 范围。**
