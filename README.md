# 租安 LeaseGuard —— 租房合同风险审查与押金维权 agent

> 课程项目仓库 · System Analysis and Design · 2026–2027 学年第一学期
> **Part III 可运行原型** · [三人开发指南](IMPLEMENTATION/DEVELOPMENT.md) · [三人开发分工](IMPLEMENTATION/DIVISION-OF-LABOR.md) · [现状与排期](IMPLEMENTATION/README.md) · [九项交付清单](docs/course-map.md#part-iii) · [应用实测与验收记录](reports/README.md)
> **产品展示** · [在线演示（测试环境）](http://47.94.36.71/) · [云服务器部署指南](docs/deployment.md) · [部署记录](DEPLOYMENT_REPORT.md)

租安 LeaseGuard 是一个面向个人住宅租客的 agent：把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**。MVP 覆盖合同审查、入住存证、退租核算、争议材料四段；输出信息整理与风险提示，**不提供法律意见**。

## 产品展示

> **在线演示（测试环境）**：<http://47.94.36.71/> · 仅使用合成数据；当前为 HTTP 演示模式，正式上线建议配置域名与 HTTPS（见 [云服务器部署指南](docs/deployment.md)）。

租安 LeaseGuard 把「签约前看清条款、入住时留好证据、退租时算清押金、争议时备齐材料」收进同一份案件卷宗：每条风险都能回到合同原文，每笔扣款都对照合同依据与存证，由租客本人核对、确认并导出。

<p align="center">
  <img src="docs/media/promo-home-hero.webp" alt="租安 LeaseGuard 宣传首页：签约前看清条款，退租算清每一笔押金" width="100%" />
</p>

<p align="center">
  <img src="docs/media/promo-home-routes.webp" alt="首页：四条核心线路与合同审查预览" width="78%" />
  <img src="docs/media/promo-home-mobile.webp" alt="手机端首页" width="18%" />
</p>

**标志性页面**

<p align="center">
  <img src="docs/media/promo-overview.webp" alt="案件总览：四条业务线路与站内通知" width="49%" />
  <img src="docs/media/promo-evidence-agent.webp" alt="Agent 物件补证与存证核对" width="49%" />
  <br />
  <img src="docs/media/promo-dispute-timeline.webp" alt="争议材料：事实时间线与确认侧栏" width="49%" />
  <img src="docs/media/promo-evidence-pack.webp" alt="存证包交付回执" width="49%" />
</p>

**核心亮点**

- **营销首页**：四条业务线路、示例推演、案卷悬停预览与滚动跟手导航，先讲清租客处境再进入工作台。
- **合同审查**：本地规则先初筛，可选大模型风险审查逐段授权、引用回查原文。
- **入住存证与物件补证**：按区域归档写入 SHA-256 哈希链；物件补证按物件/扣款核对材料缺口，回答只记录线索、不自动改金额。
- **押金核算与争议材料**：证据准入、版本确认与旧版本失效；支持 12315、人民调解、小额诉讼三通道，正文版 / 完整版 PDF 导出。
- **云上运行**：DeepSeek 风险审查、低内存 OCR、PostgreSQL 任务队列；当前已部署到云服务器，并提供 Docker Compose 部署配置。

> 截图取自当前线上版本（1440px 桌面 / 390px 手机，Safari 内核渲染），测试数据均为合成数据。详细运行与路由见 [app/README.md](app/README.md)，迭代与验收记录见 [reports/README.md](reports/README.md)。

## 拉取后直接开发

本机安装 uv 和 Node.js 22.12 以上版本（含 npm）。在仓库根目录执行以下命令，首次运行需要联网安装依赖。

```sh
cd IMPLEMENTATION
uv run --locked python dev.py all
```

打开 [全流程原型](http://127.0.0.1:5170)。单独开发时将末尾的 `all` 换成下表的模式。仅使用合成数据，无需模型密钥或共享数据库。

| 方向 | 模式 | 代码位置 | 独立入口 |
|---|---|---|---|
| 前端 | `frontend` | [web](IMPLEMENTATION/web/) | [5174](http://127.0.0.1:5174) · Vite 模拟接口 |
| 后端 | `backend` | [leaseguard](IMPLEMENTATION/leaseguard/) | [8015/docs](http://127.0.0.1:8015/docs) · 固定审查输入，真实存储与核算 |
| Agent 编排 | `agent` | [agent](IMPLEMENTATION/agent/) | 终端运行本地工具并输出步骤与结果 |

[三层隔离实验](IMPLEMENTATION/evidence/three-layers.md)记录各层在缺少另外两层源码时的测试结果。

[前端、后端和 Agent 分工 Word](IMPLEMENTATION/租安LeaseGuard第三阶段分工（前端、后端与Agent编排）.docx) · [接口规范](IMPLEMENTATION/contracts/README.md) · [首轮设计变更与实测](IMPLEMENTATION/evidence/2026-12-19-foundation.md)

## 当前进度

| 阶段 | 状态 | 产物 |
|---|---|---|
| Idea（2026-10-12） | 完成 | `IDEA/`（含 v2 四页报告与源文件） |
| SRS v1.0/v1.1（2026-10-23） | 已提交 → 收到反馈 | 归档于 `SRS/archive/previous/` |
| SRS v2.0（2026-11-16 可读性修订） | 主 PDF 80 页；机检 PASS 17 / WARN 1 / FAIL 0 | `SRS/`：PDF/DOCX、图、模型与评审 |
| **Design（Part II，2026-11-19 修订）** | **主文档 30 页 + 独立模型 22 页；六分钟 PPT v2.3 已定稿** | `DESIGN/deliverables/`；UI 见 `DESIGN/ui/`；PPT 见 [展示入口](DESIGN/slides/README.md) |
| **Design Refinement and Implementation（Part III）** | 前端、后端和 Agent 编排可分别运行和联调。已验证补证后拦截旧版下载 | [实测与实验计划](IMPLEMENTATION/validation.md) · [工作记录](IMPLEMENTATION/records.md) |
| **应用迭代与云部署（2026-12-26 ～ 12-28）** | 三轮可用性修复 + 「01 安印」品牌 + 营销首页 / 案件列表 / 工作台 UI 重构 + 云端部署（DeepSeek 审查、低内存 OCR） | [实测与修复索引](reports/README.md) · [云部署实测报告](reports/cloud-deploy-2026-12-28/README.md) · [部署记录](DEPLOYMENT_REPORT.md) |

Part III 第 15 或第 16 周课堂汇报，全员到场，12 分钟含问答。场次开始前上传幻灯片和演示视频。反馈纳入终稿后，**2027-01-01 19:00 前**在 Canvas 提交。

## 课程与文档

- 课程要求 → 九项交付物映射：[`docs/course-map.md`](docs/course-map.md)
- 文档总索引：[`docs/README.md`](docs/README.md)
- 仓库地图与归档策略：[`docs/repo-map.md`](docs/repo-map.md)
- Part II 主文档阅读指南：[`docs/design-doc-map.md`](docs/design-doc-map.md)
- 课程材料（作业 PDF、6 份讲义；本地、不入库）：[`course/README.md`](course/README.md)
- 提交件清单与复核结论：[`交付说明.md`](交付说明.md)
- 实测、修复、验收脚本与截图索引：[`reports/README.md`](reports/README.md)
- 应用运行、路由与验收：[`app/README.md`](app/README.md)
- 云服务器部署指南：[`docs/deployment.md`](docs/deployment.md) · 当前服务器原生部署记录：[`DEPLOYMENT_REPORT.md`](DEPLOYMENT_REPORT.md)
- 云部署功能实测报告：[`reports/cloud-deploy-2026-12-28/`](reports/cloud-deploy-2026-12-28/README.md)

## Part II 设计入口

- 设计目录导航：[`DESIGN/README.md`](DESIGN/README.md)
- 需要团队拍板的设计事项：[`DESIGN/DECISIONS.md`](DESIGN/DECISIONS.md)
- 产物进度：[`DESIGN/status.md`](DESIGN/status.md)
- 唯一事实底座（数字/术语/A0–A3 口径）：[`DESIGN/_shared/design-canon.md`](DESIGN/_shared/design-canon.md)
- 分工：[`DESIGN/DIVISION-OF-LABOR.md`](DESIGN/DIVISION-OF-LABOR.md)
- 展示材料（当前成品/六分钟节奏/制作说明）：[`DESIGN/slides/`](DESIGN/slides/README.md)
- UI 设计（LeaseLine + 10 屏原型 + 屏览板）：[`DESIGN/ui/README.md`](DESIGN/ui/README.md)
- 设计正文源：[`DESIGN/src/sections/`](DESIGN/src/sections/)
- 设计图源：`DESIGN/models/`
- 阶段方案（已归档）：[`docs/planning/design-plan-2026-11-09.md`](docs/planning/design-plan-2026-11-09.md)

## 目录结构

```
.
├── README.md / STATUS.md / 交付说明.md     # 项目、阶段与提交说明
├── Dockerfile / Dockerfile.web / docker-compose.yml  # 云服务器容器部署
├── deploy/                                 # Nginx 配置与 API 启动入口脚本
├── .env.example / DEPLOYMENT_REPORT.md     # 环境变量模板与当前服务器原生部署记录
├── docs/                                   # 课程映射、文档地图、部署指南、仓库地图、展示截图
├── course/                                 # 课程材料（本地；仅 README 入库）
├── IMPLEMENTATION/                         # Part III 前端、后端、Agent、接口与验证记录
├── DESIGN/                                 # Part II 设计（已定稿）
│   ├── README.md / DECISIONS.md / status.md / DIVISION-OF-LABOR.md
│   ├── _shared/design-canon.md             # 设计期事实底座
│   ├── src/sections/                       # 9 项交付物源文件
│   ├── models/                             # PlantUML 源 + PNG
│   ├── ui/                                 # UI 定稿：10 屏原型 + 样张 + 屏览板
│   ├── slides/                             # 当前展示入口、节奏表与历史材料
│   ├── deliverables/                       # 主文档、模型文件与源包（PDF/DOCX/ZIP）
│   └── review/                             # 评审、反馈处置、调研归档
├── SRS/                                    # Part I SRS（PDF/DOCX + 源文件 + 模型 + 评审）
├── IDEA/                                   # Idea 阶段材料（v1/v2 源文件与 PDF）
├── app/                                    # 可运行应用：React 19 + Vite / FastAPI / Worker / PostgreSQL
├── reports/                                # 实测报告、修复记录、验收脚本、截图与演示（索引见 reports/README.md）
├── deliverables/PartIII-Final/             # Part III 九项交付物、合并 PDF 与答辩 PPT
├── tools/                                  # 构建/渲染/检查/打包脚本
├── brand/                                  # 品牌资产
└── .local/                                 # 本地交付件、提交包与归档（不入库）
```

> **入库范围**：Markdown、图源、脚本，以及 `SRS/`、`DESIGN/deliverables/`、`deliverables/PartIII-Final/`、`IDEA/` 下的 PDF/DOCX/ZIP 成品都随仓库；`app/` 源码与 `reports/` 的报告/截图/验收日志/脚本也随仓库。只在本地的是 `.local/`（构建中间物、历史归档与生成的单文件 HTML 报告）、`course/` 下的课程 PDF、`tools/vendor/`（PlantUML jar，可重新下载）和 `.tmp/`。
>
> 2026-12-28 云部署实测报告中的单文件 HTML（约 3 MB）、22 MB 合成测试 PDF 与含个人数据的个人数据导出 JSON 已归档到本机 `.local/archive/cloud-deploy-2026-12-28/`，不入库；其余 Markdown、截图与合成素材随 `reports/cloud-deploy-2026-12-28/` 入库。`docs/media/` 为 README 产品展示截图。

## 署名与数据说明

- Part II 记录为黄茁宇（架构与 UI 设计、统稿）、彭浩（Agent 编排、架构与验证）、苏黄罡（租客任务与可用性、参考资料），各占 1/3。Part III 的[三项职责](IMPLEMENTATION/DIVISION-OF-LABOR.md)已明确，具体分工如下。黄茁宇负责Agent、合同审查、条款抽取与规则判定，评估风险识别效果、误报漏报、规则对照实验。苏黄罡负责系统架构、后端、证据存储、押金核算与版本管理，评估数据持久化、补证重算、重复请求。彭浩负责争议材料生成、确认与导出、前端交互，评估旧版本拦截、跨页面一致性、可用性。学号不记录。
- 示例合同、金额、照片与账号均为合成数据，不含真实租客个人信息；产品输出是信息整理与风险提示，不构成法律意见。
- 课程作业材料（Assignment PDF、讲义）版权归课程组，只在本地保留，不随仓库分发。

## 如何构建 / 复现

环境：Python 3 + `python-docx`、LibreOffice（`soffice`）、poppler、Java（PlantUML）、Chrome。

```bash
# SRS：Markdown → DOCX → PDF（输出到 SRS/）
python3 tools/build_fallback.py

# 结构自检
python3 tools/check_srs.py

# 建模文件 PDF：见 SRS/README.md 第 4 节
# 图渲染：bash tools/render_puml.sh / tools/render_html.sh

# Part II：主文档 + 设计模型文件 + 机检 + 打包
python3 tools/build_design.py        # 主文档（DESIGN/deliverables/）
python3 tools/build_models_pack.py   # 设计模型文件
python3 tools/check_design.py        # 结构机检（PASS/WARN/FAIL）
bash tools/make_design_submission_zip.sh  # 提交包（DESIGN/deliverables/）
```

## AI 工具使用披露

- **Idea 阶段**：Qwen3.8-Flash（Qoder 中调用）用于三页报告可视化。
- **SRS v1.x**：DeepSeek Harness 多智能体协作（deepseek-v4.1-flash）辅助起草、建模、原型与审校。
- **SRS v2.0**：同一工具链完成章节重写、图号重排、建模文件生成与独立一致性审计。
- **Part II Design**：多智能体并行调研/起草（架构、模型、需求变更、UI 方向、幻灯片材料）+ 机检；所有设计决策、事实核验、法律边界与最终文本由团队人工负责。详见 `DESIGN/src/sections/08-ai-reflection.md`。
- **Part III 启动**使用 Codex 对照任务书、分析原型、实现开发框架、生成回归测试并复核运行结果，详见[工作记录](IMPLEMENTATION/records.md)。

## 说明

- 本项目为课程作业，仅用于教学与评审；产品输出为信息整理与风险提示，不构成法律意见。
- 法规引用来自《住房租赁条例》（国令第 812 号）与《民法典》公开文本；示例合同、金额与个人信息均为合成或脱敏数据。

---

## 应用开发（app/）

租安帮助租客在同一个案件里核对合同、整理入住存证、核算押金和准备争议材料。系统给出风险提示和参考金额，租客自行决定是否采纳、导出和提交。

应用代码位于 [app](app/)，需求与设计见 [SRS](SRS/README.md)。

| 要做的事 | 从这里开始 |
|---|---|
| 了解技术选型、架构和各项接口 | [技术手册](SRS/design/technical-guide.md) · [系统架构图](SRS/assets/architecture/leaseguard.svg) |
| 安装、启动、管理账号、查看路由 | [运行指南](app/README.md) |
| 确认已实现的功能与限制 | [实现状态](SRS/design/implementation-status.md) |
| 修改页面或接口 | [React 页面](app/src/views/) · [前端请求](app/src/api.ts) · [FastAPI](app/backend/) |
| 修改合同核对和补证流程 | [编排逻辑](app/agent/) · [押金与追问](app/contracts/AGENT.md) · [风险审查](app/contracts/RISKS.md) · [存证](app/contracts/EVIDENCE.md) |
| 维护合同规则 | [规则格式与发布流程](app/rules/README.md) |
| 查最新实测、修复记录与验收脚本 | [reports/README.md](reports/README.md) |
| 部署到云服务器 / 查看当前实例 | [云服务器部署指南](docs/deployment.md) · [部署记录](DEPLOYMENT_REPORT.md) |

服务启动后，在 `app/` 运行 `npm test`，检查[首页](http://127.0.0.1:5173/)和经前端代理访问的[健康接口](http://127.0.0.1:5173/api/health)。检查只读，不调用模型。新增或恢复其他测试前，先说明要发现什么问题、使用哪些数据、如何操作、如何判定结果及是否有外部调用或写入，待项目负责人确认。

### 当前页面与路由

| 路径 | 页面 | 说明 |
|---|---|---|
| `/`、`/home` | 营销首页 | 滚动高亮导航、Hero 交互（案卷倾斜/悬停预览/押金去向条）、四条线路预览、示例推演、隐私与数据、FAQ；未登录 CTA 去 `/login`、`/register` |
| `/login`、`/register` | 登录 / 注册 | 左侧品牌封面固定在视口（sticky），右侧表单独立滚动；支持“返回首页” |
| `/cases` | 案件列表 | 真实案件列表（当前案件、示例标记、地址、更新时间、进入案件）；租客/顾问可用，侧边栏“全部案件”可达 |
| `/cases/:caseId/:view` | 案件工作台 | `overview` 案件总览、`review` 合同审查、`evidence` 入住存证、`deposit` 押金核算、`dispute` 争议材料、`handoff` 人工交接、`authority` 授权与数据 |
| `/workspace`、`/:role/:view` | 工作台入口 / 角色视图 | `/workspace` 载入后落到当前案件；`tenant`、`counsel`、`operator`、`admin` 各自权限视图 |

### 最近迭代与验收（2026-12-26 ～ 12-28）

- **2026-12-28 云部署与线上实测**：已部署到云服务器并接入 DeepSeek（`deepseek-flash`）风险审查、低内存 OCR 与 PostgreSQL 队列；主链路实测通过，问题清单与证据见 [云部署实测报告](reports/cloud-deploy-2026-12-28/README.md)，部署过程与运维见 [DEPLOYMENT_REPORT.md](DEPLOYMENT_REPORT.md)。后续已修复 **CF-03**（押金返还时间允许空格匹配）与 **CF-05**（附件清单不再误写“已附”），**CF-01** 已补建测试顾问账号 `counsel.one`；CF-02 / CF-04 属产品策略，暂未改动。
- **2026-12-28 工作台与首页细化**：存证包「交付回执」卡片；Agent 物件补证面板重构；争议材料「所需材料 / 补充信息」分区与纵向事实时间线（修复与右侧确认栏及“添加事件”按钮重叠）；人工交接移除任务快照与技术详情；总览站内通知卡内部滚动并与左侧线路卡片底部对齐。线上用 WebKit（Safari 内核）实机复核关键页面，无页面报错。
- **三轮可用性修复**（争议材料、存证、核对/确认、通知、响应式等）与「01 安印」品牌：[第一轮实测](reports/usability-2026-12-26/租安-LeaseGuard-实测问题报告.md) · [第二轮复测](reports/usability-2026-12-26-retest/租安-LeaseGuard-修复复测报告.md) · [第三轮检查](reports/usability-2026-12-27-round3/租安-LeaseGuard-第三轮视觉与布局检查报告.md)。
- **营销首页**：接手恢复 → 用户实测（HP-01～HP-08）→ 修复 → 导航滚动选中态、Hero 动效与注册页左栏固定；当前有效记录见 [首页实测修复](reports/homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md) 与 [导航/Hero/注册页记录](reports/homepage-2026-12-27-motion-nav/租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md)，全部目录见 [reports/README.md](reports/README.md)。
- **最近一次验收**：`npm run build`、`npm test` 通过；公开首页 99 项、路由/CTA 38 项、交互与注册页 77 项自动断言全部通过（日志与脚本随 `reports/` 入库）；Safari 27.3.1 与云端 WebKit 实机复核首页、导航选中态、注册页 sticky、争议材料与物件补证等关键页面。
- **上线前待办**：`app/index.html` 中 `canonical` / `og:url` / `og:image` 使用占位域名 `https://leaseguard.example/`，上线时替换为正式域名；当前云端为 HTTP 测试模式，正式使用前按 [云服务器部署指南](docs/deployment.md) 配置 HTTPS 与自动备份。

### 云服务器部署

- **当前测试实例**：<http://47.94.36.71/>（阿里云 Linux，原生 systemd 部署，HTTP 演示模式，仅合成数据；已创建管理员 `admin.one` 与测试顾问 `counsel.one`）。源码 `/opt/leaseguard/src`，前端 `/srv/leaseguard/web`，数据库 PostgreSQL 16。
- **仓库内配置**：[`docs/deployment.md`](docs/deployment.md)（Docker Compose、HTTP/HTTPS、初始化管理员、配置项与运维）；根目录 [`Dockerfile`](Dockerfile)、[`Dockerfile.web`](Dockerfile.web)、[`docker-compose.yml`](docker-compose.yml)、[`deploy/nginx.conf`](deploy/nginx.conf)、[`.env.example`](.env.example) 可直接复用。
- **当前服务器原生部署记录**：[`DEPLOYMENT_REPORT.md`](DEPLOYMENT_REPORT.md)（目录、systemd 单元、Nginx、OCR 调优、DeepSeek 配置、备份路径与排障）；测试顾问账号用途与操作见 [云部署实测报告后续处置](reports/cloud-deploy-2026-12-28/README.md)。
- **模型与密钥**：本地 OCR、规则初筛与押金核算无需密钥；可选模型支持 `deepseek`（当前线上）与 `tongji`，在服务器 `/etc/leaseguard/leaseguard.env` 或 `.env` 配置，密钥不入库。

课程阶段交付物保留在 `SRS/`、`DESIGN/`、`IMPLEMENTATION/`；历史实现可从 `agent` 分支查阅。请勿提交本机密钥、数据库、合同原件或个人资料。
