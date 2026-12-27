# 项目状态

## 当前应用与云部署（2026-12-28）

可运行应用位于 [`app/`](app/README.md)，技术栈为 React 19 + Vite / FastAPI + Worker + PostgreSQL。覆盖营销首页、租客注册与登录、案件列表、案件总览、合同审查、入住存证与物件补证、押金核算、争议材料、人工交接、授权与数据，以及「01 安印」品牌视觉。

| 项目 | 当前状态 |
|---|---|
| 最近迭代 | 三轮可用性实测与修复；营销首页（HP-01～HP-08 修复）；导航逐帧跟手选中态；Hero 动效与案卷交互；存证包交付回执；物件补证面板重构；争议材料分区与纵向事实时间线；人工交接移除任务快照与技术详情；总览站内通知内部滚动并与左侧卡片底部对齐 |
| 云部署与模型 | 已部署至阿里云服务器 <http://47.94.36.71/>（原生 systemd，HTTP 测试模式，仅合成数据）；已接入 DeepSeek `deepseek-flash` 风险审查、低内存 OCR 与 PostgreSQL 任务队列；测试顾问账号 `counsel.one` 已创建（需租客授权案件后使用） |
| 验证 | `npm run build`、`npm test` 通过；公开首页 **99**、路由/CTA **38**、交互与注册页 **77** 项自动断言全过；Safari 27.3.1 与云端 WebKit 实机复核关键页面无报错 |
| 有效文档 | [云部署实测报告](reports/cloud-deploy-2026-12-28/README.md) · [部署记录](DEPLOYMENT_REPORT.md) · [云服务器部署指南](docs/deployment.md) · [首页实测修复记录](reports/homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md) · [导航/Hero/注册页记录](reports/homepage-2026-12-27-motion-nav/租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md) · [全部报告索引](reports/README.md) |
| 上线前待办 | `app/index.html` 的 `canonical` / `og:url` / `og:image` 使用占位域名 `https://leaseguard.example/`；当前云端为 HTTP 演示模式，正式上线前需域名 + HTTPS、`ENVIRONMENT=production`、自动备份与监控 |
| 常用入口 | [README](README.md) · [文档索引](docs/README.md) · [应用运行与路由](app/README.md) · [实测与验收索引](reports/README.md) · [交付说明](交付说明.md) |

> 运行状态：仓库不保存本机服务进程、数据库或上传件；启动方式见 [app/README.md](app/README.md)，部署方式见 [docs/deployment.md](docs/deployment.md)。云部署实测发现的 CF-03（押金返还时间空格匹配）与 CF-05（附件清单文案）已修复，CF-01 已补测试顾问账号；CF-02 / CF-04 仍待产品侧确认。

## 课程阶段（历史，仍可查阅）

三个课程阶段的交付物与过程文档保留原处，细节由各自 README 维护，本文件不再逐项重复：

- **Part I · SRS**：主文档 80 页、建模文件、源文件与评审 → [SRS/README.md](SRS/README.md)（阅读指南：[docs/design-doc-map.md](docs/design-doc-map.md)）。
- **Part II · Design**：主设计文档、独立模型、源包、UI 原型与答辩 PPT → [DESIGN/README.md](DESIGN/README.md) · [DESIGN/deliverables/](DESIGN/deliverables/) · [DESIGN/slides/README.md](DESIGN/slides/README.md)。
- **Part III · 课程原型**：前端/后端/Agent 编排的独立开发与联调记录 → [IMPLEMENTATION/README.md](IMPLEMENTATION/README.md) · [IMPLEMENTATION/DEVELOPMENT.md](IMPLEMENTATION/DEVELOPMENT.md)。
- 课程要求与九项交付物映射：[docs/course-map.md](docs/course-map.md)；提交件索引：[交付说明.md](交付说明.md)。
