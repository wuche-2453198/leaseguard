# 租安 LeaseGuard MVP

## 第九轮 · 合同金额识别与存证准入

合同审查现在会标出可疑的金额，展示局部图、候选和有分歧的读数。租客对照原件修正后才能继续。核算页可更换或解除扣款主张所用的存证，争议材料页可核对文件摘要和对应主张。两处使用同一套准入规则。

本轮沿用 `ca0925940001`。请同步更新前端、API 和 Worker。旧图片需要重新上传审查才有局部识别结果。旧核算若引用过存证，需要重新生成并确认。没有证据快照的历史材料需重新组装。保留历史记录，无需清库。

- [公开资料复测、合成对照和开发记录](evidence/agent/round9.md)
- [金额字段和人工校正接口](contracts/AGENT.md) · [证据准入和关联接口](contracts/EVIDENCE.md)

## 合并 prototype 后的启动与验证

当前联调版合入了 `prototype@2b23950`。登录后可新建、改名和删除自有案件。案件总览和争议材料使用双栏布局。入住存证支持同一区域多图预览、整栏归档与批量删除，物件补证仍由 Agent 按材料类型逐项追问。

升级前先备份数据库，停止旧 API 和 Worker。Windows 在 `app/` 运行 `npm run db:migrate`，其他平台在激活项目 Python 环境后进入 `app/backend/` 执行 `python -m alembic upgrade head`。用 `python -m alembic current` 核对版本 `ca0925940001`，再启动同一版本的 API 和 Worker。此迁移合并了物件上下文和移除通知已读状态的两条历史，旧通知记录保留，已读时间列会被移除。

- [物件补证与删除联动](contracts/EVIDENCE.md)
- [合并前后的公开资料对照基线](evidence/agent/round8-public.md)

## 第八轮 · 物件补证与真实归档

在 `agent-integration` 的第六、七轮基础上，入住存证页新增「物件与材料补证」面板：按物件和材料类型分开列出缺口，先记录“能提供/暂时没有”，再上传暂存、由 Worker 完成归档、最后逐项核对。原房授权与换房权属是两个独立核对项；同一文件内容不能同时填两个缺口。迁移 `b8100de00002` 在 `cases` 上增加 `item_context` JSONB 列。

争议材料只列入准入的已归档证据：六类旧入住清单保持原语义；物件补证文件必须仍关联、已核对且哈希一致。归档未核对或已解除关联的物件文件不会进入 12315 等材料草稿，`check`/`detach` 会使旧材料失效。租客侧栏另有三步案件进度（审查/核算/材料），读取真实 API 状态。已按授权接入 Tailwind v4、shadcn/Radix 组件与 Geist 字体；顾问工作台视图使用 shadcn 组件并保留当前真实登录/授权。核算页控件样式与存证页 API 错误恢复已修复，见[第八轮补记](evidence/agent/round8.md#补记ui-20b2-对齐进度)。

- [接口、状态与复现](contracts/EVIDENCE.md)
- [第八轮开发、实测与局限](evidence/agent/round8.md)

## 第七轮 · 可选同济模型复核

在第六轮环境中配置同济模型，使用[双冲突合成样例](demo/contract-semantic.txt)。用户先查看将发送的片段并同意，模型再辅助检查自然损耗、维修责任和押金矛盾，最多追问两次。无需新数据库迁移。原有本地流程可以独立运行。

- [服务配置、HTTP 契约与前端状态](contracts/SEMANTIC.md)
- [实验输入、服务调用、失败样例和复测](evidence/agent/round7.md)

## agent-integration 第六轮

进入 app 后先备份已有数据并运行 `npm run db:migrate`，再启动 API、Worker 和网页。新迁移为 `af6100de0001`。用[双押金合成合同](demo/contract-agent-conflict.txt)体验候选核对、刷新恢复与核算联动。旧审查需重新分析才会生成待办。本轮运行本地编排，无需模型密钥。

- [前后端接口与接入步骤](contracts/AGENT.md)
- [开发过程、七组 PoC 结果及失败复测](evidence/agent/round6.md)

## 运行说明

这是基于 `SRS/` 文档实现的浏览器端原型。React 前端通过 FastAPI 接口访问本机 PostgreSQL 16。案件、账号、会话、确认记录与审计保存在数据库中，浏览器不使用 `localStorage` 作为权威存储。

当前锁定版本为 React 19.3.1、TypeScript 5.9.3、Vite 7.3.8、Python 3.12、FastAPI 0.128.0、SQLAlchemy 2.0.46、Alembic 1.18.4 和 PostgreSQL 16.10。文档处理使用 pypdf、PyMuPDF、RapidOCR 和 reportlab，规则使用 PyYAML。完整对照、接口清单和未实现项见 [当前软件版本与实现状态](../SRS/design/implementation-status.md)。

## 首次准备

需要 Node.js 20 或更高版本、Python 3.12，以及 PostgreSQL 16 Windows 便携版。当前工作机已经安装到 `%LOCALAPPDATA%\LeaseGuard\pgsql-16`。

```powershell
cd app
npm install
python -m venv --without-pip backend\.venv
python -m pip --python backend\.venv\Scripts\python.exe install -r backend\requirements.txt
npm run db:init
npm run db:migrate
```

`db:init` 在 `%LOCALAPPDATA%\LeaseGuard\data\pg16` 建立 PostgreSQL 集群，只监听 `127.0.0.1:55432`，并创建 `leaseguard_dev`、`leaseguard_test` 和普通应用账号 `leaseguard_app`。随机密码与应用密钥保存在被 Git 忽略的 `backend/.env.local`。不要把该文件提交到仓库。

如果 Windows 用户名或安装路径包含中文等非 ASCII 字符，PostgreSQL 16 的 `initdb` 会因二进制路径编码失败。此时把 `pgsql-16` 放到纯 ASCII 目录（例如 `C:\LeaseGuard\pgsql-16`），并在运行 `db:*`、启动脚本或冒烟脚本的终端设置 `LEASE_GUARD_HOME=C:\LeaseGuard`；`scripts/db.ps1` 会优先使用该变量，数据、日志与备份随之落在该目录下；`backend/.env.local` 仍保存在 `backend/` 且不入库。

数据库管理命令：

```powershell
npm run db:start
npm run db:stop
npm run db:migrate
npm run db:backup
```

## 启动

在 `app/` 目录执行以下命令，启动脚本会检查 PostgreSQL、应用数据库迁移，再启动 API、Worker 和前端：

```powershell
npm run start:all
```

也可以直接运行 PowerShell 脚本：

```powershell
powershell -ExecutionPolicy Bypass -File .\start-all.ps1
```

脚本就绪后会显示网页、API 和接口文档地址。按 `Ctrl+C` 会停止 API、Worker 和前端，PostgreSQL 保持运行；需要停止数据库时执行 `npm run db:stop`。

需要分别查看日志时，可以在三个终端中运行：

三个终端都位于 `app/`：

```powershell
npm run dev:api
```

```powershell
npm run dev:worker
```

```powershell
npm run dev
```

前端默认地址是 `http://127.0.0.1:5173/`。Vite 把 `/api` 请求代理到 `127.0.0.1:8000` 的 FastAPI。浏览器不能直接连接 PostgreSQL。

## 账号

网页只允许注册租客账号。租客提交中国大陆手机号、称呼、至少 8 位密码和个人信息处理同意说明。密码使用 Argon2id 哈希保存。之后使用手机号和密码登录。

登录页只有“登录”和“注册”两个主选项。所有用户通过同一登录框提交账号和密码。租客使用手机号，工作人员使用用户名，系统读取用户记录中的角色并进入对应工作台。

法律顾问、运营标注员和系统管理员账号由系统发放。第一个管理员通过命令行建立：

```powershell
backend\.venv\Scripts\python.exe -m backend.cli bootstrap-admin --username admin.one --display-name 管理员
```

命令会隐藏输入并确认密码，密码至少 12 位，管理员创建后立即可用。自动化脚本可以使用 `--password-stdin` 从标准输入读取一次密码。管理员进入“账号发放”页面后可以创建其他工作人员账号、设置初始密码、停用账号和查看状态。

系统运维可以按用户名重置工作人员密码：

```powershell
backend\.venv\Scripts\python.exe -m backend.cli reset-password --username counsel.lin
```

命令会隐藏输入并确认至少 12 位的新密码，自动化脚本同样可以使用 `--password-stdin`。重置后旧密码立即失效，该账号的全部有效会话被撤销；已停用的账号仍保持停用。

后端保留了未来的管理接口 `POST /api/admin/staff-accounts/{user_id}/reset-password`。管理员会话和 CSRF 令牌校验通过后，请求体提交 `{ "password": "至少12位的新密码" }`，响应返回重置结果和账号信息。当前前端不提供重置密码按钮或表单。

## 功能

- 租客案件写入 PostgreSQL，包含修订函、入住存证、押金核算、争议材料、人工交接和授权记录。
- 案件版本使用乐观锁。旧页面提交过期版本时服务端返回 `409`。
- 所有角色共用同一个登录入口，系统按用户记录中的角色进入对应工作台。
- 管理员创建工作人员时设置初始密码，角色改变或停用账号写入审计。
- 顾问只能读取被授权的案件，并且只能回填人工交接内容；系统管理员不能仅凭角色读取案件。
- 规则发布由后端校验阶段和角色。运营标注员创建草稿、校验结构并运行回归；管理员启动灰度、确认全量发布和回滚。
- 修改数据的请求同时校验登录会话和 CSRF 令牌。

## 界面补充（移植自 frontend 分支）

在保留本分支 React 19 + 原生 CSS + 角色导航与全部登录/API/后端逻辑的前提下，前端补充了以下界面与体验（不改变数据库、接口或业务规则）：

- **普通租客工作区**：打开页面后直接进入登录页或当前会话的工作台，不再展示进入介绍页。普通租客的左侧导航只显示主标题，不显示副标题、底部状态、重播介绍和退出账号区；顶部不显示「租安工作台」面包屑与「服务端业务状态」徽标；页脚保留授权边界入口，不再显示工具与数据库说明。退出账号仍可从右上角用户菜单使用。案件总览不显示蓝色介绍栏、业务线路标题和「下一步」区；四项业务卡片排在左侧，站内通知位于右侧。各业务页面不再显示开头的序号、主标题和说明，上传、导出等操作按钮保留在页面顶部右侧。
- **入住存证页面**：六类归档各自成为上下排布的独立面板，上方显示类别、状态和操作按钮，下方按每行四张展示该栏照片。支持一次上传多张照片、一次归档该栏全部暂存照片、多选与全选删除，删除前弹出确认；点击图片可放大查看，放大层固定在当前视口中心，打开时不改变滚动位置，并锁住背景点击与滚动。归档栏不显示「x / x 类已归档」、拍摄提示、文件哈希值、文件地址和「模拟时间」，照片不显示检查项标题。照片通过签名下载链接的 `inline=1` 模式预览，普通下载仍返回附件。
- **标题与间距整理**：删除登录、合同审查、押金核算、争议材料、人工交接、授权与数据、规则运营和账号发放中的重复眉题与说明；统一表单输入框、下拉框和按钮间距，所有下拉框与主要输入框统一为 12px 圆角，补齐管理面板内边距，修复侧栏状态文字挤压、规则版本列表未铺满和顾问工作台重复快照。
- **界面配图**：登录页以及合同审查/争议材料/人工交接的空状态使用 3 张 Pexels 装饰示意图，均标注「装饰示意图 · 非案件证据 / 非案件材料」，来源与许可见 [`public/media/CREDITS.md`](public/media/CREDITS.md)。
- **左侧案件记录**：租客/顾问侧栏在「当前案件」下方显示服务端案件列表（`GET /api/cases`），点击切换案件（相关视图按 `caseId` 重新挂载）；租客可在「当前案件」卡片点「改名」修改当前案件名称（`PUT /api/cases/{id}`，带状态和版本号），也可点「＋ 新建案件」（`POST /api/cases`）或对单个案件点「删除」并在确认后清理该案数据（`DELETE /api/cases/{id}`）。删除当前案件后自动切到下一案件，删除最后一个案件后显示空态；记录不写入 `localStorage`，仍以服务端记录为准。
- **双栏对齐**：争议材料的当前文书与材料确认采用同一行等高布局，事实时间线放在下一行；授权与数据的存储与处理位置、数据与权限原则保持上下边缘对齐。
- **合同审查文档工作台**：合同审查页调整为「左侧合同纸 + 右侧意见栏」——左侧为逐页识别原文（页签 chips、衬线体文本域、保存修正按钮），右侧为风险清单与当前风险卡；保持原有确认、修订函导出与逐页修正逻辑不变。
- 同时修复了「上传后审查完成但原文文本域为空」的更新时序问题（`active.updated_at` 进入同步依赖），以及冒烟脚本在窄屏/非 ASCII 环境下等待顾问账号列表的竞态。
- 修复签名下载的文件名：`/api/v1/downloads/{token}` 从原先固定 `{文件id}.bin` 改为数据库中的原始文件名（`Content-Disposition` 同时带 ASCII `filename` 与 `filename*`），下载修订函/存证包/个人数据等恢复 `.pdf`/`.json`/`.txt` 扩展名。
- 修复规则发布空窗：新规则生效日期在未来时，旧版本继续生效直到新版本生效日（`applicable_rule` 在无已生效 published 版本时回退到最近已生效的旧版本；`release_rule` 仅在生效日期不晚于当天时立即标记旧版 superseded）；`RulesView` 模板默认生效日期改为当天，避免按模板发布后当天无法审查合同。
- 授权顾问体验：点击后按钮变为「正在授权…」→「已授权」，授权区就地显示成功/失败提示与已授权名单（无需滚动到页面顶部看全局提示）。
- 修复顾问工作台布局：任务快照里的长 JSON 不再把页面撑宽，快照区域限宽限高、可滚动并自动换行；右侧「填写复核意见」三段表单稳定显示在快照旁边（此前会被挤出屏幕右侧）。
- 复核意见表单校验提示：三段输入框下方实时显示字数/下限（复核意见至少 10 字，依据与建议至少 2 字）；不足时在表单内就地提示具体哪一项不够，不再只在页面顶部提示。
- 交接任务按当前案件过滤：顾问工作台和租客「人工交接」只列出左侧当前案件下的任务（多案件时可在左侧「案件记录」切换）；避免把复核意见填到另一个案件的任务上，空状态会提示先切换到租客授权的案件。

## 演示文件

[`demo/`](demo/README.md) 里放了一整套浏览器演示用的**合成输入文件**：`contract-3500.txt` / `.pdf` / `.png`（合成租赁合同，命中 3 条演示规则：2 条高风险 + 1 条中风险）和 `evidence-01-entry.png` 至 `evidence-06-balcony.png`（对应玄关/客厅/卧室/厨房/卫生间/阳台六个存证区域，图上带「合成样例 · 非真实证据」标识）；另有 `rule-v0.2-demo.yaml` 与 `regression-v0.2-demo.json` 供「规则运营」页粘贴演示。在页面上传时直接选择 `app/demo/` 下的文件即可，推荐路线见 [`demo/README.md`](demo/README.md)。

## 测试

```powershell
npm test
npm run test:api
npm run build
npm run smoke
```

`npm test` 检查当前前端的金额格式和时间格式。`npm run test:api` 连接真实 `leaseguard_test` 数据库，覆盖统一登录入口、密码注册固定为租客、错误密码、账号锁定、管理员创建工作人员与初始密码登录、管理员接口和命令行重置密码、会话撤销、角色越权、案件隔离、四项主要业务、人工交接、规则发布和个人数据请求。`npm run smoke` 需要 API、Worker、前端和 PostgreSQL 正在运行，并使用本机 Chrome 检查登录页只有两个主选项、租客案件流程（含新建案件/切换）、管理员创建工作人员，以及工作人员通过同一登录页进入工作台。该脚本会向开发库写入测试账号和案件。

## 原型边界

短信登录、微信登录、找回密码和管理界面重置密码尚未实现。登录页统一使用账号和密码，租客使用手机号，工作人员使用用户名。连续 5 次密码错误会锁定账号 15 分钟。管理员创建工作人员时需要设置初始密码并告知对方，系统不保存明文密码。

前端页面已经接入后端领域接口，包括合同审查、入住存证、押金核算、争议材料、人工交接、案件授权、规则运营和个人数据请求。运行中的页面使用服务端任务状态与文件下载链接。默认不调用外部模型；第七轮起可按需启用同济条款语义复核，仍需租客先核对并同意发送片段。当前没有接入 Redis、Celery、MinIO、短信、邮件或可信时间戳服务，通知只写入站内消息。OCR、规则匹配、哈希计算和 PDF 生成都在本机完成。

## 后端领域模块

当前后端已补充以下领域接口，统一位于 `/api/v1/`：

- 合同审查：文件上传、PostgreSQL 任务队列、PDF 文字提取与本地 OCR、演示 YAML 规则匹配、逐页修正、确认和修订函 PDF。
- 入住存证：六类清单、原件 SHA-256、模拟拍摄时间、归档哈希链、完整性复验和 PDF/JSON/哈希清单导出。新归档会使当前核算与争议材料失效。
- 押金核算：房东主张、条款与证据引用、参考返还区间、版本确认和输入变化后的失效处理。
- 人工交接：自动触发条件、顾问接单、意见回填、租客采纳或拒绝，以及 48 小时未接单升级。
- 争议材料：按通道组装、绑定有效核算版本、确认及带水印的 PDF 导出。
- 规则运营：YAML 草稿、结构校验、回归指标比较、灰度、发布和回滚。运营标注员负责草稿到回归，管理员负责灰度、发布和回滚。
- 数据请求：个人数据 JSON 导出和租客自助删除。删除只清理该用户记录和无引用的本机文件，不处理历史备份。

一键启动脚本会同时运行 API、后台 Worker 和前端。分别调试时可以运行：

```powershell
npm run dev:api
npm run dev:worker
npm run dev
```

也可以手动执行一次排队任务：

```powershell
backend\.venv\Scripts\python.exe -m backend.cli worker --once
```

上传文件与导出物保存在 `backend/.data/sha256/`，该目录已被 Git 忽略。API 使用 `processing_jobs` 表和独立 Worker 处理异步任务，没有使用 Redis 或 Celery。演示规则只用于验证流程，不构成法律意见。
