# 仓库地图与归档策略

## 1. 顶层结构

```
.
├── README.md / STATUS.md / 交付说明.md   # 入口、阶段状态、提交说明
├── docs/                                # 课程映射、文档地图、仓库地图、归档方案
├── course/                              # 课程材料（本地；仅 README 入库）
│   ├── assignments/                     # Assignment 1 / 2 PDF
│   └── lectures/                        # 6 份讲义 PDF
├── IDEA/                                # Part 0：Idea 报告（PDF + 源文件）
├── SRS/                                 # Part I：SRS 与建模文件（PDF/DOCX + 源 + 评审）
├── DESIGN/                              # Part II：九项设计、模型、UI、幻灯片、交付成品
│   └── deliverables/                    # 主文档、独立模型与源包（PDF/DOCX/ZIP）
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

已清理：`.tmp/` 的 Chrome profile 与旧预览（约 75 MB）、`.local/build/` 构建中间物（约 50 MB）、`__pycache__`、`.DS_Store`、旧日志，以及与 `.local/archive/` 重复的旧 SRS 二进制（v1.1 PDF/DOCX、方案与审核报告 PDF/DOCX）。

## 4. 找东西

| 要找 | 去 |
|---|---|
| 课程要求原文 | `course/assignments/` |
| 九项交付物映射 | [`docs/course-map.md`](course-map.md) |
| 主文档阅读指南 | [`docs/design-doc-map.md`](design-doc-map.md) |
| 设计正文 | `DESIGN/src/sections/` |
| UI 定稿 | `DESIGN/ui/leaseline/index.html` |
| 答辩 PPT 全部版本 | `DESIGN/slides/versions/`（索引见 `LeaseGuard-PPT-全部版本索引.md`） |
| 提交件 | `DESIGN/deliverables/`、`SRS/`（PDF/DOCX/ZIP 已入库） |
| 构建/检查 | `tools/`，命令见 [`README.md`](../README.md) §如何构建 |

## 5. 约定

- 不把 `node_modules`、虚拟环境、Chrome profile、临时截图提交进仓库。
- 新增课程材料放 `course/`，不要散在根目录；新增提交件放 `DESIGN/deliverables/` 或 `SRS/`，构建中间物放 `.local/`。
- 被替代的 UI 方向与旧稿移动到 `.local/archive/`，不要直接删除；删除前确认没有文档引用。
- 改完正文先跑 `python3 tools/check_design.py` / `check_srs.py`，再重建 PDF。
