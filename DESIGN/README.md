# Part II · Design（交付目录）

> Assignment 2：把 Part I 需求转成系统设计。九项交付物 + 6 分钟全员展示；提交 **2026-11-20 19:00**。
> 当前状态（2026-11-13）：主文档已按原作业精简为 **28 页**；九项覆盖，6 组关键决策、6 张选图、6 条注释参考；完整模型 31 页。机检 **PASS=23 / WARN=1 / FAIL=0**（课堂反馈处置记录尚缺）。PPT 当前为 2026-11-14 的 v3.0「租途线路图」：11 页主讲 + 2 页附录，约 6 分钟，无演讲者备注；放映 PDF 待本机 PowerPoint 导出。

## 先看哪里

| 你要找 | 位置 |
|---|---|
| 设计正文（Markdown 源） | [`src/sections/`](src/sections/)：00 Summary → 09 Contributions |
| 设计图源与 PNG | [`models/`](models/) |
| UI 定稿（可交互 10 屏） | [`ui/leaseline/index.html`](ui/leaseline/index.html) |
| UI 屏览板 | [`ui/board/compare.png`](ui/board/compare.png) |
| 答辩 PPT | [可编辑 PPTX v3.0](../.local/dist-design-slides/LeaseGuard-Design-Slides-v3.0.pptx) / 放映 PDF 待导出（`tools/export_pptx_pdf.sh`） |
| 六分钟节奏与制作说明 | [`slides/PRESENTATION-v3.md`](slides/PRESENTATION-v3.md) |
| 评审与构建报告 | [`review/`](review/) |
| 数字与术语底座 | [`_shared/design-canon.md`](_shared/design-canon.md) |
| 进度 / 决策 / 分工 | [`status.md`](status.md)、[`DECISIONS.md`](DECISIONS.md)、[`DIVISION-OF-LABOR.md`](DIVISION-OF-LABOR.md) |

## 九项交付物

| # | 交付物 | 源文件 | 成品位置 |
|---|---|---|---|
| 1 | Design Summary | [`src/sections/00-summary.md`](src/sections/00-summary.md) | 主文档 p3 |
| 2 | Architecture & Key Decisions | [`01-architecture.md`](src/sections/01-architecture.md)、[`02-adrs.md`](src/sections/02-adrs.md) | 主文档 p4–12 |
| 3 | Design Models | [`03-models.md`](src/sections/03-models.md)、[`models/`](models/) | 主文档 p13–15 + 独立模型文件 31 页 |
| 4 | Updated Requirements | [`04-requirements.md`](src/sections/04-requirements.md) | 主文档 p16–17 |
| 5 | UI and UX Design | [`05-uiux.md`](src/sections/05-uiux.md)、[`ui/`](ui/) | 主文档 p18–20 |
| 6 | Open Issues and Risks | [`06-open-issues.md`](src/sections/06-open-issues.md) | 主文档 p21–22 |
| 7 | AI Tools Reflection | [`08-ai-reflection.md`](src/sections/08-ai-reflection.md) | 主文档 p27 |
| 8 | Annotated References | [`07-references.md`](src/sections/07-references.md) | 主文档 p23–26 |
| 9 | Team Member Contributions | [`09-contributions.md`](src/sections/09-contributions.md) | 主文档 p28 |

页码为主文档当前版本（28 页）；阅读入口见 [`docs/design-doc-map.md`](../docs/design-doc-map.md)。

## 成品与提交

| 产物 | 位置 |
|---|---|
| 主设计文档 PDF / DOCX | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.*`（28 页） |
| 独立设计模型文件 | `.local/deliverables/DESIGN/LeaseGuard-Design-Models-v1.0.*`（31 页） |
| 设计提交包 | `.local/dist-design/`（两件 PDF/DOCX + sources zip） |
| 答辩 PPT + 源包 | `.local/dist-design-slides/LeaseGuard-Design-Slides-v3.0.pptx` + sources-v3.0.zip（PDF 待导出） |

```bash
python3 tools/build_design.py          # 主文档：合并 → 两遍目录 → DOCX/PDF
python3 tools/build_models_pack.py     # 模型文件
python3 tools/check_design.py          # 九项/图号/ADR/CHG/QAS/OI/REF/数字/禁用词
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
├── review/            # 构建报告、研究材料、审计
└── _shared/           # canon、模板与共享事实
```

## 归档与约定

- **UI 备选**：前三轮备选方向已删除；只保留 LeaseLine（B）。
- **阶段方案**：2026-11-09 的设计方案与排期归档在 [`docs/planning/design-plan-2026-11-09.md`](../docs/planning/design-plan-2026-11-09.md)。
- **口径**：数字只取 `_shared/design-canon.md`；A0–A3、人工交接与免责声明不得改写。
- **提交件**：PDF/DOCX/ZIP 一律生成到 `.local/`，不随仓库；仓库只留 Markdown、图源与可复现脚本。

> 2026-11-14：展示 v3.0「租途线路图」以产品自身线路语法重制视觉，UI 使用当前 Design 原型；v2.0 保留作历史文件。

前轮边界变更与验证：[关键确认流程与边界修订记录](review/boundary-fix-verification-2026-11-13.md)。

本轮精简与原作业逐项核对：[精简核对记录](review/design-concision-review-2026-11-13.md)。
