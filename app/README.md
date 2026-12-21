# 运行租安

以下路径和命令以 `app/` 为起点。准备 Node.js 22.12 或更高版本、Python 3.12 和 PostgreSQL 16。前端依赖由 [package-lock.json](package-lock.json) 锁定，后端依赖见 [requirements.txt](backend/requirements.txt)。

## macOS 或 Linux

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

## Windows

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

## 连通性检查

打开 [租安首页](http://127.0.0.1:5173/)。在另一个终端执行 `npm test`。这个命令只发两个 GET 请求，每个请求最多等待 5 秒。

| 请求 | 通过条件 | 失败时先查 |
|---|---|---|
| `/` | 返回成功，HTML 标题为“租安 LeaseGuard” | 5173 端口是否由本项目的 Vite 占用 |
| `/api/health` | Vite 转发到 8000，FastAPI 执行 `SELECT 1`，返回 `status=ok` 和 `database=postgresql` | API 是否启动、代理目标及数据库连接是否正确 |

检查不会写入业务数据，也不验证页面交互、Worker、业务规则或模型。若首页正常但合同处理一直等待，请检查 Worker 日志。构建命令为 `npm run build`，输出在 `dist/`。运行时接口见 [FastAPI 文档](http://127.0.0.1:8000/docs)。

## 账号与模型

网页只开放租客注册。租客用手机号登录，工作人员用用户名登录。首次创建管理员时，先激活虚拟环境。macOS 或 Linux 使用 `source backend/.venv/bin/activate`，Windows PowerShell 使用 `.\backend\.venv\Scripts\Activate.ps1`。运行以下命令，按提示输入至少 12 位密码。

```sh
python -m backend.cli bootstrap-admin --username admin.one --display-name 管理员
```

管理员可发放或停用工作人员账号。运维人员可用 `python -m backend.cli reset-password --username 用户名` 重置工作人员密码。重置会撤销该账号的全部会话。

本地识别、规则初筛和押金核对无需模型密钥。启用可选模型时，按[模型配置](contracts/SEMANTIC.md)设置 API 进程环境或 `app/.env`。[风险审查](contracts/RISKS.md)会在用户预览并授权后发送选中的条文。专项追问和下一步建议另行授权，仅用于合成材料。请勿把密钥放进 `VITE_` 变量。
