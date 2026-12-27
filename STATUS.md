# 项目状态

## 当前应用（2026-12-27）

可运行应用位于 [`app/`](app/README.md)，技术栈为 React 19 + Vite / FastAPI + Worker + PostgreSQL。覆盖租客注册与登录、案件列表、案件总览、合同审查、入住存证、押金核算、争议材料、人工交接、授权与数据，以及营销首页与「01 安印」品牌视觉。

| 项目 | 当前状态 |
|---|---|
| 最近迭代 | 三轮可用性实测与修复；营销首页（HP-01～HP-08 修复）；导航滚动选中态（逐帧跟手 + 停稳吸附）；Hero 入场动效、案卷交互与押金去向条；注册页左栏 sticky 固定 |
| 验证 | `npm run build`、`npm test` 通过；公开首页 **99**、路由/CTA **38**、交互与注册页 **77** 项自动断言全过；Safari 27.3.1 实机复核通过 |
| 有效文档 | [首页实测修复记录](reports/homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md) · [导航/Hero/注册页记录](reports/homepage-2026-12-27-motion-nav/租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md) · [全部报告索引](reports/README.md) |
| 上线前待办 | `app/index.html` 的 `canonical` / `og:url` / `og:image` 使用占位域名 `https://leaseguard.example/`，上线时替换为正式域名 |
| 常用入口 | [README](README.md) · [文档索引](docs/README.md) · [应用运行与路由](app/README.md) · [实测与验收索引](reports/README.md) · [交付说明](交付说明.md) |

> 当前迭代已纳入 PR #3（`fix/usability-round3` → `main`）。运行状态：仓库不保存本机服务进程、数据库或上传件；启动方式见 [app/README.md](app/README.md)。

## 课程阶段（历史，仍可查阅）

三个课程阶段的交付物与过程文档保留原处，细节由各自 README 维护，本文件不再逐项重复：

- **Part I · SRS**：主文档 80 页、建模文件、源文件与评审 → [SRS/README.md](SRS/README.md)（阅读指南：[docs/design-doc-map.md](docs/design-doc-map.md)）。
- **Part II · Design**：主设计文档、独立模型、源包、UI 原型与答辩 PPT → [DESIGN/README.md](DESIGN/README.md) · [DESIGN/deliverables/](DESIGN/deliverables/) · [DESIGN/slides/README.md](DESIGN/slides/README.md)。
- **Part III · 课程原型**：前端/后端/Agent 编排的独立开发与联调记录 → [IMPLEMENTATION/README.md](IMPLEMENTATION/README.md) · [IMPLEMENTATION/DEVELOPMENT.md](IMPLEMENTATION/DEVELOPMENT.md)。
- 课程要求与九项交付物映射：[docs/course-map.md](docs/course-map.md)；提交件索引：[交付说明.md](交付说明.md)。
