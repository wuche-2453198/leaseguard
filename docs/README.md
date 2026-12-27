# 项目文档索引

> 面向课程提交、应用运行与团队协作的导航。根入口：[README](../README.md) · 当前状态：[STATUS](../STATUS.md) · 交付说明：[交付说明](../交付说明.md)。

## 1. 当前应用（`app/`）与实测迭代

| 文档 | 用途 |
|---|---|
| [app/README.md](../app/README.md) | 安装、启动、账号与模型配置、页面路由、连通性检查（`npm test`） |
| [reports/README.md](../reports/README.md) | **实测、修复、验收脚本、日志与截图总索引**（按时间列出每轮报告与当前是否有效） |
| [首页实测报告](../reports/homepage-2026-12-27-user-test/租安-LeaseGuard-宣传首页实测报告.md) | 用户实测：HP-01～HP-08 问题清单与证据 |
| [首页实测修复记录](../reports/homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md) | HP-01～HP-08 逐项修复、公开 99 项 + 路由 38 项验收 |
| [导航/Hero/注册页记录](../reports/homepage-2026-12-27-motion-nav/租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md) | 滚动选中态（连续跟手）、Hero 动效与交互、注册页 sticky；77 项验收 |
| [三轮可用性记录](../reports/usability-2026-12-26/租安-LeaseGuard-实测问题报告.md) | 第一轮实测 → [第二轮复测](../reports/usability-2026-12-26-retest/租安-LeaseGuard-修复复测报告.md) → [第三轮视觉检查](../reports/usability-2026-12-27-round3/租安-LeaseGuard-第三轮视觉与布局检查报告.md) |
| [云部署功能实测报告](../reports/cloud-deploy-2026-12-28/README.md) | 云服务器主链路实测、问题清单（CF-01～CF-05）与后续处置 |
| [课堂答辩材料（2026-12-28）](../deliverables/Defense-2026-12-28/README.md) | 12 分钟答辩流程、PPT 分页规划、逐页讲稿、内容支撑、问答准备与演示清单 |
| [云服务器部署指南](deployment.md) | Docker Compose 部署、HTTP/HTTPS、管理员初始化、配置与运维；当前线上实例采用原生 systemd |
| [部署记录](../DEPLOYMENT_REPORT.md) | 当前云服务器原生部署详情：目录、systemd、Nginx、低内存 OCR、DeepSeek 接入与排障 |
| [产品展示截图](media/) | README「产品展示」区块使用的首页与工作台截图（合成数据；2026-12-28 线上版本） |
| [STATUS.md](../STATUS.md) | 当前应用状态与最近验收摘要 |
| [交付说明.md](../交付说明.md) | 当前交付物 + Part I–III 课程阶段交付索引 |
| [技术手册](../SRS/design/technical-guide.md) | 技术选型、架构、接口与 Agent 编排 |
| [实现状态](../SRS/design/implementation-status.md) | 已实现功能、限制与未测范围 |

## 2. 课程阶段文档（历史交付，仍为有效依据）

| 文档 | 用途 |
|---|---|
| [IMPLEMENTATION/DEVELOPMENT.md](../IMPLEMENTATION/DEVELOPMENT.md) | Part III 课程原型的独立开发、联调与测试 |
| [IMPLEMENTATION/README.md](../IMPLEMENTATION/README.md) | Part III 评估、缺口与排期 |
| [IMPLEMENTATION/DIVISION-OF-LABOR.md](../IMPLEMENTATION/DIVISION-OF-LABOR.md) | 三人开发分工、工作量与交接 |
| [course-map.md](course-map.md) | 三次作业要求及九项交付物映射 |
| [design-doc-map.md](design-doc-map.md) | Part II 主文档阅读指南与关键边界入口 |
| [repo-map.md](repo-map.md) | 仓库结构、入库/本地边界、归档策略与构建命令 |
| [planning/design-plan-2026-11-09.md](planning/design-plan-2026-11-09.md) | Part II 阶段方案与排期（已归档，保留决策依据） |
| [SRS/README.md](../SRS/README.md) | Part I 交付件清单、SRS 章节与建模说明 |
| [DESIGN/README.md](../DESIGN/README.md) | Part II 交付目录导航、设计正文、UI 与幻灯片 |
| [course/README.md](../course/README.md) | 课程材料（作业 PDF、讲义；本地保留，不入库） |

## 3. 三类文档，别混用

1. **课程要求**以 `course/assignments/` 的三份原始 PDF 为准；中文译文、交付清单与团队分工辅助查阅。
2. **课程交付物**：`SRS/`、`DESIGN/`、`IDEA/` 下的 Markdown/图源是源文件；PDF/DOCX/ZIP 成品与源文件一起入库（`SRS/`、`DESIGN/deliverables/`、`IDEA/`）。
3. **应用与迭代记录**：当前可运行应用在 `app/`；其运行说明归 `app/README.md`，实测/修复/验收证据归 `reports/`（总索引 [reports/README.md](../reports/README.md)）。
4. **过程记录**：`docs/planning/`、`DESIGN/review/`、`SRS/review/`、`reports/` 保留方案、评审与构建/测试证据，不作为课程提交件本身。
5. **部署文档**：`docs/deployment.md` 为通用部署指南（Docker Compose 与 HTTP/HTTPS 说明），`DEPLOYMENT_REPORT.md` 为当前线上实例的原生 systemd 部署与运维记录。

## 4. 维护约定

- 新增或修改实测/修复记录时：在 `reports/<主题>-<日期>/` 下写 Markdown 主报告、README、截图与验收脚本，并同步更新 [reports/README.md](../reports/README.md)。
- **Markdown 为唯一事实源**：早期内嵌截图的单文件 HTML 报告已归档到本机 `.local/archive/report-html-2026-12-27/`；云部署实测的单文件 HTML、22MB 测试 PDF 与含个人数据的 JSON 归档到 `.local/archive/cloud-deploy-2026-12-28/`，均不入库；不要重复提交生成 HTML。
- 验收日志放 `reports/*/logs/*.log`（`.gitignore` 已放行入库）；脚本中间输出写入 `verify-output/`、`__pycache__/` 等不入库路径。
- 更新命令、路由或页面结构时，同步检查 `README.md`、`app/README.md`、`STATUS.md` 与本索引，避免多处重复描述互相过期。
