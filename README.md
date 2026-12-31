# 租安 LeaseGuard

租安是一个面向个人住宅租客的合同风险审查、证据整理与押金核算工作台。它把风险提示和证据准备前置到签约与入住阶段，并在退租争议中整理可核对的核算过程与材料。

> 当前公网实例为测试环境，仅使用合成数据，不提供法律意见，也不承载真实合同或个人信息。

**在线演示：** <http://47.94.36.71/>

> 由于成本限制，在2027.1.20时，服务器会自动停机。届时无法再通过远程进行演示和测试。

## 产品展示

<img src="docs/media/promo-home-hero.webp" alt="租安 LeaseGuard 宣传首页" width="100%" />

## 核心能力

- 租客注册、登录、案件创建、案件列表与总览
- 合同上传、逐页提取、本地规则审查、可选模型风险与语义审查
- 入住存证、物件级补证、归档与版本失效控制
- 押金主张、规则核算、人工核对与确认
- 争议材料组装、字段修正、事实时间线与 PDF 导出
- 人工交接、顾问授权、复核意见与租客采纳/拒绝
- 个人数据导出、账号管理、访问授权与审计

## 技术栈

- 前端：React 19、TypeScript、Vite
- 后端：FastAPI、SQLAlchemy、Alembic
- 后台任务：Worker + PostgreSQL 队列
- 数据：PostgreSQL 16、文件存储、本地 OCR 与规则引擎
- 模型：可选 DeepSeek / 同济接入；本地规则与押金核算不依赖模型密钥
- 部署：Docker Compose，或 Nginx + systemd 原生部署

## 快速开始

- 应用安装、启动、账号与模型配置：[app/README.md](app/README.md)
- 云服务器与 Docker Compose 部署：[docs/deployment.md](docs/deployment.md)
- 当前服务器部署记录：[docs/deployment-report.md](docs/deployment-report.md)
- 项目全文档索引：[docs/README.md](docs/README.md)

应用代码位于 `app/`，部署配置位于 `Dockerfile`、`Dockerfile.web`、`docker-compose.yml` 和 `deploy/`，最终文档统一位于 `docs/`。
