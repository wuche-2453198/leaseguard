# 租安 LeaseGuard — SRS v1.0 工作稿说明（人工审查与优化阶段）

> ⚠️ **当前阶段：人工审查与优化（未定稿、未提交 Canvas、非可提交阶段）。** 本目录中的 SRS、审核报告与打包产物均为**候选稿**；AI 辅助评审与自动检查仅用于辅助人工审查。待办与定级条件见仓库根目录 `STATUS.md`。

本目录是 **System Analysis and Design · Assignment 1（Part I）** 的工作稿目录。SRS 提交版 PDF 共 174 页（含 11 页横排宽表），Word 可编辑版含 127 张表与 22 张图；方案与审核报告 19 页。Canvas 需要两件套：**规格文档（specification document）** 与 **建模文件（modelling files）**；另附方案审核报告与更新后的 IDEA v2。

## 1. 当前工作稿清单（后续提交流程参考，尚不可直接提交）

| # | 提交件 | 文件 | 说明 |
|---|---|---|---|
| 1 | **SRS 候选稿 PDF** | `LeaseGuard-SRS-v1.0.pdf` | 人工审查候选稿；A4、含目录/页眉页脚/图表 |
| 2 | **SRS 可编辑版 Word** | `LeaseGuard-SRS-v1.0.docx` | 便于人工批注；字体声明为宋体/黑体 |
| 3 | **建模文件** | `models/`（PlantUML 源 + PNG，含 `README.md` 索引） | 图 3-1、4-1、5-1～5-11、G-1 |
| 4 | **UI 原型文件** | `mockups/`（HTML/CSS 源 + 7 屏 PNG + `DESIGN.md`） | 图 8-1～8-7 |
| 5 | **方案与审核报告** | `SRS-方案与审核报告.pdf` / `.docx` | Part A 详细方案 + Part B 审核优化 |
| 6 | **IDEA v2（更新版）** | `../IDEA/v2/idea-brief-v2.pdf` | 4 页：原 3 页 + 独立「AI 工具使用情况」页；第 1–3 页三处法律表述已按 SRS 附录 D 口径修订 |
| 7 | 补充材料（可选） | `ai-artifacts/`、`review/` | 提示词记录、合规清单、评分 rubric、独立评审报告 |

> 建议：1–6 作为「主提交」，7 作为「补充材料」单独上传或打包为 zip。Canvas 若限制文件数，可把 3–7 打包为 `LeaseGuard-modelling-and-supplementary.zip`。

## 2. 目录导航

```
SRS/
├── LeaseGuard-SRS-v1.0.pdf              ← 提交版 SRS
├── LeaseGuard-SRS-v1.0.docx             ← 可编辑 SRS
├── SRS-方案与审核报告.pdf / .docx        ← 详细方案 + 审核优化
├── README.md                            ← 本文件
├── src/                                 ← Markdown 源（sections 11 章 + appendices A–H）
├── models/
│   ├── README.md                        ← 图号—文件—章节索引
│   ├── puml/                            ← PlantUML 源（12 张）
│   ├── png/                             ← 导出图（200 dpi）
│   └── figs/                            ← HTML/CSS 自制图源（定位图/甘特图/旅程图）
├── mockups/
│   ├── DESIGN.md                        ← 设计 token 与组件说明
│   ├── html/                            ← 7 屏原型源（离线可打开）
│   ├── mockup.css
│   └── png/                             ← 7 屏导出图（3200×2000）
├── ai-artifacts/                        ← AI 提示词与工件（第 11 章佐证）
│   ├── README.md
│   └── prompts/                         ← 7 个工作流任务书
├── review/                              ← 独立评审与合规材料
│   ├── compliance-checklist.md
│   ├── rubric.md
│   ├── independent-review.md
│   ├── pending-confirmations.md         ← 提交前需确认项（团队名等）
│   └── SRS-方案与审核报告.md
└── _shared/                             ← 内部事实底座与章节方案（可选提交）
```

## 3. 人工终审与后续提交检查清单

- [ ] **团队名/团队信息**：确认最终团队名（当前为「请输入文本」占位）与成员分工；如需修改，替换后重新导出 PDF。
- [ ] **成员信息**：学号、姓名、分工无误。
- [ ] **人工逐章终审完成**：事实、论证、法律口径、数据引用、图表文字均经三人人工确认。
- [ ] **PDF 能打开且目录页码对**：打开 `LeaseGuard-SRS-v1.0.pdf`，翻到目录，抽查 2–3 个页码。
- [ ] **图片无缺失**：PDF 中所有图都可见；`SRS/models/png/` 与 `SRS/mockups/png/` 文件齐全。
- [ ] **IDEA v2**：4 页、第 4 页为 AI 工具使用；团队名已替换（若与 SRS 一起提交）。
- [ ] **文件名**：按 Canvas 要求命名（建议 `学号_姓名_LeaseGuard_SRS.pdf` 或课程指定格式）。
- [ ] **补充材料**：如 Canvas 要求 AI 工件单独提交，上传 `ai-artifacts/` 与 `review/`。
- [ ] **不要提交**：`.tmp/`、`tools/vendor/`（22MB jar）、`.DS_Store`、旧版中间图。

## 4. 文件格式与复现

- SRS 源：`src/` 下 Markdown，按 `00-cover.md` → `01-toc.md` → `02–11` → `appendices A–H` 顺序合并。
- 构建：`python3 tools/build_fallback.py`（合并 → 两遍目录 → docx → LibreOffice PDF）。依赖：python-docx、LibreOffice、PlantUML（`tools/vendor/plantuml.jar`）、Chrome headless。
- 图表：PlantUML 用 `!pragma layout smetana`（无 Graphviz 环境）；自制图用 Chrome headless 截图。
- 原型：`mockups/html/*.html` 可直接在浏览器打开（无外部依赖、离线可用）。

## 5. 已知说明

- 团队名为占位符，需提交前替换；其余内容已定稿。
- 市场数据为二手转引，正文已标注并给出 W10 前一手验证计划（访谈/问卷/纠纷复盘）。
- 法规条文已核对至中国政府网《住房租赁条例》（国令 812 号）与《民法典》相关条文；产品输出不构成法律意见。
- AI 使用：Idea 阶段 Qwen3.8-Flash（Qoder）用于报告可视化；SRS 阶段 DeepSeek Harness 多智能体协作辅助起草与审校；详见 SRS 第 11 章与 IDEA v2 第 4 页。
