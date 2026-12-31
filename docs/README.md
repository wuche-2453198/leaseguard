# LeaseGuard 最终文档

这里是项目唯一的最终文档目录。历史课程文档和过程记录已从当前工作树清理，旧版本仍可通过 Git 历史查阅。

## 项目文档

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 当前系统架构、模块职责、数据流、Agent 编排、部署形态与产品边界 |
| [deployment.md](deployment.md) | Docker Compose、原生部署、HTTPS、环境变量、备份与运维 |
| [deployment-report.md](deployment-report.md) | 2026-12-28 云服务器原生部署、DeepSeek、OCR、安全设置与排障记录 |
| [delivery.md](delivery.md) | 最终交付清单与入口 |
| [verification.md](verification.md) | 最终构建、交互、主链路、云部署验证结论与已知边界 |

应用安装、启动和本地路由说明保留在代码目录的 [app/README.md](../app/README.md)。

## 答辩与幻灯片

| 目录 | 内容 |
|---|---|
| [defense/](defense/README.md) | 2026-12-28 最终答辩流程、逐页讲稿、内容支撑、问答准备、演示清单与配图 |
| [slides/](slides/README.md) | 项目各阶段保留的 5 个 PPTX 版本 |
| [media/](media/) | 根目录 README 使用的当前产品展示图 |

## 仓库入口

- 项目首页：[README.md](../README.md)
- 应用源码：[app/](../app/)
- 部署配置：[Dockerfile](../Dockerfile)、[docker-compose.yml](../docker-compose.yml)、[deploy/](../deploy/)
