# Part II · Design（交付目录）

> Assignment 2：把 Part I 需求转成系统设计。九项交付物 + 6 分钟全员展示；提交 **2026-11-20 19:00**。
> 2026-11-19 PRE 反馈修订：主文档与模型采用同一押金案例，新增业务逻辑架构、跨阶段状态与待办、版本确认规则和走查记录。成品放在 [deliverables/](deliverables/) 下，规模与检查结果见 [构建报告](review/build-report.md) 和 [机检报告](review/check-report.md)。

## 先看哪里

| 你要找 | 位置 |
|---|---|
| 设计正文（Markdown 源） | [`src/sections/`](src/sections/)：00 Summary → 09 Contributions |
| 设计图源与 PNG | [`models/`](models/) |
| UI 定稿（可交互 10 屏） | [`ui/leaseline/index.html`](ui/leaseline/index.html) |
| 补证与旧确认失效 | [原型走查与结果](review/leaseline-validation-2026-11-19.md) |
| 答辩 PPT | [全部版本（v1.0 原始 / v1.0 / v2.0 / v3.0）](slides/versions/LeaseGuard-PPT-全部版本索引.md) / 放映 PDF 待导出（`tools/export_pptx_pdf.sh`） |
| 六分钟节奏与制作说明 | [`slides/PRESENTATION-v3.md`](slides/PRESENTATION-v3.md) |
| 评审与构建报告 | [`review/`](review/) |
| 数字与术语底座 | [`_shared/design-canon.md`](_shared/design-canon.md) |
| 进度 / 决策 / 分工 | [`status.md`](status.md)、[`DECISIONS.md`](DECISIONS.md)、[`DIVISION-OF-LABOR.md`](DIVISION-OF-LABOR.md) |

## 九项交付物

| # | 交付物 | 源文件 | 成品位置 |
|---|---|---|---|
| 1 | Design Summary | [`00-summary.md`](src/sections/00-summary.md) | 设计总结 |
| 2 | Architecture & Key Decisions | [`01-architecture.md`](src/sections/01-architecture.md)、[`02-adrs.md`](src/sections/02-adrs.md) | 第 1、2 章 |
| 3 | Design Models | [`03-models.md`](src/sections/03-models.md)、[`models/`](models/) | 第 3 章和独立设计模型文件 |
| 4 | Updated Requirements | [`04-requirements.md`](src/sections/04-requirements.md) | 第 4 章 |
| 5 | UI and UX Design | [`05-uiux.md`](src/sections/05-uiux.md)、[`ui/`](ui/) | 第 5 章和可交互原型 |
| 6 | Open Issues and Risks | [`06-open-issues.md`](src/sections/06-open-issues.md) | 第 6 章和走查记录 |
| 7 | AI Tools Reflection | [`08-ai-reflection.md`](src/sections/08-ai-reflection.md) | 第 8 章 |
| 8 | Annotated References | [`07-references.md`](src/sections/07-references.md) | 第 7 章 |
| 9 | Team Member Contributions | [`09-contributions.md`](src/sections/09-contributions.md) | 第 9 章 |

章级页码见主文档目录，建议阅读顺序见[设计文档导航](../docs/design-doc-map.md)。

## 成品与提交

| 产物 | 位置 |
|---|---|
| 主设计文档 PDF / DOCX | [`deliverables/`](deliverables/) 下的 `LeaseGuard-Design-v1.0.pdf` 与 `.docx` |
| 独立设计模型文件 | [`deliverables/`](deliverables/) 下的 `LeaseGuard-Design-Models-v1.0.pdf` 与 `.docx` |
| 设计提交包 | [`deliverables/`](deliverables/)：主文档、独立模型、源包和提交说明 |
| 答辩 PPT | [`slides/versions/`](slides/versions/LeaseGuard-PPT-全部版本索引.md)（各版本 PPTX 入库；放映 PDF 待导出） |

```bash
python3 tools/check_design.py --strict-numbers --report DESIGN/review/check-report.md
python3 tools/build_design.py --report DESIGN/review/build-report.md
python3 tools/build_models_pack.py --report DESIGN/review/models-pack-report.md
bash tools/make_design_submission_zip.sh
```

## 目录

```
DESIGN/
├── src/sections/      # 九项正文（00–09）
├── src/detail/        # 全量长文存档（非提交，供追溯）
├── models/            # C4 / UML / 状态机源与 PNG
├── ui/                # UI 定稿：10 屏原型 + 15 张样张 + 屏览板
├── slides/            # 当前展示入口、节奏表与历史材料
├── deliverables/      # 提交成品：主文档、模型文件、源包（PDF/DOCX/ZIP 不入库）
├── review/            # 构建报告、研究材料、审计
└── _shared/           # canon、模板与共享事实
```

## 归档与约定

- **UI 备选**：前三轮备选方向已删除；只保留 LeaseLine（B）。
- **阶段方案**：2026-11-09 的设计方案与排期归档在 [`docs/planning/design-plan-2026-11-09.md`](../docs/planning/design-plan-2026-11-09.md)。
- **口径**：数字只取 `_shared/design-canon.md`；自主等级含义、人工交接与免责声明不得改写。正文用中文等级名，表 1-3 给出 A0–A3 对照。
- **提交件**：PDF/DOCX/ZIP 生成到 `deliverables/`，交作业时直接从该目录取用；它们仍受 `.gitignore` 中 `*.pdf`、`*.docx`、`*.zip` 规则约束，不入库，仓库只留 Markdown、图源与可复现脚本。

> 2026-11-14：展示 v3.0「租途线路图」以产品自身线路语法重制视觉，UI 使用当前 Design 原型；v2.0 保留作历史文件。

前轮边界变更与验证：[关键确认流程与边界修订记录](review/boundary-fix-verification-2026-11-13.md)。

原作业逐项核对见[精简核对记录](review/design-concision-review-2026-11-13.md)。本轮 PRE 处置见[第 6 章](src/sections/06-open-issues.md)。
