# 云服务器部署指南

本指南对应 `main` 分支：应用在 [`app/`](../app/README.md)，部署配置在仓库根目录（[`Dockerfile`](../Dockerfile)、[`Dockerfile.web`](../Dockerfile.web)、[`docker-compose.yml`](../docker-compose.yml)、[`deploy/`](../deploy/)）。  
当前线上测试实例采用**原生 systemd**部署（阿里云 Alibaba Cloud Linux，无 Docker）；完整部署记录、目录、运维命令与排障见 [`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md)。本文件给出仓库自带的 Docker Compose 方案以及通用的配置、HTTPS 与运维说明。

## 当前线上实例（测试）

- 地址：<http://47.94.36.71/>（HTTP 演示模式，仅合成数据；非生产环境）
- 形态：Nginx + FastAPI（127.0.0.1:8000）+ Worker + PostgreSQL 16，原生 systemd 托管；源码 `/opt/leaseguard/src`，前端 `/srv/leaseguard/web`
- 模型：已接入 DeepSeek 开放平台（`deepseek-flash`）；本地规则与 OCR 不依赖模型密钥
- 备份目录（部署时创建）：`/home/admin/leaseguard-backups/`，例如 `20261228-round4/`、`20261228-round5/` 下的源码、前端和数据库备份
- 相关记录：[`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md)（初次部署、低内存 OCR、DeepSeek 接入与安全设置）· [`reports/README.md`](../reports/README.md)（云部署实测与历次验收）

> 正式上线前仍需：域名 + HTTPS、将 `ENVIRONMENT` 切为 `production`、配置自动备份与监控；当前 HTTP 演示模式不适合承载真实合同或个人信息。

## Docker Compose 部署

### 1. 准备

- 一台 Linux 云服务器（推荐 2 核 4 GB 起，磁盘 ≥ 20 GB；构建时需能访问 Docker Hub 与 PyPI/npm）
- 已安装 Docker Engine 24+ 与 Docker Compose v2（`docker compose version` 可查）
- 云安全组 / 防火墙放行 **80** 端口（使用 HTTPS 时再放行 443）；**不要**放行 8000（API）和 5432（数据库）
- 可选：一个已解析到服务器公网 IP 的域名（正式使用建议配 HTTPS）

### 2. 克隆并配置

```sh
git clone --branch main https://github.com/wuche-2453198/leaseguard.git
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
> - `ENVIRONMENT=production` 时会话 Cookie 带 `Secure`，浏览器只会在 **HTTPS** 下发送；此时 `APP_ORIGIN` 必须是 `https://你的域名`，否则无法登录。
> - 直接用 `http://服务器IP` 临时演示时，必须设 `ENVIRONMENT=development`、`APP_ORIGIN=http://服务器IP`；仅适合合成数据演示。
> - 正式部署推荐域名 + HTTPS，见下文「HTTPS 方案」。

### 3. 构建并启动

```sh
docker compose up -d --build
docker compose ps
```

首次构建需拉取镜像并安装 Python / Node 依赖，约 3–8 分钟。四个服务：

| 服务 | 作用 | 对外端口 |
|---|---|---|
| `web` | Nginx：托管前端静态文件，反向代理 `/api` | `${HTTP_PORT:-80}` → 容器 80 |
| `api` | FastAPI，启动时自动执行数据库迁移 | 仅 compose 内网 8000 |
| `worker` | 后台任务（合同解析、OCR、材料生成等） | 无 |
| `db` | PostgreSQL 16 | 仅 compose 内网 5432 |

### 4. 健康检查

```sh
curl -fsS http://127.0.0.1/api/health
# {"status":"ok","database":"postgresql"}

curl -fsS http://127.0.0.1/ | grep -o '<title>[^<]*</title>'
# <title>租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台</title>
```

浏览器打开 `http://服务器公网IP/`（若改了 `HTTP_PORT` 则加上端口）。首页可匿名访问；租客可在 `/register` 自行注册；顾问/运营/管理员由管理员发放。

## 初始化管理员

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

管理员登录后可在「账号发放」创建顾问、运营人员或其他管理员账号。原生部署时，把上述 `docker compose exec api` 换成进入 `/opt/leaseguard/src/app` 后使用 `/opt/leaseguard/venv/bin/python -m backend.cli ...`（详见 [`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md)）。

## HTTPS 方案

### 方案 A：云负载均衡 / CDN 终止 TLS（推荐）

在云厂商负载均衡或 CDN 配置 HTTPS 证书，回源到服务器 **80** 端口。`.env` 设 `ENVIRONMENT=production`、`APP_ORIGIN=https://你的域名`、`HTTP_PORT=80`，安全组只放行 80（以及负载均衡回源端口），443 由负载均衡承接。

### 方案 B：主机上用 Caddy 自动申请 Let's Encrypt 证书

1. `.env` 设 `ENVIRONMENT=production`、`APP_ORIGIN=https://你的域名`、`HTTP_PORT=127.0.0.1:8080`（容器只监听本机）；
2. 安装 Caddy，配置 `/etc/caddy/Caddyfile`：

```caddyfile
你的域名 {
    reverse_proxy 127.0.0.1:8080
}
```

3. 执行 `sudo systemctl reload caddy`，放行 80/443。

> 用 Nginx + certbot 反代到 `127.0.0.1:8080` 同样可行。对外是 HTTPS 时保持 `ENVIRONMENT=production`。

## 配置项（`.env`）

| 变量 | 必填 | 说明 |
|---|---|---|
| `POSTGRES_PASSWORD` | 是 | 数据库密码。只用字母数字（会拼入 `DATABASE_URL`） |
| `APP_SECRET` | 是 | 会话与令牌密钥，`openssl rand -hex 32` 生成 |
| `APP_ORIGIN` | 是 | 浏览器访问站点的完整地址（不带结尾 `/`），用于 CORS 与会话安全策略 |
| `ENVIRONMENT` | 否 | 默认 `production`；纯 HTTP 演示用 `development` |
| `HTTP_PORT` | 否 | Web 端口映射，默认 `80`；反代场景可设 `127.0.0.1:8080` |
| `LG_PROVIDER` / `LG_BASE_URL` / `LG_MODEL` / `LG_API_KEY` | 否 | 可选模型能力配置：`deepseek`（默认，官方开放平台）或 `tongji`；见 [SEMANTIC.md](../app/contracts/SEMANTIC.md) |
| `OCR_MAX_SIDE_LEN` / `OCR_DET_LIMIT_SIDE_LEN` / `OCR_THREADS` | 否 | 低内存 OCR 参数，默认 960 / 960 / 1，适用于小内存主机单 Worker；见 `.env.example` |

`.env` 通过 `env_file` 注入 `api` 与 `worker`；完整后端环境变量见 [app/README.md](../app/README.md#环境变量)。不要把 `.env` 提交进仓库。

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

原生 systemd 部署的常用命令（`sudo systemctl restart leaseguard-api leaseguard-worker`、查看日志、备份、排查等）见 [`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md) 第 11 节。

## 不用 Docker 直接在服务器运行

按 [app/README.md](../app/README.md) 在 Linux 主机安装 Node.js 22.12+、Python 3.12 与 PostgreSQL 16：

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
- 生产环境变量：`DATABASE_URL`、`APP_SECRET`、`APP_ORIGIN`、`ENVIRONMENT=production`、`STORAGE_ROOT`（API 与 Worker 指向同一目录）；原生 Nginx 配置可参考 [`deploy/nginx.conf`](../deploy/nginx.conf) 并把上游改为 `127.0.0.1:8000`

> 云服务器上**不要**用 `npm run dev`（Vite 开发服务器）对外提供服务；它仅用于本地开发。

## 常见问题

- **`docker compose up --build` 拉取镜像超时**：云服务器无法直连 Docker Hub 时，可在 `/etc/docker/daemon.json` 配置镜像加速器并重启 Docker，或改用「不用 Docker 直接在服务器运行」/ [`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md) 的原生部署方式。
- **能打开首页，但登录后仍显示未登录**：检查 `.env` 的 `ENVIRONMENT` 与 `APP_ORIGIN` 是否和访问协议一致。HTTPS 正式部署用 `production` + `https://域名`；纯 HTTP 的 IP 演示用 `development` + `http://服务器IP`。修改 `.env` 后执行 `docker compose up -d` 让容器重建生效。
- **80 端口被占用**：在 `.env` 改 `HTTP_PORT`（例如 `8080`），并把 `APP_ORIGIN` 同步改为带端口的访问地址。
- **合同处理一直等待**：查看 `docker compose logs -f worker`；确认 `api` 与 `worker` 都挂载了同一个 `appdata` 卷且数据库正常。
- **接口能通但样式/路由 404**：确认访问的是 `web` 服务（Nginx）而非直接访问 API；`/cases/...` 等前端路由由 Nginx 回退到 `index.html`。
- **重新部署保留数据**：使用 `docker compose up -d --build`，不要加 `-v`；`docker compose down` 不会删除数据库和上传件。
