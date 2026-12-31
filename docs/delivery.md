# 最终交付

## 可运行产品

| 交付项 | 入口 |
|---|---|
| 应用源码 | [app/](../app/) |
| 安装、启动、路由与模型配置 | [app/README.md](../app/README.md) |
| Docker Compose 与通用部署 | [deployment.md](deployment.md) |
| 当前云服务器原生部署与运维记录 | [deployment-report.md](deployment-report.md) |
| 当前架构说明 | [architecture.md](architecture.md) |
| 最终验证摘要 | [verification.md](verification.md) |

## 演示与展示

| 交付项 | 入口 |
|---|---|
| 公网测试环境 | <http://47.94.36.71/> |
| 最终答辩材料 | [defense/README.md](defense/README.md) |
| 保留的各阶段 PPTX | [slides/README.md](slides/README.md) |
| 产品展示图 | [media/promo-home-hero.webp](media/promo-home-hero.webp) |

## 部署与配置

- 容器镜像与编排：`Dockerfile`、`Dockerfile.web`、`docker-compose.yml`
- Nginx 与入口脚本：`deploy/`
- 环境变量模板：`.env.example`
- 数据库迁移：`app/backend/alembic/`

## 文档范围

最终文档统一位于 `docs/`。历史课程阶段文档、过程截图、旧构建脚本和早期原型目录已清理；它们不再作为当前交付入口，历史内容可由 Git 历史恢复。
