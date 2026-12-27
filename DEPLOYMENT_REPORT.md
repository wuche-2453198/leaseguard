# LeaseGuard 远程部署与验证报告

报告日期：2026-12-28（Asia/Shanghai）

> **整合说明（2026-12-28 后续更新）**：本文记录初次云端部署（基线 `5d669a9` → 发布快照 `37ad608`）。该快照以及后续工作台优化（`fd5bfd3`、`c93694c`、`babda35`）已全部合入 `main`；当前仓库的云部署配置位于根目录 `Dockerfile`、`Dockerfile.web`、`docker-compose.yml` 与 `deploy/`，通用部署步骤见 [docs/deployment.md](docs/deployment.md)。当前服务器仍采用本文所述的原生 systemd 形态运行。

部署目标：`admin@Alinet`（公网地址 `47.94.36.71`）

原发布分支：`deploy`（同步快照 `remote-deploy`；均已合入 `main`）

初次部署基线提交：`5d669a9b7cf9dea13760433923cde24e63181036`（后续迭代见整合说明）

当前访问地址：<http://47.94.36.71/>

## 1. 结论

LeaseGuard 已在目标服务器上采用**原生 systemd 服务**完成部署，未使用 Docker Compose，原因如下：

- 服务器总内存约 896 MiB，低于项目容器方案推荐的 4 GB。
- 服务器原来没有 Docker、Git、Node.js、Nginx 或 PostgreSQL。
- 服务器不能直连 Docker Hub Registry，拉取标准镜像需要额外镜像加速设施。
- 原生部署减少了 Docker daemon、containerd 和构建缓存的常驻内存开销，更适合当前机器。
- 前端已在本机构建，远程 Nginx 只托管静态文件，不需要在服务器安装 Node.js。

部署结果：

| 项目 | 状态 |
|---|---|
| PostgreSQL 16.16 | 运行中，开机自启，仅监听 `127.0.0.1` / `::1` 的 5432 |
| FastAPI API | 运行中，开机自启，仅监听 `127.0.0.1:8000` |
| Worker | 运行中，开机自启，无网络监听端口 |
| Nginx 1.30.9 | 运行中，开机自启，监听 `0.0.0.0:80` |
| 公网首页与 API | 已通过公网验证 |
| 数据库迁移 | 已到 Alembic head `e9a1b2c3d4f5` |
| 端到端 OCR 合同审查 | 已通过 |
| 初始管理员 | 已创建 `admin.one` |
| Agent 模型接入 | `deepseek-flash` 已通过真实风险、语义与引导测试 |
| HTTPS | 未配置，当前为 HTTP 演示/测试模式 |

## 2. 服务器现状与部署决策

### 2.1 硬件与系统

- 系统：Alibaba Cloud Linux 3.2104 U12，x86_64
- 内核：`5.10.134-19.1.al8.x86_64`
- CPU：2 个逻辑线程，1 个物理核心
- 内存：约 896 MiB
- Swap：1 GiB
- 根分区：30 GiB，部署后剩余约 21 GiB
- 时间同步：NTP 已同步，时区 Asia/Shanghai
- SELinux：关闭
- 主机 `firewalld`：未启用

部署前服务器没有 LeaseGuard 源码、PostgreSQL、Nginx 或 Docker。已有的 MariaDB 10.5 软件包处于未运行状态，且本项目使用 PostgreSQL，因此没有复用或启动 MariaDB。

### 2.2 最终组件关系

```text
浏览器
  │  HTTP :80
  ▼
Nginx
  ├── /              → /srv/leaseguard/web（React 静态构建产物）
  └── /api/          → 127.0.0.1:8000
                              │
                              ▼
                         FastAPI API ─────┐
                                          │ SQL
                                          ▼
                                    PostgreSQL 16
                                     127.0.0.1:5432
                                          ▲
                                          │ 轮询 processing_jobs
                                         Worker
                                          │
                  /var/lib/leaseguard/data（API 与 Worker 共享）
```

Worker 不使用 Redis、Celery 或外部消息队列。它直接轮询 PostgreSQL 中的 `processing_jobs` 表。API 和 Worker 共享同一个文件目录，文件按 SHA-256 内容寻址保存。

## 3. 安装的远程环境

### 3.1 系统软件

| 软件/运行库 | 版本或作用 |
|---|---|
| PostgreSQL | 16.16，来自 PGDG EL8 仓库 |
| Nginx | 1.30.9，来自 nginx.org stable EL8 仓库 |
| Git | 2.43.7 |
| `uv` | 0.14.0，用于安装隔离 Python 和依赖 |
| CPython | 3.12.16，独立安装到 `/opt/leaseguard/python` |
| Mesa GL / libglvnd | RapidOCR 间接依赖的 OpenCV 运行库 |
| GLib | 2.68.4，OpenCV/图像处理运行库 |

### 3.2 Python 环境

虚拟环境位于 `/opt/leaseguard/venv`，使用 Python 3.12.16，并通过项目 `app/backend/requirements.txt` 安装 48 个包。主要运行时版本：

| 包 | 版本 |
|---|---|
| FastAPI | 0.128.0 |
| Uvicorn | 0.40.0 |
| SQLAlchemy | 2.0.46 |
| psycopg | 3.3.3 |
| Alembic | 1.18.4 |
| Pydantic | 2.14.4 |
| pydantic-settings | 2.13.1 |
| argon2-cffi | 25.1.0 |
| RapidOCR ONNX Runtime | 1.4.4 |
| ONNX Runtime | 1.32.0 |
| OpenCV Python | 5.1.0.95 |
| NumPy | 2.5.5 |
| PyMuPDF | 1.26.5 |
| pypdf | 6.1.1 |
| reportlab | 4.4.6 |

关键模块已逐个导入验证，包括 FastAPI、SQLAlchemy、psycopg、Alembic、RapidOCR、OpenCV、PyMuPDF 和 reportlab。

## 4. 远程目录与服务布局

### 4.1 目录

| 路径 | 所有者/权限 | 用途 |
|---|---|---|
| `/opt/leaseguard/src` | `admin:leaseguard`，组只读 | 部署源码，远程当前检出 `deploy` |
| `/opt/leaseguard/python` | `root:leaseguard` | 独立 CPython 3.12.16 |
| `/opt/leaseguard/venv` | `root:leaseguard` | Python 依赖虚拟环境 |
| `/etc/leaseguard/leaseguard.env` | `root:leaseguard` 0640 | 应用密钥与运行配置 |
| `/var/lib/leaseguard/data` | `leaseguard:leaseguard` 0750 | 上传原件、预览和生成物 |
| `/var/lib/pgsql/16/data` | `postgres:postgres` | PostgreSQL 数据目录 |
| `/srv/leaseguard/web` | `root:root` | 已构建前端静态文件 |
| `/etc/systemd/system/leaseguard-api.service` | systemd 单元 | API 服务 |
| `/etc/systemd/system/leaseguard-worker.service` | systemd 单元 | Worker 服务 |
| `/etc/nginx/conf.d/leaseguard.conf` | Nginx 配置 | 远程原生部署入口配置 |
| `/home/admin/leaseguard-admin-password.txt` | `admin` 0600 | 初始管理员凭据文件 |

### 4.2 systemd 服务

#### `postgresql-16.service`

- 开机自启。
- 仅监听 `127.0.0.1:5432` 和 `[::1]:5432`。
- 针对小内存做了以下设置：
  - `shared_buffers = 64MB`
  - `effective_cache_size = 256MB`
  - `work_mem = 2MB`
  - `maintenance_work_mem = 32MB`
  - `max_connections = 20`
- `pg_hba.conf` 对 TCP 连接使用 `scram-sha-256`。

#### `leaseguard-api.service`

- 以系统用户 `leaseguard` 运行。
- 工作目录：`/opt/leaseguard/src/app`。
- API 监听：`127.0.0.1:8000`。
- 单 Uvicorn 进程，不在小内存机器上扩为多 Worker。
- 服务启动前自动执行 `alembic upgrade head`。
- `MemoryHigh=220M`。
- 启用 `NoNewPrivileges`、`PrivateTmp`、`ProtectSystem=strict`、`ProtectHome=true` 等 systemd 隔离。
- 仅 `/var/lib/leaseguard/data` 对服务开放写入。

#### `leaseguard-worker.service`

- 以系统用户 `leaseguard` 运行。
- 执行 `/opt/leaseguard/venv/bin/python -m backend.cli worker`。
- 同一时间只处理一个数据库任务，因此不会并发叠加 OCR 内存。
- `MemoryHigh=450M`，这是内存压力阈值，不是强制 OOM 上限。
- 通过 drop-in 固定 `OMP_NUM_THREADS=1`、`OPENBLAS_NUM_THREADS=1`、`MKL_NUM_THREADS=1`。
- 启用与 API 相同的文件系统隔离。
- 每分钟检查人工交接超时任务；部署后已连续生成并完成 `handoff_escalation` 记录，说明轮询循环正常。

#### `nginx.service`

- `worker_processes 1`。
- 监听 `80`。
- 静态目录为 `/srv/leaseguard/web`。
- `/api/` 反向代理到 `http://127.0.0.1:8000`。
- 配置 SPA 回退到 `/index.html`。
- `client_max_body_size 30m`，为后端 25 MiB 单文件限制留出 multipart 余量。

注意：仓库中的 `deploy/nginx.conf` 面向 Docker Compose，使用上游 `api:8000` 和容器路径 `/usr/share/nginx/html`。远程原生部署使用 `/etc/nginx/conf.d/leaseguard.conf`，已将这两项改为 `127.0.0.1:8000` 和 `/srv/leaseguard/web`。更新时不能不加转换地覆盖远程配置。

## 5. 配置与凭据

`/etc/leaseguard/leaseguard.env` 包含：

- `DATABASE_URL`
- `APP_SECRET`
- `APP_ORIGIN=http://47.94.36.71`
- `ENVIRONMENT=development`
- `STORAGE_ROOT=/var/lib/leaseguard/data`
- `SESSION_COOKIE=leaseguard_session`
- `LG_PROVIDER=deepseek`
- `LG_BASE_URL=https://api.deepseek.com`
- `LG_MODEL=deepseek-flash`
- `LG_API_KEY`（有效的 DeepSeek 开放平台密钥，不解密、不写入报告）

数据库密码和应用签名密钥均在服务器端使用 `openssl rand` 随机生成，报告和 Git 中不包含实际值。

模型 provider 支持 DeepSeek 开放平台和同济网关：

- DeepSeek 仅允许官方 HTTPS 地址 `https://api.deepseek.com` 或 `https://api.deepseek.com/v1`，使用 OpenAI-compatible Chat Completions 与 Bearer 鉴权，默认模型 `deepseek-flash`。
- 同济地址与模型仍保持原有白名单兼容。
- 两者均禁用代理与重定向；密钥只从服务端配置读取。
- 风险审查预览会返回并显示实际 provider、地址和模型，同济披露文案不再硬编码。

远程已切换到 DeepSeek 官方模板，有效密钥已在服务器端配置。最小请求和完整 Agent 链路均通过。根据 DeepSeek 当前官方文档，Flash 默认启用思考模式；项目对严格 JSON 的短任务显式发送 `reasoning_effort: "none"`，否则思考 token 会耗尽 `max_tokens`，导致 `content` 为空并触发 `finish_reason=length`。

初始管理员：

- 用户名：`admin.one`
- 角色：`admin`
- 状态：`active`
- 密码：随机生成，保存在远程 `/home/admin/leaseguard-admin-password.txt`，文件权限 0600，未写入本报告。

## 6. 数据库初始化

部署使用的数据库和角色：

- 数据库：`leaseguard`
- 应用角色：`leaseguard`
- 表所有者：`leaseguard`
- 迁移版本：`e9a1b2c3d4f5 (head)`
- 公共 schema 表总数：18
- 业务表：17
- 版本表：`alembic_version`

迁移成功覆盖用户、会话、同意记录、案件、访问授权、审计、文件、处理任务、合同审查、存证、押金主张、对账、交接、规则版本、争议材料、通知和数据请求等模块。

端到端测试数据清理后：

- `users=1`，仅保留初始管理员 `admin.one`
- `cases=0`
- `stored_files=0`
- `contract_reviews=0`
- 应用文件卷文件数：0
- Worker 自动生成的 `handoff_escalation` 正常任务记录保留

## 7. OCR 低内存调优

### 7.1 发现的问题

在远程服务器上生成一张 1251×1768、72,233 字节的合成中文合同扫描图，使用项目原有默认 `RapidOCR()` 配置测试时，进程被内核 OOM 终止。

内核日志显示终止时：

- 匿名 RSS：约 598,004 KiB
- 文件 RSS：约 51,240 KiB
- 合计已超过 630 MiB，尚未包含主机其他服务

原因是 RapidOCR 默认检测配置 `limit_type=min`，不会主动缩小较大的输入。2.2 MP 图片会直接进入检测模型，峰值内存超过这台小主机的承受范围。

### 7.2 代码调整

已在以下文件中增加低内存 OCR 配置：

- `app/backend/config.py`
- `app/backend/documents.py`
- `.env.example`

默认参数：

| 参数 | 默认值 | 作用 |
|---|---:|---|
| `OCR_MAX_SIDE_LEN` | 960 | RapidOCR 全局输入最大长边 |
| `OCR_DET_LIMIT_SIDE_LEN` | 960 | 检测模型最大长边，避免按原图尺寸推理 |
| `OCR_THREADS` | 1 | OpenCV 与 ONNX Runtime 单线程，减少线程工作区 |

此外：

- 检测器使用 `det_limit_type="max"`。
- `cls_batch_num=1`。
- `rec_batch_num=1`。
- Worker 的 OpenMP/OpenBLAS/BLAS 均限制为单线程。

这些参数可通过环境变量覆盖，不需要修改源码。

### 7.3 OCR 性能与内存结果

测试图为 1251×1768 的合成中文合同，OCR 后应包含标题、双方、租期、月租 5000、押金 5000、7 个工作日返还、维修和违约金条款。

| 测试方式 | 冷请求 | 热请求 | 内存结果 | 识别结果 |
|---|---:|---:|---|---|
| 调优后直接调用 RapidOCR 引擎 | 6.910 s | 8.014 s | 峰值 RSS 322.7–362.5 MiB | 7 行均识别 |
| 通过项目 `backend.documents.extract_pages` | 8.950 s | 6.892 s | 单次验证进程峰值 RSS 426.4 MiB | 置信度 0.9993，`needs_review=false` |
| 通过 Web/API/Worker 端到端执行 | — | — | Worker cgroup 峰值 324,014,080 字节，约 309 MiB | 任务 9.999 s 完成，1 次尝试成功 |

端到端识别文本共 148 字，正确包含：

- `房屋租赁合同`
- 出租方与承租方
- 月租和押金 `5000`
- `7 个工作日内返还`
- 维修和违约金条款

Worker 完成 OCR 后仍驻留 OCR 引擎，任务刚完成时 cgroup 当前内存约 262.5 MiB；清理测试数据并重启后回落到约 65.6 MiB。

### 7.4 关于“500 MB 单请求 OCR”的结论

在当前机器上，经过上述调优后：

- **单个 Worker、单个常规分辨率页面**可以稳定运行，实际 Worker cgroup 峰值约 309 MiB。
- 独立验证脚本包含测试依赖时的峰值 RSS 约 426 MiB，仍低于 500 MiB，但余量不算宽。
- 端到端延迟约 7–10 秒，属于可接受的后台任务延迟，不是亚秒级实时 OCR。
- 首请求需要加载模型；后续请求复用进程内 OCR 引擎。
- 纯文本 PDF 不进入 OCR，延迟和内存会明显低于扫描图。
- 最多 20 页扫描 PDF、超大手机照片、并发 OCR 或更高分辨率输入仍可能突破 500 MiB 或显著增加延迟。
- 当前只允许一个 Worker 顺序处理任务，这是小内存主机上有意保留的约束。

因此，500 MiB 下可以保持通常单请求运行，但建议维持当前 960 长边、单线程、单 Worker 配置；如果未来需要更高并发或更短 OCR 延迟，应升级内存，而不是放宽到多 Worker。

## 8. 功能与安全测试

### 8.1 服务与网络

执行完整重启后再次验证：

| 测试 | 结果 |
|---|---|
| `postgresql-16` | active / enabled |
| `leaseguard-api` | active / enabled |
| `leaseguard-worker` | active / enabled |
| `nginx` | active / enabled |
| 本机 `/api/health` | `{"status":"ok","database":"postgresql"}` |
| 公网 `/api/health` | 同一 JSON，HTTP 200 |
| 公网首页标题 | 租安 LeaseGuard 正式页面标题 |
| SPA 深链接 `/cases/example/review` | HTTP 200，`text/html` |
| PostgreSQL 对外端口 | 仅回环监听 |
| API 对外端口 | 仅回环监听 |
| 公网开放端口探测 | 22/80 开放；443/5432/8000/8888 未开放 |

### 8.2 API 与业务链路

端到端测试使用真实的 Nginx、FastAPI、PostgreSQL、Worker、文件卷和 OCR 代码，不使用 mock。

| 测试 | 结果 |
|---|---|
| 未登录请求 `/api/cases` | HTTP 401 |
| 管理员登录 | 成功，角色 `admin` |
| 管理员工作人员列表接口 | HTTP 200，包含 `admin.one` |
| 临时租客注册 | 成功，签发会话与 CSRF |
| 租客创建案件 | 成功 |
| 上传 72,233 字节 synthetic PNG 合同 | 成功，写入 `/var/lib/leaseguard/data` |
| 提交合同审查 | HTTP 202 |
| 任务状态序列 | `queued → running → completed` |
| 任务尝试次数 | 1 |
| 端到端耗时 | 9.999 秒 |
| 审查状态 | `completed` |
| OCR 页数 | 1 |
| OCR 置信度 | 0.9993 |
| OCR 需要人工复核 | `false` |
| 原文包含合同标题和金额 5000 | 是 |
| 会话读取 `/api/auth/me` | 成功 |
| 管理员凭据文件权限 | 0600 |

### 8.3 DeepSeek Flash Agent

使用内置的合成风险合同，经真实的 Nginx、API、数据库和 Worker 执行：

| 测试 | 实测结果 |
|---|---|
| 最小模型请求 | HTTP 200，约 0.51 秒，`deepseek-flash` 正常返回 |
| 风险预览 | 5 段、1 条规则提示；披露 `deepseek / api.deepseek.com / deepseek-flash` |
| 模型风险扫描 | `done`，约 3.38 秒，审查 5 段，采纳 4 项，未采纳 0 项 |
| 模型新增风险 | 自动续租限制、单方增设收费、主体结构维修、押金返还程序 |
| 语义复核 | `done`，约 0.42 秒，3 条读数，来源 `deepseek` |
| 冲突语义两轮测试 | 识别 2 组冲突并询问 `version`；回答 `unsure` 后继续询问 `payment` |
| 下一步建议 | 模型来源 `provider`，约 0.55 秒，选择 `payment / deposit_refs` |
| 建议追问回答 | 回答 `receipt=available` 成功并生成下一步提示 |
| 测试数据清理 | 已删除临时账号、案件、任务、审查、审计和合成文件 |

### 8.4 Web 安全与限制

| 测试 | 结果 |
|---|---|
| Nginx 版本隐藏 | `Server: nginx`，不显示版本号 |
| MIME 嗅探保护 | `X-Content-Type-Options: nosniff` |
| iframe 保护 | `X-Frame-Options: DENY` |
| Referrer 策略 | `strict-origin-when-cross-origin` |
| 权限策略 | `camera=(), microphone=(), geolocation=()` |
| 静态资源缓存 | 7 天，`public, immutable` |
| 超过 30 MiB 的请求 | Nginx 返回 HTTP 413，上传 0 字节 |
| 应用上传业务上限 | 单文件 25 MiB |

安全头同时补入了仓库 `deploy/nginx.conf`，远程原生配置也保留相同安全头。

### 8.5 纯 HTTP 上传兼容

团队反馈图片无法上传后，检查远程 Nginx 日志发现 18 次上传请求全部返回 `201`，没有出现 `413`，文件和 multipart 大小限制正常。根因是浏览器将纯 HTTP 页面视为非安全上下文，此时 `crypto.randomUUID()` 不可用；前端在上传成功后调用该函数提交合同审核或绑定证据时抛出异常，因此界面误报为上传失败。

- 新增 `app/src/lib/ids.ts` 的 `randomUuid()`：在 HTTPS 下使用原生 `crypto.randomUUID()`，在 HTTP 下回退到仍可用的 `crypto.getRandomValues()` 生成 RFC 4122 v4 UUID。
- 替换合同审核、风险分析、语义分析、证据绑定等前端调用点。
- 重新构建并发布 `index-5SZXGhuy.js`，公网资源和 `/api/health` 验证正常。
- 无头浏览器从非安全上下文验证 `crypto.randomUUID` 为 `undefined`、`crypto.getRandomValues` 为可用函数。
- 修复不需要放宽上传大小或降低 HTTP 安全头；长期仍应使用域名和 HTTPS，以恢复摄像头、剪贴板和 Service Worker 等安全上下文能力。

## 9. 资源占用与运行限制

完整重启后的空闲状态：

| 项目 | 实测 |
|---|---|
| API | 约 106 MiB |
| Worker | 约 65.6 MiB |
| PostgreSQL | 约 19.8 MiB |
| Nginx | 约 1.7 MiB |
| 系统可用内存 | 约 461 MiB |
| Swap 已用 | 约 171 MiB |
| 磁盘剩余 | 约 21 GiB |

OCR 执行期间 Worker 峰值约 309 MiB，系统仍可依靠原生内存和 1 GiB Swap 完成请求，但总体余量有限。

运行限制：

- 仅 1 个物理核心，OCR 任务会受到明显 CPU 限制。
- 仅适合单任务低频处理，不适合并发 OCR。
- 图像最大长边设为 960 是内存和识别率的折中；极小字、严重倾斜或低质量照片准确率可能下降。
- DeepSeek Flash 的默认思考模式会显著影响严格 JSON 任务；provider 已显式关闭思考模式，适配当前 Agent 协议。

## 10. 当前未完成项与上线建议

### 10.1 HTTPS 尚未配置

当前只有 HTTP 80，没有 443。`.env` 因此设置：

- `ENVIRONMENT=development`
- `APP_ORIGIN=http://47.94.36.71`

这适合测试和演示，不应承载真实合同或个人信息。正式上线前应：

1. 准备解析到服务器的域名。
2. 安装 Caddy 或 Certbot，配置 443 TLS。
3. 将 `APP_ORIGIN` 改为 `https://域名`。
4. 将 `ENVIRONMENT` 改为 `production`。
5. 重启 `leaseguard-api` 和 `leaseguard-worker`。
6. 验证 Secure Cookie 登录和 HTTPS 跳转。

### 10.2 自动备份尚未配置

部署验证阶段未设置定时备份。正式使用前应至少配置：

- PostgreSQL：`/usr/pgsql-16/bin/pg_dump` 压缩备份。
- 文件卷：备份 `/var/lib/leaseguard/data`，且与数据库备份保持同一时间点。
- 备份异地保存，并定期执行恢复演练。
- 配置保留周期、磁盘空间告警和备份失败告警。

### 10.3 防火墙与宝塔面板

- 阿里云安全组当前允许 22、80，未向公网开放 8080、8888、5432、8000。
- 宝塔面板仍监听 `0.0.0.0:8888`，公网安全组已阻断，但建议进一步限制来源 IP 或停止不用的面板。
- 主机 `firewalld` 未启用，当前主要依赖阿里云安全组。

### 10.4 远程源码不是直接连接 GitHub

服务器匿名访问 GitHub 仓库需要认证，因此首次部署时将本地 `deploy` 分支打成 Git bundle 后通过 SSH 克隆。远程工作目录保留初始 `deploy` 检出作为基线；包含当前全部远程调优、DeepSeek provider、低内存 OCR、纯 HTTP 上传兼容修复和本部署报告的发布快照已推送到远程仓库的 `remote-deploy` 分支。

后续服务器从 `remote-deploy` 拉取更新时，需要使用具备仓库读取权限的 Deploy Key，并保留 `/etc/leaseguard/leaseguard.env` 与 `/etc/nginx/conf.d/leaseguard.conf` 等仅属于服务器的配置，不能直接用仓库示例文件覆盖。

## 11. 常用运维命令

以下命令在通过 `ssh admin@Alinet` 登录后执行。

### 查看状态

```sh
sudo systemctl status postgresql-16 leaseguard-api leaseguard-worker nginx
sudo ss -lntp | grep -E ':(80|5432|8000)\b'
curl -fsS http://127.0.0.1/api/health
```

### 查看日志

```sh
sudo journalctl -u leaseguard-api -n 100 --no-pager
sudo journalctl -u leaseguard-worker -n 100 --no-pager
sudo journalctl -u postgresql-16 -n 100 --no-pager
```

### 重启应用

```sh
sudo systemctl restart leaseguard-api leaseguard-worker
sudo systemctl reload nginx
```

### 查看管理员凭据

```sh
cat /home/admin/leaseguard-admin-password.txt
```

### 检查数据库

```sh
sudo -u postgres /usr/pgsql-16/bin/psql -d leaseguard -tAc \
  "SELECT version_num FROM alembic_version;"
```

### 查看 OCR 后 Worker 内存

```sh
systemctl show leaseguard-worker -p MemoryCurrent -p MemoryHigh
sudo cat /sys/fs/cgroup/memory/system.slice/leaseguard-worker.service/memory.max_usage_in_bytes
```

### 查看服务内存

```sh
systemctl show leaseguard-api leaseguard-worker postgresql-16 nginx \
  -p Id -p MemoryCurrent -p MemoryHigh
free -h
swapon --show
```

## 12. 后续更新流程

后端源码更新后：

1. 将更新文件部署到 `/opt/leaseguard/src`，保持 `admin:leaseguard` 和组只读权限。
2. 如依赖发生变化，使用：

   ```sh
   sudo -u leaseguard /opt/leaseguard/venv/bin/python -m pip --version
   ```

   或由管理员使用 `uv pip install --python /opt/leaseguard/venv/bin/python -r ...`。

3. 重启 API 与 Worker：

   ```sh
   sudo systemctl restart leaseguard-api leaseguard-worker
   ```

4. API 的 `ExecStartPre` 会自动执行 Alembic 升级。升级已有数据库前仍应先备份。

前端更新流程：

1. 在本地相应分支运行 `npm ci && npm run build`。
2. 将 `app/dist` 内容同步到远程 `/srv/leaseguard/web`。
3. 保持文件所有者为 `root:root`，目录和文件对 Nginx 可读。
4. 执行 `sudo systemctl reload nginx`。

## 13. 交付摘要

- 远程地址：<http://47.94.36.71/>
- 管理员：`admin.one`
- 管理员密码文件：`/home/admin/leaseguard-admin-password.txt`
- 应用服务：`leaseguard-api`、`leaseguard-worker`
- 数据库：PostgreSQL 16.16，`leaseguard`
- Web：Nginx 1.30.9
- 当前模式：HTTP、`ENVIRONMENT=development`
- OCR：单 Worker、960 长边、单线程，实测单请求约 7–10 秒，Worker cgroup 峰值约 309 MiB
- Agent 模型：支持 `deepseek` 与 `tongji`，远程配置为 `deepseek-flash`，真实测试通过
- 验证状态：基础设施、数据库、API、Worker、Nginx、前端、认证、上传、队列、OCR、文件持久化全部通过
- 上线前必须补齐：域名、HTTPS、`production` Cookie 配置、自动备份和监控
