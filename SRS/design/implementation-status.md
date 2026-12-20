# 当前软件版本与实现状态

本文记录 `prototype` 分支中 `app/` 的实际实现，更新时间为 2026-12-20。`requirements/` 描述产品要求和后续目标；要确认某个能力是否已经写进当前软件，以本文和代码为准。

## 1. 版本基线

本机验证环境为 Windows、Node.js 24.18.0、npm 11.16.0、Python 3.12.7 和 PostgreSQL 16.10。项目声明的最低运行条件仍是 Node.js 20 和 Python 3.12。

| 层次 | 当前组件 | 锁定版本 | 用途 |
|---|---|---|---|
| 前端 | React / React DOM | 19.3.1 | 浏览器单页应用 |
| 前端工具 | TypeScript / Vite / Vitest | 5.9.3 / 7.3.8 / 5.1.2 | 类型检查、开发服务器、构建与单元测试 |
| 浏览器验证 | puppeteer-core | 26.3.0 | 调用本机 Chrome 跑完整流程 |
| API | FastAPI / Uvicorn | 0.128.0 / 0.40.0 | HTTP 接口与 Cookie 会话 |
| 数据层 | PostgreSQL / SQLAlchemy / Alembic | 16.10 / 2.0.46 / 1.18.4 | 业务数据、任务队列与迁移 |
| 配置与校验 | pydantic-settings / python-multipart | 2.13.1 / 0.20.0 | 环境配置、表单与请求校验 |
| 密码 | argon2-cffi | 25.1.0 | Argon2id 密码哈希 |
| 文档处理 | pypdf / PyMuPDF / rapidocr-onnxruntime / reportlab | 6.1.1 / 1.26.5 / 1.4.4 / 4.4.6 | PDF 读取、页面渲染、本地 OCR、PDF 生成 |
| 规则 | PyYAML | 6.0.5 | 安全读取 YAML 规则 |

依赖声明见 [`app/package.json`](../../app/package.json) 和 [`app/backend/requirements.txt`](../../app/backend/requirements.txt)，前端锁定结果见 [`app/package-lock.json`](../../app/package-lock.json)。

## 2. 当前运行结构

```mermaid
flowchart LR
    B["浏览器<br/>React 单页应用"] -->|"HTTP /api 请求"| V["Vite 开发服务器<br/>127.0.0.1:5173"]
    V -->|"代理 /api"| A["FastAPI<br/>127.0.0.1:8000"]
    A -->|"事务读写"| P[("PostgreSQL 16<br/>127.0.0.1:55432")]
    A -->|"原文件与生成物"| F[("本地目录<br/>backend/.data/sha256")]
    W["独立 Worker<br/>backend.cli worker"] -->|"轮询 processing_jobs"| P
    W -->|"读取与写入文件"| F
    W -->|"本地 OCR / 规则 / PDF"| L["文档与规则引擎"]
```

API 和 Worker 运行同一套 Python 代码，是两个独立进程。API 把长任务写入 `processing_jobs`，Worker 轮询队列并更新阶段、进度和结果。前端通过轮询任务接口和业务记录接口取得状态，没有使用 Redis、Celery、MinIO、SSE 或外部模型服务。

文件按内容 SHA-256 寻址，存放在 `app/backend/.data/sha256/`。相同内容在同一案件内复用记录；不同案件保存独立的 `stored_files` 记录，但可以指向同一个内容文件。删除操作会先检查是否还有记录引用该内容，再决定是否移除磁盘文件。

## 3. 仓库目录

| 路径 | 内容 |
|---|---|
| `SRS/` | 需求、设计、示例与品牌说明，除品牌图片外都是 Markdown |
| `app/backend/` | FastAPI、SQLAlchemy 模型、领域接口、Worker、规则、文档处理和迁移 |
| `app/src/` | React 页面、接口客户端、组件、样式与单元测试 |
| `app/scripts/` | PostgreSQL 管理脚本和浏览器流程验证脚本 |
| `app/start-all.mjs`、`app/start-all.ps1` | Windows 本机一键启动入口 |

## 4. 账号、会话与权限

网页注册只创建 `tenant` 账号。租客提交中国大陆 11 位手机号、2 至 40 字称呼、至少 8 位密码和同意版本。工作人员账号由管理员通过接口或命令行发放，创建时必须给出至少 12 位初始密码。登录页只有“登录”和“注册”两个主选项，统一用账号和密码登录，角色取自 `users.role`。

| 角色 | 获取方式 | 当前可执行范围 |
|---|---|---|
| 租客 `tenant` | 网页注册 | 创建案件，使用四项主要业务，授权顾问，导出或删除个人数据 |
| 法律顾问 `counsel` | 管理员发放 | 只查看已获授权的案件，接单并回填人工交接意见 |
| 运营标注员 `operator` | 管理员发放 | 创建、校验和回归规则版本 |
| 系统管理员 `admin` | 命令行或管理员发放 | 发放和停用工作人员，重置工作人员密码，灰度、发布和回滚规则，查看审计 |

会话使用 HttpOnly Cookie，数据库只保存令牌哈希。修改数据的请求还要校验 `X-CSRF-Token`。密码采用 Argon2id，登录连续失败 5 次会锁定 15 分钟。租客会话默认 7 天，工作人员会话默认 8 小时。

管理员可以按用户 ID 调用 `POST /api/admin/staff-accounts/{user_id}/reset-password`，系统运维可以按用户名运行命令行重置。重置会更新密码哈希、撤销该账号已有会话并写入审计。按要求，前端暂时没有重置密码入口。

## 5. 数据库表

当前模型有 17 张表，Alembic 头版本为 `c4e8f2a1b7d9`。原规则演示用的 `system_state` 表已在迁移中删除。

| 表 | 保存内容 |
|---|---|
| `users` | 租客与工作人员账号、角色、状态、密码哈希、登录失败计数 |
| `consent_records` | 租客同意的版本与时间 |
| `user_sessions` | 会话令牌哈希、CSRF 令牌、有效期与撤销时间 |
| `cases` | 案件所有者、标题、基础状态和修订号 |
| `case_access` | 顾问与具体案件的授权关系 |
| `audit_events` | 登录、确认、导出、删除、交接、规则发布等操作记录 |
| `stored_files` | 上传件和生成物的名称、类型、大小、SHA-256、存储键与所属案件 |
| `processing_jobs` | 异步任务类型、阶段、进度、负载、结果、错误与重试次数 |
| `contract_reviews` | 合同页面文本、识别字段、风险项、缺失条款、修订函和确认信息 |
| `evidence_items` | 入住存证清单项、模拟拍摄时间、归档状态与哈希链值 |
| `deposit_claims` | 房东主张、金额、类别、合同依据与关联存证 |
| `reconciliations` | 核算版本、押金、逐项支持程度、参考返还区间和输入哈希 |
| `handoff_tasks` | 人工交接触发原因、快照、接单顾问、意见与升级时间 |
| `rule_versions` | YAML 规则、城市、生效日期、回归集、指标与发布状态 |
| `dispute_materials` | 争议通道、材料草稿、绑定的核算版本、确认与导出文件 |
| `notifications` | 站内通知与所属用户 |
| `data_requests` | 个人数据导出与删除请求的结果 |

## 6. 已实现的业务模块

账户、案件和审计接口位于 `/api/`，领域接口位于 `/api/v1/`。

| 模块 | 当前能力 | 主要接口 |
|---|---|---|
| 账户与案件 | 注册、统一登录、退出、工作人员发放与停用、密码重置、案件读取与乐观锁、租客改名自有案件、租客删除自有案件及级联文件清理、顾问授权 | `/api/auth/*`、`/api/admin/staff-accounts*`、`/api/cases*`、`/api/v1/cases/{id}/access` |
| 合同审查 | 上传 PDF、文本或图片，后台提取文字并运行本地 OCR，识别金额和租期等字段，匹配 YAML 规则，修正低置信页面，确认并导出修订函 PDF | `/api/v1/cases/{id}/contract-reviews`、`/api/v1/contract-reviews/{id}/*`、`/api/v1/jobs/{id}` |
| 入住存证 | 六类清单，多文件上传与 SHA-256，暂存，整栏全部归档，哈希链与删除后重排，批量删除与无引用文件清理，完整性复验，导出 PDF、JSON 和哈希清单 | `/api/v1/cases/{id}/evidence`、`/api/v1/evidence/{id}/archive`、`/api/v1/cases/{id}/evidence/export` |
| 押金核算 | 录入和删除房东主张，关联合同依据与归档证据，生成支持程度和参考返还区间，确认后锁定当前版本 | `/api/v1/cases/{id}/claims`、`/api/v1/cases/{id}/reconciliations`、`/api/v1/reconciliations/{id}/confirm` |
| 争议材料 | 按 12315、人民调解或小额诉讼通道组装草稿，绑定已确认核算，确认后导出带水印 PDF | `/api/v1/cases/{id}/materials`、`/api/v1/materials/{id}/confirm`、`/api/v1/materials/{id}/export` |
| 人工交接 | 主动请求或阈值触发建单，顾问接单与回填，租客采纳或拒绝，待接单超过 48 小时通知管理员 | `/api/v1/handoffs*`、`/api/v1/cases/{id}/handoffs` |
| 规则运营 | 创建 YAML 草稿、结构校验、标注回归、灰度、全量发布和回滚；内置 `v0.1-demo` 不可回滚 | `/api/v1/rule-versions*` |
| 通知与个人数据 | 站内通知、个人数据 JSON 导出、租客自助删除和账号匿名化；通知不记录已读状态 | `/api/v1/notifications`、`/api/v1/me/export`、`/api/v1/me/deletion` |

## 7. 状态变化与失效规则

合同修正页面文字后会重新识别字段、拆分条款和匹配规则，提升审查修订号并清除审查确认。仍有低置信页面时，服务端拒绝确认合同审查。

房东主张新增或删除后，当前草稿或已确认核算变为 `superseded`，关联争议材料变为 `invalidated`，需要重新生成核算。入住存证完成归档时执行同样的失效处理。

核算只能确认最新且仍为草稿的版本。确认前服务端会重新计算主张输入哈希，输入变化时拒绝确认。争议材料只能引用已确认的核算，确认、导出时还会再次检查核算状态。

租客采纳顾问意见后，既有争议材料失效，需要重新组装。租客拒绝意见时保留原核算和材料。

规则版本依次经历 `draft`、`validated`、`regression_passed` 或 `rejected`、`gray`、`released`、`superseded` 或 `rolled_back`。运营标注员负责创建、校验和回归，管理员负责灰度、全量发布和回滚。回滚会恢复上一有效版本。

## 8. 后台任务

当前 Worker 处理三类任务：

| 任务 | 执行内容 | 失败处理 |
|---|---|---|
| `contract_review` | 提取页面，低置信时调用 RapidOCR，识别字段、拆分条款、匹配规则并生成通知 | 最多 3 次尝试，间隔按 30 秒乘尝试次数增加，最终标记失败 |
| `evidence_archive` | 复核文件哈希，按归档顺序计算前一项哈希、证据 ID 和文件哈希组成的链值，然后写入失效状态 | 校验失败时任务重试，最终失败 |
| `handoff_escalation` | 查找超过 48 小时仍待接单的任务，给有效管理员写入站内通知 | 存在有效管理员时，由 Worker 每分钟尝试调度一次 |

前端在合同审查后轮询任务和审查记录。存证归档后轮询存证列表，直到该项状态变为 `archived`。

## 9. 命令与脚本

在 `app/` 目录执行：

| 命令 | 作用 |
|---|---|
| `npm run start:all` | 检查并启动 PostgreSQL，执行迁移，启动 API、Worker 和 Vite |
| `npm run dev:api` | 单独启动 FastAPI |
| `npm run dev:worker` | 单独启动后台 Worker |
| `npm run dev` | 单独启动 Vite |
| `npm run db:init` | 初始化本地 PostgreSQL 集群、数据库与本地密钥文件 |
| `npm run db:start` / `npm run db:stop` | 启动或停止 PostgreSQL |
| `npm run db:migrate` | 执行 Alembic 迁移 |
| `npm run db:backup` | 用 `pg_dump` 把开发库导出到本机备份目录 |
| `npm test` | 运行前端 Vitest 单元测试 |
| `npm run test:api` | 连接 `leaseguard_test` 运行后端测试 |
| `npm run build` | 执行 TypeScript 构建和 Vite 生产构建 |
| `npm run smoke` | 使用本机 Chrome 回放主要页面流程 |

后端命令行还提供工作人员账号操作：

```powershell
backend\.venv\Scripts\python.exe -m backend.cli bootstrap-admin --username admin.one --display-name 管理员
backend\.venv\Scripts\python.exe -m backend.cli reset-password --username counsel.lin
backend\.venv\Scripts\python.exe -m backend.cli worker --once
```

前两个账号命令支持 `--password-stdin`。`worker --once` 只处理一个已到期任务。

## 10. 当前验证结果

2026-12-20 在本机完成以下验证：

- 后端测试 13 项通过，覆盖注册与密码登录、统一工作人员登录、会话撤销、CSRF、角色越权、案件隔离、密码重置、合同审查、存证、核算、材料、人工交接、规则回归发布回滚、个人数据导出删除和登录锁定。
- 前端 Vitest 3 项通过，覆盖金额格式、空值显示和时间格式。
- `tsc` 严格检查、未使用变量检查和 Vite 生产构建通过。
- `alembic check` 无待生成迁移。
- 浏览器回放脚本覆盖租客四项业务、管理员发放账号、顾问接单回填和租客采纳意见。该脚本会向开发库写入测试账号与案件，运行前应知道这一点。

## 11. 与产品目标的差距

当前分支实现的是本机可运行原型，尚未实现生产部署和部分 SRS 目标：

| 产品目标 | 当前状态 |
|---|---|
| Docker Compose、TLS 1.3、反向代理、Redis、Celery、MinIO | 未接入；现用本机进程、PostgreSQL 队列表和本地文件目录 |
| 外部模型网关、字段脱敏、出域网关与费用预算 | 未接入；风险识别使用本地 YAML 关键词规则，OCR、规则和 PDF 都在本机运行 |
| PP-StructureV3 或 Docling 的中文合同版面识别 | 未接入；当前用 pypdf 提取文字，文本不足时用 RapidOCR 识别页面图片 |
| 短信、邮件通知和第三方可信时间戳 | 未接入；通知写入站内消息，时间戳标记为模拟 |
| WAL 归档、对象存储版本备份、RPO/RTO 演练 | 未实现；只提供手动 `pg_dump` 脚本 |
| 15 个工作日内完成删除并处理备份副本 | 未实现；当前租客自助删除会立即清理数据库记录、匿名化账号并移除无引用文件，不处理历史备份 |
| 合规规则库与真实法律依据 | 未接入；内置 `v0.1-demo` 只含上海三条流程演示规则 |
| 存证清单粒度 | 当前为六类清单；SRS 的十四项细分清单尚未实现 |
| 争议材料时效日历、补正提醒和脱敏草稿 | 当前只生成基础材料、归档时间线和通道清单，没有日历、独立提醒或代名化流程 |
| 规则灰度 | 当前以 `gray` 状态控制后续发布，没有按 10% 会话分流的路由层 |
| 管理界面重置密码 | 按当前要求保留接口和命令行，不提供前端入口 |

## 12. 前端界面移植（来自 frontend 分支，2026-12-20）

在保持 `prototype` 的后端、数据库（PostgreSQL 16 + Alembic）、接口与登录/角色逻辑不变的前提下，前端（`app/src/`、`app/public/media/`、`app/scripts/browser-smoke.mjs`）从 `frontend` 分支参考移植了以下界面与体验：

| 项目 | 当前实现 |
|---|---|
| 登录入口 | 打开页面后直接进入登录页或当前会话的工作台；进入介绍页、幕布过渡和重播入口已移除 |
| 普通租客工作区 | 侧栏导航只显示主标题，不显示副标题及底部业务状态、重播介绍和退出账号区；顶部不显示「租安工作台」面包屑与「服务端业务状态」徽标；页脚保留授权边界入口，不显示工具与数据库说明；退出账号可从右上角用户菜单使用 |
| 案件总览 | 不显示蓝色介绍栏、业务线路标题和「下一步」区；合同审查、入住存证、押金核算、争议材料四张卡片排在左侧，站内通知面板位于右侧 |
| 页面头部 | 各页面不显示开头的序号、主标题和说明；上传合同、导出存证包、请求人工复核、导出个人数据等操作仍保留在顶部操作栏 |
| 标题与间距 | 登录、合同审查、押金核算、争议材料、人工交接、授权与数据、规则运营和账号发放页面删除重复眉题与说明；统一输入框、下拉框和按钮高度与间距，下拉框与主要输入框统一为 12px 圆角，补齐管理面板内边距，修复侧栏状态文字挤压、规则版本列表宽度和顾问工作台重复快照 |
| 入住存证页面 | 六类归档各自成为上下排布的独立面板，上方为类别、状态和操作按钮，下方照片每行最多四张；支持多文件上传、整栏全部归档、多选与全选删除、删除确认和点击放大。放大层固定在当前视口中心，打开时不改变滚动位置，并锁住背景点击与滚动。不显示归档比例、拍摄提示、文件哈希值、文件地址和「模拟时间」，照片不显示检查项标题。照片预览使用 `GET /api/v1/downloads/{token}?inline=1`，不带参数时仍按附件下载 |
| 界面配图 | `app/public/media/` 3 张 Pexels 装饰图，用于登录页及合同审查、争议材料、人工交接的空状态；均带「装饰示意图 · 非案件证据／非案件材料」，来源许可见 `app/public/media/CREDITS.md` |
| 左侧案件记录 | 租客/顾问侧栏显示服务端案件列表（`GET /api/cases`），可点击切换（视图以 `caseId` 重新挂载）；租客可在「当前案件」卡片点「改名」修改当前案件名称（`PUT /api/cases/{id}`，保留状态并带版本号），也可「＋ 新建案件」（`POST /api/cases`）或经确认删除单个自有案件（`DELETE /api/cases/{id}`）。删除当前案件后切到下一案件，删除最后一个案件后显示空态；不使用 `localStorage` 存案件 |
| 双栏对齐 | 争议材料的当前文书与材料确认位于同一网格行并等高，事实时间线位于下一行；授权与数据的存储与处理位置、数据与权限原则等高对齐 |
| 合同审查文档工作台 | 合同审查页改为「左侧合同纸 + 右侧意见栏」：左侧逐页原文（页签、衬线文本域、保存修正），右侧风险清单与风险卡；确认、修订函导出与逐页修正逻辑不变 |
| 顺带修复 | 上传完成后原文文本域未同步（依赖加入 `active.updated_at`）；签名下载改用原始文件名（不再一律 `{uuid}.bin`）；规则发布在生效日期未到时保留旧版继续生效（避免出现“无可用规则版本”空窗），且规则模板默认生效日期改为当天；授权顾问后按钮显示「已授权」并在授权区就地提示结果；顾问工作台任务快照长 JSON 撑宽布局导致右侧复核意见表单被挤出屏幕的问题（快照限宽限高可滚动、自动换行）；复核意见表单就地校验与字数统计；交接任务只显示当前案件（避免多案件时把意见提交到另一案件任务）；冒烟脚本等待顾问账号列表出现的竞态；`scripts/db.ps1` 支持 `LEASE_GUARD_HOME` 以兼容非 ASCII Windows 用户名/安装路径 |
| 演示输入文件 | `app/demo/` 提供一套合成演示文件：合同 `contract-3500.txt/.pdf/.png`（命中 3 条演示规则：2 高 1 中）与六类存证图 `evidence-01..06`（玄关/客厅/卧室/厨房/卫生间/阳台）；另有规则运营演示用的 `rule-v0.2-demo.yaml` 与 `regression-v0.2-demo.json`，以及 `generate_demo.py` 与使用说明 `demo/README.md` |

当前验证：`npm run build` 通过；`npm test` 3 passed；`npm run test:api` 17 passed，新增用例覆盖同一栏多张照片全部归档、批量删除与哈希链重排、删除自有案件时清理关联文件并保留其他案件共享内容、案件改名的权限与版本校验，以及通知不再返回已读状态且旧标记已读接口已移除。`npm run smoke` 覆盖注册登录、四项业务、顾问授权/意见/采纳和数据管理。Alembic 迁移已应用并确认无模型差异。界面说明已同步在 `app/README.md`、入住存证与共享规则需求以及 `SRS/README.md`。
