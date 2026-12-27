# 实测、修复与验收记录索引

本目录保存租安 LeaseGuard 应用（`app/`）的**实测报告、修复记录、验收脚本与截图证据**。  
项目总入口：[README](../README.md) · 文档总索引：[docs/README.md](../docs/README.md) · 当前状态：[STATUS.md](../STATUS.md) · 应用运行：[app/README.md](../app/README.md)。

## 1. 最新状态（2026-12-28）

- 三轮可用性实测与修复已全部完成（`usability-2026-12-26` → `-retest` → `-round3`）。
- 首页从接手恢复 → 用户实测（HP-01～HP-08）→ 问题修复 → 导航/Hero/注册页交互增强，记录依次见下表。
- 2026-12-28 已部署至云服务器（原生 systemd；DeepSeek 风险审查、低内存 OCR、HTTP 运行兼容），主链路与问题清单见 [`cloud-deploy-2026-12-28/`](cloud-deploy-2026-12-28/README.md)；部署详情见 [DEPLOYMENT_REPORT.md](../DEPLOYMENT_REPORT.md) 与 [docs/deployment.md](../docs/deployment.md)。
- 2026-12-28 后续工作台/首页优化：存证包交付回执、物件补证面板重构、争议材料分区与纵向事实时间线、人工交接移除快照详情、总览站内通知内部滚动并与左侧卡片底部对齐；已用 WebKit（Safari 内核）在线上实机复核关键页面，无页面报错。展示截图见 [`docs/media/`](../docs/media/)。
- 最近一次自动验收：`npm run build`、`npm test` 通过；公开首页 **99 项**、路由/CTA **38 项**、交互与注册页 **77 项** 自动断言全部通过；本机 Safari 27.3.1 与云端 WebKit 实机复核通过。详见 `homepage-2026-12-27-motion-nav/`、`homepage-2026-12-27-fixes/` 与 `cloud-deploy-2026-12-28/`。
- 首页相关改动与报告已纳入 PR #3（`fix/usability-round3` → `main`）；云部署与后续 UI 优化已整合进 `main`。

## 2. 报告目录

按时间顺序阅读：

| 目录 | 日期 | 内容 | 当前角色 | 阅读入口 |
|---|---|---|---|---|
| [`usability-2026-12-26/`](usability-2026-12-26/) | 2026-12-26 | 第一轮实测报告（24 项问题）+ 第一轮修复记录 | 历史证据 | [实测报告](usability-2026-12-26/租安-LeaseGuard-实测问题报告.md) · [修复记录](usability-2026-12-26/租安-LeaseGuard-实测问题修复记录.md) |
| [`usability-2026-12-26-retest/`](usability-2026-12-26-retest/) | 2026-12-26 | 第二轮复测（上轮关闭情况 + 新发现 10 项）+ 第二轮修复记录 | 历史证据 | [复测报告](usability-2026-12-26-retest/租安-LeaseGuard-修复复测报告.md) · [修复记录](usability-2026-12-26-retest/租安-LeaseGuard-第二轮修复记录.md) |
| [`usability-2026-12-27-round3/`](usability-2026-12-27-round3/) | 2026-12-27 | 第三轮视觉与布局检查（Safari 实拍 + 多断点）+ 第三轮修复记录 | 历史证据 | [检查报告](usability-2026-12-27-round3/租安-LeaseGuard-第三轮视觉与布局检查报告.md) · [修复记录](usability-2026-12-27-round3/租安-LeaseGuard-第三轮修复记录.md) |
| [`logo-options-2026-12-27/`](logo-options-2026-12-27/) | 2026-12-27 | 6 款 Logo 方案（01–06）与预览板；用户选定 **01 安印**，已应用到侧边栏、登录页、PDF 封面与 favicon | 设计选型记录 | [README](logo-options-2026-12-27/README.md) |
| [`homepage-2026-12-27/`](homepage-2026-12-27/) | 2026-12-27 | 首页接手记录：从 Antigravity 会话恢复 `HomeView.tsx` 草稿、补齐样式与路由、首次逐屏验收 | **历史**（后续 `-fixes`/`-motion-nav` 已取代其中视觉与文案） | [接手与验证记录](homepage-2026-12-27/租安-LeaseGuard-首页接手与验证记录.md) |
| [`homepage-2026-12-27-user-test/`](homepage-2026-12-27-user-test/) | 2026-12-27 | 用户对宣传首页的实测报告（HP-01～HP-08）与 38 张证据截图；后续修复的依据 | 需求/问题清单 | [实测报告](homepage-2026-12-27-user-test/租安-LeaseGuard-宣传首页实测报告.md) |
| [`homepage-2026-12-27-fixes/`](homepage-2026-12-27-fixes/) | 2026-12-27 | HP-01～HP-08 逐项修复记录、前后对比数据、Safari `light only` 反例与实机截图、公开 99 项 + 路由 38 项验收脚本与日志 | **当前有效** | [修复记录](homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md) · [README](homepage-2026-12-27-fixes/README.md) |
| [`homepage-2026-12-27-motion-nav/`](homepage-2026-12-27-motion-nav/) | 2026-12-27 | 导航滚动选中态（逐帧连续跟手 + 停稳吸附）、Hero 入场/案卷交互/押金去向条、注册页左栏 sticky 修复；77 项交互验收脚本、日志、26 张截图与 14 秒交互演示 | **当前有效** | [修复记录](homepage-2026-12-27-motion-nav/租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md) · [README](homepage-2026-12-27-motion-nav/README.md) |
| [`cloud-deploy-2026-12-28/`](cloud-deploy-2026-12-28/) | 2026-12-28 | 云部署功能实测（Safari 实拍）：主链路通过，问题清单 CF-01～CF-05、截图 53 张、合成素材与导出物；含后续处置记录 | 当前云部署实测证据（CF-03 / CF-05 已修复，CF-01 已补账号，CF-02 / CF-04 待产品确认） | [README](cloud-deploy-2026-12-28/README.md) · [实测报告](cloud-deploy-2026-12-28/租安-LeaseGuard-云部署功能实测报告.md) |

## 3. 目录约定

每个报告目录尽量遵循同一结构：

```
reports/<主题>-<日期>/
├── README.md                 # 文件说明、验收结果、复现命令（可选但推荐）
├── <主报告>.md               # 正式阅读入口；Markdown 为唯一事实源
├── screenshots/              # 关键截图/演示（png、webp、mp4、gif）
├── logs/                     # 自动验收日志（入库，便于复核）
├── verify_*.py               # 可重复运行的验收脚本（可选）
└── fixtures/                 # 测试素材/导出产物（仅需要时）
```

- **Markdown 为准，HTML 不入库**：早期实测报告曾额外生成“内嵌截图的单文件 HTML”（与 Markdown + 截图重复，4 个文件约 20MB）。现已从仓库移除并归档到本机 `.local/archive/report-html-2026-12-27/`；需要时可用 `.local/usability-run/build_*.py` 重新生成到本地。
- **云部署报告归档**：`cloud-deploy-2026-12-28/` 的单文件 HTML（约 3MB）、22MB 合成测试 PDF 与含个人数据的个人数据导出 JSON 已归档到本机 `.local/archive/cloud-deploy-2026-12-28/`，不入库；其余 Markdown、截图与合成素材随仓库保存。
- **截图命名**：`编号-内容-视口/日期`；修复前后的对照尽量保留在同一目录。
- **验收脚本**：使用 Playwright mock 或只读流程，禁止在报告验收中写入真实业务数据；脚本结果写入 `verify-output/`（不入库），成品截图归档到 `screenshots/`。
- **日志**：`reports/*/logs/*.log` 由 `.gitignore` 显式放行入库；其余 `*.log`、`__pycache__`、`.DS_Store`、`.tmp/` 不入库。
- **历史报告不删**：被后续迭代取代的报告保留原位，并在本索引标明“历史”；首页当前有效结论以 `-fixes` 与 `-motion-nav` 为准。

## 4. 快速复跑（首页）

前置：在仓库根目录启动 Vite（`http://127.0.0.1:5173/`）；脚本依赖本机 Chrome 与 Python Playwright，使用 mock 登录，不写数据库。

```sh
python reports/homepage-2026-12-27-fixes/verify_homepage_public.py
python reports/homepage-2026-12-27-fixes/verify_homepage_routing.py
python reports/homepage-2026-12-27-motion-nav/verify_homepage_interactions.py
```

应用自身的连通性检查（需 API + PostgreSQL + Vite 运行）：在 `app/` 下执行 `npm test`。

## 5. 相关文档

- 应用运行、账号、模型配置、路由与验收：[app/README.md](../app/README.md)
- 云服务器部署与当前实例：[docs/deployment.md](../docs/deployment.md) · [DEPLOYMENT_REPORT.md](../DEPLOYMENT_REPORT.md) · [云部署实测报告](cloud-deploy-2026-12-28/README.md)
- 技术选型、接口与实现状态：[SRS/design/technical-guide.md](../SRS/design/technical-guide.md) · [SRS/design/implementation-status.md](../SRS/design/implementation-status.md)
- 课程交付物（Part I–III）：[SRS/README.md](../SRS/README.md) · [DESIGN/README.md](../DESIGN/README.md) · [IMPLEMENTATION/README.md](../IMPLEMENTATION/README.md)
- 仓库结构与归档策略：[docs/repo-map.md](../docs/repo-map.md)
