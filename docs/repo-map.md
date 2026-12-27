# 仓库地图与归档策略

## 1. 顶层结构

```
.
├── README.md / STATUS.md / 交付说明.md   # 入口、阶段状态、提交说明
├── Dockerfile / Dockerfile.web / docker-compose.yml  # 云服务器容器部署
├── deploy/                              # Nginx 配置与 API 启动入口脚本
├── .env.example / DEPLOYMENT_REPORT.md  # 部署环境模板与当前服务器原生部署记录
├── docs/                                # 课程映射、文档地图、部署指南、仓库地图、展示截图
│   └── media/                           # README 产品展示截图（WebP）
├── course/                              # 课程材料（本地；仅 README 入库）
│   ├── assignments/                     # Assignment 1 / 2 / 3 PDF 与译文
│   └── lectures/                        # 6 份讲义 PDF
├── IDEA/                                # Part 0：Idea 报告（PDF + 源文件）
├── SRS/                                 # Part I：SRS 与建模文件（PDF/DOCX + 源 + 评审）
├── DESIGN/                              # Part II：九项设计、模型、UI、幻灯片、交付成品
│   └── deliverables/                    # 主文档、独立模型与源包（PDF/DOCX/ZIP）
├── IMPLEMENTATION/                      # Part III 运行入口 dev.py、依赖锁、开发与分工说明
│   ├── leaseguard/                      # FastAPI、案件、存证、核算和材料服务
│   ├── agent/                           # 本地编排、抽取与判定工具、独立测试
│   ├── web/                             # React / TypeScript、浏览器测试
│   ├── contracts/                       # 共享 Review 模型、OpenAPI 契约与合成样例
│   └── tests/、scripts/、evidence/       # 自动化测试、生成脚本、设计与验证记录
├── app/                                 # 当前可运行应用（React 19 + Vite / FastAPI / Worker / PostgreSQL）
│   ├── src/                             # 页面、组件、请求与样式（含首页 HomeView、案件列表 CaseListView）
│   ├── backend/、agent/、contracts/     # 服务、编排、规则与接口契约
│   ├── public/                          # 品牌 favicon、OG 分享封面与配图
│   └── README.md                        # 安装、启动、账号、路由、测试与验收入口
├── deliverables/Defense-2026-12-28/     # 12 分钟课堂答辩材料（流程/PPT 分页/讲稿/内容支撑/问答/演示清单/截图）
├── reports/                             # 实测报告、修复记录、验收脚本、日志与截图（索引：reports/README.md）
│   ├── usability-2026-12-26/            # 第一轮实测 + 修复
│   ├── usability-2026-12-26-retest/     # 第二轮复测 + 修复
│   ├── usability-2026-12-27-round3/     # 第三轮视觉与布局检查 + 修复
│   ├── homepage-2026-12-27*/            # 首页接手、用户实测、修复、导航/Hero/注册页增强
│   ├── cloud-deploy-2026-12-28/         # 云部署功能实测报告（主链路、CF-01～CF-05）
│   └── logo-options-2026-12-27/         # 6 款 Logo 方案（选定 01 安印）
├── brand/                               # Logo 与品牌资产
├── tools/                               # 构建、渲染、检查、打包脚本
└── .local/                              # 构建中间物与历史归档（不入库）
```

## 2. 什么入库、什么只在本地

| 入库（git） | 只在本地（.gitignore） |
|---|---|
| Markdown 源、PlantUML/SVG/HTML 源、脚本 | `.local/`（构建中间物、历史归档、个人草稿） |
| PDF/DOCX/ZIP 成品（`SRS/`、`DESIGN/deliverables/`、`IDEA/`） | `course/assignments/`、`course/lectures/` 的 PDF |
| UI 的 HTML 与 PNG 样张、设计图 PNG（`DESIGN/models/png/`） | `tools/vendor/`（PlantUML jar，可重下） |
| `app/` 源码、配置示例与 `app/README.md`（`.env*`、`.venv/`、`node_modules/`、`.data/` 除外） | `.tmp/`（Chrome profile、预览、日志）、`dist/`、本地测试输出 |
| 根目录部署配置：`Dockerfile`、`Dockerfile.web`、`docker-compose.yml`、`deploy/`、`.dockerignore`、`.env.example` | 实际 `.env`（含密码与密钥）、`/etc/leaseguard/leaseguard.env` |
| `reports/` 的 Markdown、截图/演示、验收脚本、`logs/*.log`、云部署实测报告及其截图 | 早期生成的单文件 HTML 报告；云部署实测的 HTML、22MB 测试 PDF、含个人数据的导出 JSON |
| `docs/deployment.md`、`DEPLOYMENT_REPORT.md`、`docs/media/` 展示截图 | 本机备份 `/home/admin/leaseguard-backups/`（服务器端） |
| `course/README.md`（仅此一个） | `.tmp/`（Chrome profile、预览、日志） |

原则：**交付成品与源文件一起入库，构建中间物和版权材料留在本地**。这样克隆仓库即可拿到成品、复现构建，又不会把约 67 MB 讲义或构建缓存带进历史。

## 3. 归档策略

旧版本原则上归档而不是直接删；UI 备选经团队确认已删除，只保留定稿。当前归档：

| 归档物 | 位置 |
|---|---|
| UI 备选（三轮方向） | 已删除（2026-11-13）；仓库只留 `DESIGN/ui/` |
| Part I 提交包（2026-10-29） | `.local/archive/part1-submission-2026-10-29/` |
| 旧 PPT 工程（2026-11-09） | `.local/archive/ppt-master-project-2026-11-09/` |
| 旧 SRS v1.1 / 方案与审核报告 | `.local/archive/` |
| Part II 阶段方案（2026-11-09） | `docs/planning/design-plan-2026-11-09.md` |
| Part I 旧附录与评审 | `SRS/archive/previous/`（Markdown） |
| 设计全量长文 | `DESIGN/src/detail/`（非提交） |
| 实测报告的单文件 HTML（内嵌截图，与 Markdown + 截图重复） | `.local/archive/report-html-2026-12-27/`（本地归档，不入库） |
| 云部署实测报告的单文件 HTML、22MB 合成测试 PDF 与含个人数据的导出 JSON | `.local/archive/cloud-deploy-2026-12-28/`（本地归档，不入库） |
| 首页接手阶段记录（已被后续修复/交互记录取代） | `reports/homepage-2026-12-27/`（保留原位，索引标注“历史”） |

已清理：`.tmp/` 的 Chrome profile 与旧预览、`.local/build/` 构建中间物、`__pycache__`、`.DS_Store`、旧日志，以及与 `.local/archive/` 重复的旧 SRS 二进制（v1.1 PDF/DOCX、方案与审核报告 PDF/DOCX）；2026-12-27 将 4 份生成的单文件 HTML 报告（约 20 MB）移出仓库、归档到 `.local/archive/report-html-2026-12-27/`。

## 4. 找东西

| 要找 | 去 |
|---|---|
| 课程要求原文 | `course/assignments/` |
| Part III 开发与汇报 | [开发与启动](../IMPLEMENTATION/DEVELOPMENT.md) · [现状评估](../IMPLEMENTATION/README.md) · [三人分工](../IMPLEMENTATION/DIVISION-OF-LABOR.md) · [实验记录](../IMPLEMENTATION/validation.md) |
| 九项交付物映射 | [`docs/course-map.md`](course-map.md) |
| 主文档阅读指南 | [`docs/design-doc-map.md`](design-doc-map.md) |
| 设计正文 | `DESIGN/src/sections/` |
| UI 定稿 | `DESIGN/ui/leaseline/index.html` |
| 答辩 PPT 全部版本 | `DESIGN/slides/versions/`（索引见 `LeaseGuard-PPT-全部版本索引.md`） |
| 提交件 | `DESIGN/deliverables/`、`SRS/`（PDF/DOCX/ZIP 已入库） |
| 构建/检查 | `tools/`，命令见 [`README.md`](../README.md) §如何构建 |
| 当前应用运行/路由/验收 | [`app/README.md`](../app/README.md) · [`reports/README.md`](../reports/README.md) |
| 云服务器部署与当前实例 | [`docs/deployment.md`](deployment.md) · [`DEPLOYMENT_REPORT.md`](../DEPLOYMENT_REPORT.md) · [云部署实测报告](../reports/cloud-deploy-2026-12-28/README.md) |
| README 产品展示截图 | [`docs/media/`](media/) |
| 首页实测、修复与交互记录 | [`reports/homepage-2026-12-27-user-test/`](../reports/homepage-2026-12-27-user-test/) → [`-fixes/`](../reports/homepage-2026-12-27-fixes/) → [`-motion-nav/`](../reports/homepage-2026-12-27-motion-nav/) |
| 12 分钟课堂答辩材料（PPT 分页、讲稿、问答、演示清单） | [`deliverables/Defense-2026-12-28/`](../deliverables/Defense-2026-12-28/README.md) |

## 5. 约定

- 不把 `node_modules`、虚拟环境、Chrome profile、临时截图提交进仓库。
- 新增课程材料放 `course/`。第三阶段材料放 `IMPLEMENTATION/`，前两阶段的提交件留在 `DESIGN/deliverables/` 或 `SRS/`，构建中间物放 `.local/`。
- 应用迭代的实测/修复记录放 `reports/<主题>-<日期>/`，Markdown 主报告 + 截图/脚本 + 可选 `logs/`，并同步更新 [`reports/README.md`](../reports/README.md)；生成的单文件 HTML 报告仅本地归档，不入库。
- 被替代的 UI 方向与旧稿移动到 `.local/archive/`，不要直接删除；删除前确认没有文档引用。
- 改完正文先跑 `python3 tools/check_design.py` / `check_srs.py`，再重建 PDF。
