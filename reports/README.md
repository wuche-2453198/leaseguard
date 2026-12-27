# 实测、修复与验收记录索引

本目录保存租安 LeaseGuard 应用（`app/`）的**实测报告、修复记录、验收脚本与截图证据**。  
项目总入口：[README](../README.md) · 文档总索引：[docs/README.md](../docs/README.md) · 当前状态：[STATUS.md](../STATUS.md) · 应用运行：[app/README.md](../app/README.md)。

## 1. 最新状态（2026-12-27）

- 三轮可用性实测与修复已全部完成（`usability-2026-12-26` → `-retest` → `-round3`）。
- 首页从接手恢复 → 用户实测（HP-01～HP-08）→ 问题修复 → 导航/Hero/注册页交互增强，记录依次见下表。
- 最近一次验收：`npm run build` 通过、`npm test` 通过；公开首页 **99 项**、路由/CTA **38 项**、交互与注册页 **77 项** 自动断言全部通过；Safari 27.3.1 实机复核通过。详见 `homepage-2026-12-27-motion-nav/` 与 `homepage-2026-12-27-fixes/`。
- 以上首页相关改动与报告已纳入 PR #3（`fix/usability-round3` → `main`）。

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
- 技术选型、接口与实现状态：[SRS/design/technical-guide.md](../SRS/design/technical-guide.md) · [SRS/design/implementation-status.md](../SRS/design/implementation-status.md)
- 课程交付物（Part I–III）：[SRS/README.md](../SRS/README.md) · [DESIGN/README.md](../DESIGN/README.md) · [IMPLEMENTATION/README.md](../IMPLEMENTATION/README.md)
- 仓库结构与归档策略：[docs/repo-map.md](../docs/repo-map.md)
