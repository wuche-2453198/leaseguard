# 租安 LeaseGuard

面向个人住宅租客的租房合同风险审查、入住存证、押金核算与争议材料工作台。把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**；系统只做信息整理与风险提示，不构成法律意见。

本分支（`deploy`）是**只包含产品本体**的独立部署分支：单提交、无历史包袱，只保留可运行的 `app/` 与云服务器部署配置；课程文档、原型、实测报告、测试等均不在本分支（保留在 `main`）。

## 功能与页面

- **营销首页** `/`、`/home`：滚动跟手导航、Hero 案卷交互、示例推演、隐私与数据、FAQ
- **注册 / 登录** `/register`、`/login`：租客手机号注册；工作人员用用户名登录
- **案件列表** `/cases`：当前案件、地址与更新时间、进入案件
- **案件工作台** `/cases/:caseId/:view`：
  - `overview` 总览、`review` 合同审查、`evidence` 入住存证、`deposit` 押金核算
  - `dispute` 争议材料、`handoff` 人工交接、`authority` 授权与数据
- **角色视图** `/:role/:view`：`tenant` / `counsel` / `operator` / `admin`
- **工作台入口** `/workspace`

本地识别、规则初筛与押金核算无需模型密钥；模型风险审查与专项追问为可选能力，需要用户逐段预览并授权，见 [app/contracts/SEMANTIC.md](app/contracts/SEMANTIC.md) 与 [app/contracts/RISKS.md](app/contracts/RISKS.md)。

## 云服务器部署（推荐）

### 1. 准备

- 一台 Linux 云服务器（推荐 2 核 4 GB 起，磁盘 ≥ 20 GB；需能访问 Docker Hub 与 PyPI/npm）
- 已安装 Docker Engine 24+ 与 Docker Compose v2（`docker compose version` 可查）
- 云安全组 / 防火墙放行 **80** 端口（使用 HTTPS 时再放行 443）；**不要**放行 8000（API）和 5432（数据库）
- 可选：一个已解析到服务器公网 IP 的域名（正式使用建议配 HTTPS）

### 2. 拉取本分支并配置

```sh
git clone --branch deploy https://github.com/wuche-2453198/leaseguard.git
cd leaseguard
cp .env.example .env
```

编辑 `.env`，至少改这三项（其余按注释说明）：

```dotenv
POSTGRES_PASSWORD=随机字母数字串          # 建议：openssl rand -hex 24
APP_SECRET=随机密钥                       # 建议：openssl rand -hex 32
APP_ORIGIN=http://服务器公网IP            # 或 https://你的域名（结尾不带 /）
ENVIRONMENT=development                   # 纯 HTTP 试用；HTTPS 正式部署改为 production
```

> **HTTP / HTTPS 与登录（重要）**
>
> - `ENVIRONMENT=production` 时会话 Cookie 带 `Secure`，浏览器只会在 **HTTPS** 下发送。此时 `APP_ORIGIN` 必须是 `https://你的域名`，否则无法登录。
> - 直接用 `http://服务器IP` 做临时演示时，必须设 `ENVIRONMENT=development`、`APP_ORIGIN=http://服务器IP`；仅适合合成数据演示，不要承载真实资料。
> - 正式部署推荐：域名 + HTTPS。见下文「HTTPS 方案」。

### 3. 构建并启动

```sh
docker compose up -d --build
docker compose ps
```

首次构建需要拉取镜像并安装 Python / Node 依赖，约 3–8 分钟（取决于网络与机器）。四个服务：

| 服务 | 作用 | 对外端口 |
|---|---|---|
| `web` | Nginx：托管前端静态文件，反向代理 `/api` | `${HTTP_PORT:-80}` → 容器 80 |
| `api` | FastAPI，启动时自动执行数据库迁移 | 仅 compose 内网 8000 |
| `worker` | 后台任务（合同解析、OCR、材料生成等） | 无 |
| `db` | PostgreSQL 16 | 仅 compose 内网 5432 |

### 4. 检查健康状态

```sh
curl -fsS http://127.0.0.1/api/health
# {"status":"ok","database":"postgresql"}

curl -fsS http://127.0.0.1/ | grep -o '<title>[^<]*</title>'
# <title>租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台</title>
```

浏览器打开 `http://服务器公网IP/`（若改了 `HTTP_PORT` 则加上端口）。首页可匿名访问；租客可在 `/register` 自行注册；其他角色由管理员在后台发放。

### 5. 初始化管理员

```sh
docker compose exec api python -m backend.cli bootstrap-admin --username admin.one --display-name 管理员
```

按提示输入至少 12 位密码。非交互方式（如 CI / 脚本）可加 `--password-stdin`：

```sh
printf '%s\n' '请替换为强密码(至少12位)' | docker compose exec -T api python -m backend.cli bootstrap-admin --username admin.one --display-name 管理员 --password-stdin
```

重置工作人员密码（会撤销该账号全部会话）：

```sh
docker compose exec api python -m backend.cli reset-password --username 用户名
```

## HTTPS 方案

### 方案 A：云负载均衡 / CDN 终止 TLS（推荐）

在云厂商负载均衡或 CDN 上配置 HTTPS 证书，回源到服务器 **80** 端口。`.env` 设置为 `ENVIRONMENT=production`、`APP_ORIGIN=https://你的域名`、`HTTP_PORT=80`，服务器安全组只需放行 80（以及负载均衡回源端口），443 由负载均衡承接。

### 方案 B：主机上用 Caddy 自动申请 Let's Encrypt 证书

1. `.env` 中设置 `ENVIRONMENT=production`、`APP_ORIGIN=https://你的域名`、`HTTP_PORT=127.0.0.1:8080`（容器只监听本机，不直接暴露 80）；
2. 安装 Caddy 并配置 `/etc/caddy/Caddyfile`：

```caddyfile
你的域名 {
    reverse_proxy 127.0.0.1:8080
}
```

3. 执行 `sudo systemctl reload caddy`，放行 80/443。

> 用 Nginx + certbot 反代到 `127.0.0.1:8080` 也同样可行。无论哪种方式，只要对外是 HTTPS，就保持 `ENVIRONMENT=production`。

## 配置项（`.env`）

| 变量 | 必填 | 说明 |
|---|---|---|
| `POSTGRES_PASSWORD` | 是 | 数据库密码。只用字母数字（会拼入 `DATABASE_URL`） |
| `APP_SECRET` | 是 | 会话与令牌密钥，`openssl rand -hex 32` 生成 |
| `APP_ORIGIN` | 是 | 浏览器访问站点的完整地址（不带结尾 `/`），用于 CORS 与会话安全策略 |
| `ENVIRONMENT` | 否 | 默认 `production`；纯 HTTP 演示用 `development` |
| `HTTP_PORT` | 否 | Web 端口映射，默认 `80`；反代场景可设 `127.0.0.1:8080` |
| `LG_PROVIDER` / `LG_BASE_URL` / `LG_MODEL` / `LG_API_KEY` | 否 | 可选模型能力配置，支持 `deepseek` 与 `tongji`，见 [SEMANTIC.md](app/contracts/SEMANTIC.md) |

`.env` 同时通过 `env_file` 注入 `api` 与 `worker`；其余变量可参考 [app/README.md](app/README.md#环境变量)。不要把 `.env` 提交进仓库。

## 常用运维

```sh
# 查看日志
docker compose logs -f api worker web

# 服务状态
docker compose ps

# 拉取更新并重建（api 启动时会自动执行数据库迁移）
git pull --ff-only
docker compose up -d --build

# 备份数据库与上传/生成文件
docker compose exec -T db pg_dump -U leaseguard -d leaseguard -Fc > "leaseguard-db-$(date +%F).dump"
docker compose cp api:/data "./leaseguard-data-$(date +%F)"

# 停止（保留数据卷） / 停止并删除全部数据（慎用）
docker compose down
docker compose down -v
```

数据卷：`leaseguard_pgdata`（PostgreSQL）与 `leaseguard_appdata`（上传原件、存证与生成材料）。`docker compose down` 不会删除它们；`down -v` 会永久删除。

## 不用 Docker 直接在服务器运行

也可以按 [app/README.md](app/README.md) 在 Linux 主机上安装 Node.js 22.12+、Python 3.12 与 PostgreSQL 16，然后：

```sh
cd app
npm ci
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
(cd backend && .venv/bin/python -m alembic upgrade head)
```

- API：`backend/.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`（配合 systemd）
- Worker：`backend/.venv/bin/python -m backend.cli worker`（配合 systemd）
- 前端：`npm run build` 生成 `dist/`，由 Nginx 托管；`/api/` 反向代理到 `127.0.0.1:8000`，其余路径回退到 `/index.html`
- 生产环境变量同样需要设置 `DATABASE_URL`、`APP_SECRET`、`APP_ORIGIN`、`ENVIRONMENT=production`、`STORAGE_ROOT`（API 与 Worker 指向同一目录）

> 云服务器上**不要**用 `npm run dev`（Vite 开发服务器）对外提供服务；它仅用于本地开发。

## 常见问题

- **`docker compose up --build` 拉取镜像超时**：云服务器无法直连 Docker Hub 时，可在 `/etc/docker/daemon.json` 配置可用的镜像加速器并重启 Docker（`sudo systemctl restart docker`），或改用下一节「不用 Docker 直接在服务器运行」。
- **能打开首页，但登录后仍显示未登录**：检查 `.env` 的 `ENVIRONMENT` 与 `APP_ORIGIN` 是否和访问协议一致。HTTPS 正式部署用 `ENVIRONMENT=production` + `APP_ORIGIN=https://你的域名`；纯 HTTP 的 IP 演示用 `ENVIRONMENT=development` + `APP_ORIGIN=http://服务器IP`。修改 `.env` 后执行 `docker compose up -d` 让容器重建生效。
- **80 端口被占用**：在 `.env` 改 `HTTP_PORT`（例如 `8080`），并把 `APP_ORIGIN` 同步改为带端口的访问地址。
- **合同处理一直等待**：查看 `docker compose logs -f worker`；确认 `api` 与 `worker` 都挂载了同一个 `appdata` 卷且数据库正常。
- **接口能通但样式/路由 404**：确认访问的是 `web` 服务（Nginx）而非直接访问 API；`/cases/...` 等前端路由由 Nginx 回退到 `index.html`。
- **重新部署保留数据**：使用 `docker compose up -d --build`，不要加 `-v`；`docker compose down` 不会删除数据库和上传件。

## 本地开发

本地开发步骤、Windows 便携数据库脚本、页面路由、账号与模型配置见 [app/README.md](app/README.md)。

```sh
cd app
npm ci
# 准备 backend/.venv、backend/.env.local 与 PostgreSQL（详见 app/README.md）
(cd backend && .venv/bin/python -m alembic upgrade head)
# 分别启动：API、Worker、前端
backend/.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
backend/.venv/bin/python -m backend.cli worker
npm run dev   # http://127.0.0.1:5173/
```

## 目录结构

```
.
├── README.md                 # 本文件：产品说明与云服务器部署
├── docker-compose.yml        # db / api / worker / web 四服务编排
├── Dockerfile                # 后端镜像（API 与 Worker 共用）
├── Dockerfile.web            # 前端构建 + Nginx 镜像
├── deploy/nginx.conf         # 静态托管、SPA 回退与 /api 反代
├── deploy/api-entrypoint.sh  # 启动前执行数据库迁移
├── .env.example              # 环境变量模板（复制为 .env）
└── app/                      # 产品源码：React 19 + Vite / FastAPI / Worker / PostgreSQL
    ├── src/                  # 页面、组件、请求与样式
    ├── backend/              # FastAPI、数据模型、迁移、存证、核算与材料
    ├── agent/                # 合同审查与编排逻辑
    ├── contracts/            # 接口契约与说明（AGENT / EVIDENCE / RISKS / SEMANTIC）
    ├── rules/                # 合同规则 YAML 与说明
    ├── public/               # favicon、OG 分享封面与配图
    └── scripts/              # Windows 本地数据库脚本
```

## 数据与安全说明

- 示例合同、金额、照片、测试账号均为合成数据；应用不提供法律意见。
- 真实部署时请使用 HTTPS、强随机 `APP_SECRET` 与数据库密码，并限制安全组只开放必要端口。
- 上传原件与生成物保存在 `appdata` 卷；数据库在 `pgdata` 卷；务必定期备份。
- `app/index.html` 的 `canonical` / `og:url` / `og:image` 目前使用占位域名 `https://leaseguard.example/`，有正式域名后请替换。
- 身份验证：租客手机号 + 密码，工作人员用户名 + 密码；管理员可发放/停用工作人员账号。短信找回密码与自助找回、独立可信时间戳等能力尚未实现。

## 分支说明

- 本分支 `deploy` 是独立孤儿分支（单个提交），只包含产品本体与部署配置，克隆体积小、可直接部署。
- 其他课程阶段文档、原型与实测材料保留在 `main` 分支；本分支不包含 `IMPLEMENTATION/`、`reports/`、`deliverables/` 等。
- 应用源码与 `main` 分支的 `app/` 一致，仅移除了连通性测试脚本与 `npm test` 脚本，并补充了部署配置。
