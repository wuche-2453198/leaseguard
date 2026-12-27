# 运行租安

以下路径和命令以 `app/` 为起点。准备 Node.js 22.12 或更高版本、Python 3.12 和 PostgreSQL 16。前端依赖由 [package-lock.json](package-lock.json) 锁定，后端依赖见 [requirements.txt](backend/requirements.txt)。

> **部署到云服务器**：见 [云服务器部署指南](../docs/deployment.md)（Docker Compose，另附当前服务器原生部署记录 [DEPLOYMENT_REPORT.md](../DEPLOYMENT_REPORT.md)）。本文件主要说明本地开发运行；云服务器上不要用 Vite 开发服务器对外提供服务。

## 本地运行（macOS 或 Linux）

首次安装依赖。

```sh
npm ci
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
```

使用已有的本机 PostgreSQL 数据库，应用账号需要有建表权限。如果已有 `backend/.env.local`，先确认它指向目标库及对应的文件目录。新环境可按下面的格式填写，替换连接信息和密钥。密钥可用 `python3 -c "import secrets; print(secrets.token_hex(32))"` 生成。

```dotenv
DATABASE_URL=postgresql+psycopg://用户名:密码@127.0.0.1:5432/数据库名
APP_SECRET=替换为本机随机密钥
APP_ORIGIN=http://127.0.0.1:5173
```

数据库启动后，首次使用或拉取新迁移时执行以下命令。升级已有库前先备份数据库和文件目录。

```sh
(cd backend && .venv/bin/python -m alembic upgrade head)
```

在三个终端中分别启动 API、Worker 和前端。三个终端的工作目录均为 `app/`。

```sh
backend/.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
backend/.venv/bin/python -m backend.cli worker
npm run dev
```

## 本地运行（Windows）

将 PostgreSQL 16 便携版放在 `%LOCALAPPDATA%\LeaseGuard\pgsql-16`。路径含中文时，可改放到 `C:\LeaseGuard\pgsql-16`，在各终端设置 `$env:LEASE_GUARD_HOME = 'C:\LeaseGuard'`。

```powershell
npm ci
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm run db:init
npm run start:all
```

只在首次安装时运行 `db:init`。它创建本地开发库 `leaseguard_dev`，监听 `127.0.0.1:55432`，将连接信息和密钥写入 `backend/.env.local`。以后用 `npm run start:all` 启动数据库、应用迁移并运行三个进程。按 Ctrl+C 停止应用后，用 `npm run db:stop` 关闭数据库。

数据库脚本还提供 `db:start`、`db:migrate` 和 `db:backup`。备份命令只导出开发库，上传件和生成物需另行备份。文件默认在 `backend/.data/`，可用 `STORAGE_ROOT` 指定其他目录。API 和 Worker 必须使用同一套数据库和文件。

## 检查服务是否正常

本地三个进程启动后：

```sh
curl -fsS http://127.0.0.1:8000/api/health
# {"status":"ok","database":"postgresql"}

curl -fsS http://127.0.0.1:5173/ | head -5
```

`/api/health` 会执行一次数据库查询后返回 `status=ok`。该检查不写入业务数据，也不验证 Worker、业务规则或模型。若首页正常但合同处理一直等待，请检查 Worker 日志。构建命令为 `npm run build`，输出在 `dist/`；生产环境建议由 Nginx 托管 `dist/` 并反向代理 `/api`。运行时接口见 [FastAPI 文档](http://127.0.0.1:8000/docs)。

也可以打开 [租安首页](http://127.0.0.1:5173/)，在另一个终端进入 `app/` 执行 `npm test`（只发两个 GET 请求，每个最多等待 5 秒，不写业务数据）：

| 请求 | 通过条件 | 失败时先查 |
|---|---|---|
| `/` | 返回成功，HTML 标题包含“租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台” | 5173 端口是否由本项目的 Vite 占用 |
| `/api/health` | Vite 转发到 8000，FastAPI 执行 `SELECT 1`，返回 `status=ok` 和 `database=postgresql` | API 是否启动、代理目标及数据库连接是否正确 |

该检查不验证页面交互、Worker、业务规则或模型。应用实测、修复与验收脚本见 [reports/README.md](../reports/README.md)。

## 页面与路由

| 路径 | 页面 | 说明 |
|---|---|---|
| `/`、`/home` | 营销首页 | 滚动高亮导航、Hero 交互（案卷倾斜/悬停预览/押金去向条）、四条线路预览、示例推演、隐私与数据、FAQ；未登录 CTA 去 `/login`、`/register`，已登录 CTA 进工作台或 `/cases` |
| `/login`、`/register` | 登录 / 注册 | 左侧品牌封面固定在视口（`position: sticky`），右侧表单独立滚动；支持“返回首页” |
| `/cases` | 案件列表 | 当前案件、示例标记、地址、更新时间与“进入案件”；租客/顾问可用；侧边栏“全部案件”可达 |
| `/cases/:caseId/:view` | 案件工作台 | `overview`、`review`、`evidence`、`deposit`、`dispute`、`handoff`、`authority` |
| `/workspace` | 工作台入口 | 加载案件后落到当前案件路由；首页“进入我的工作台”指向这里 |
| `/:role/:view` | 角色视图 | `tenant` / `counsel` / `operator` / `admin`，如 `/tenant/authority`、`/admin/authority` |

路由由 `src/App.tsx` 统一处理：`/` 首页、`/login`、`/register`、`/cases` 与案件工作台；未登录访问工作台会先进入登录页，登录后回到原目标。

## 环境变量

后端通过环境变量或 `backend/.env.local` 读取配置（环境变量优先）：

| 变量 | 说明 |
|---|---|
| `DATABASE_URL` | 必填。如 `postgresql+psycopg://用户:密码@主机:5432/库名` |
| `APP_SECRET` | 必填。会话与令牌密钥，生产环境请用 `openssl rand -hex 32` 生成 |
| `APP_ORIGIN` | 浏览器访问站点的地址（不带结尾斜杠），同时用于 CORS 与会话安全策略 |
| `ENVIRONMENT` | 默认 `development`。`production` 时会话 Cookie 带 `Secure`，必须通过 HTTPS 访问 |
| `STORAGE_ROOT` | 上传原件与生成物的目录，默认 `backend/.data`；API 与 Worker 必须指向同一目录 |
| `SESSION_COOKIE` | 可选，默认 `leaseguard_session` |
| `LG_PROVIDER` | 可选模型提供方：`deepseek`（默认）或 `tongji` |
| `LG_BASE_URL` / `LG_MODEL` / `LG_API_KEY` | 可选模型接入配置；见[模型配置](contracts/SEMANTIC.md) |

## 账号与模型

网页只开放租客注册。租客用手机号登录，工作人员用用户名登录。首次创建管理员时，先激活虚拟环境。macOS 或 Linux 使用 `source backend/.venv/bin/activate`，Windows PowerShell 使用 `.\backend\.venv\Scripts\Activate.ps1`。运行以下命令，按提示输入至少 12 位密码。

```sh
python -m backend.cli bootstrap-admin --username admin.one --display-name 管理员
```

管理员可发放或停用工作人员账号。运维人员可用 `python -m backend.cli reset-password --username 用户名` 重置工作人员密码。重置会撤销该账号的全部会话。在 Docker 部署中，这两个命令用 `docker compose exec api ...` 执行，见 [云服务器部署指南](../docs/deployment.md#初始化管理员)。

本地识别、规则初筛和押金核对无需模型密钥。启用可选模型时，按[模型配置](contracts/SEMANTIC.md)设置 API 进程环境或 `app/.env`。[风险审查](contracts/RISKS.md)会在用户预览并授权后发送选中的条文。专项追问和下一步建议另行授权，仅用于合成材料。请勿把密钥放进 `VITE_` 变量。

## 安全与上线注意

- 生产环境使用 HTTPS，并设置 `ENVIRONMENT=production`、`APP_ORIGIN=https://你的域名`。
- 不要对外暴露 8000（API）或 5432（数据库）端口；只开放 80/443 给反向代理或负载均衡。
- `index.html` 里的 `canonical` / `og:url` / `og:image` 目前使用占位域名 `https://leaseguard.example/`，有正式域名后请替换。
- 示例数据均为合成数据；不要把真实租约、身份材料、密钥或本地数据库提交进仓库。

## 自动验收与迭代记录

- 三轮可用性实测与修复、首页实测与修复、导航/Hero/注册页交互、总览通知布局与云部署实测的统一索引：[reports/README.md](../reports/README.md)。
- 2026-12-28 云部署与线上实测：[云部署实测报告](../reports/README.md)（报告状态见 reports 索引）与 [DEPLOYMENT_REPORT.md](../DEPLOYMENT_REPORT.md)。
- 最近一次应用验证：`npm run build`、`npm test` 通过；首页 99 项、路由/CTA 38 项、交互与注册页 77 项自动断言通过；线上管理员与租客关键页面实机复核无报错。
