# 租安 LeaseGuard — SRS v1.1 说明（定稿 · 可提交）

> ✅ **当前版本：v1.1 定稿（Final · Ready for Submission）。** 相比 v1.0 候选稿：替换团队名占位、页眉去除版本号、统一页脚与版本标识、同步第 2/4 章与附录 C/H 的版本口径、重建 PDF 并复检目录页码与图引用。复核结论见仓库根目录 `STATUS.md`。

本目录是 **System Analysis and Design · Assignment 1（Part I）** 的交付目录。SRS PDF 共 141 页（含 8 页横排宽表），Word 可编辑版含 126 张表与 22 张图；方案与审核报告 19 页。Canvas 需要两件套：**规格文档（specification document）** 与 **建模文件（modelling files）**；另附方案审核报告与更新后的 IDEA v2。

> ℹ️ **UI V2 设计更新（2026-10-23，已落版）**：`mockups/` 已替换为锁定 shadcn/ui monochrome 参考的 7 屏新原型（见 `mockups/DESIGN.md` v2），SRS 第 8 章源文件同步更新；**v1.1 PDF 已在 Windows 用 `python tools/build_v11.py` 重建，图 8-1～8-7 已与 UI V2 源文件逐张比对通过**。7 屏侧栏品牌位均换用 Page Shield 标（`mockups/assets/leaseguard-app-icon-128.png`）；文档页眉去除版本号。本次重建保持 141 页。

## 1. 交付件清单

| # | 提交件 | 文件 | 说明 |
|---|---|---|---|
| 1 | **SRS PDF（定稿）** | `LeaseGuard-SRS-v1.1.pdf` | A4、141 页；含目录/页眉页脚/22 图/126 表 |
| 2 | **SRS 可编辑版 Word** | `LeaseGuard-SRS-v1.1.docx` | 便于批注；字体声明为宋体/黑体 |
| 3 | **建模文件** | `models/`（PlantUML 源 + PNG，含 `README.md` 索引） | 图 3-1、4-1、5-1～5-11、G-1 |
| 4 | **UI 原型文件** | `mockups/`（HTML/CSS 源 + 7 屏 PNG + `DESIGN.md`） | 图 8-1～8-7；**2026-10-23 已更新为 UI V2 设计** |
| 5 | **方案与审核报告** | `SRS-方案与审核报告.pdf` / `.docx` | Part A 详细方案 + Part B 审核优化 |
| 6 | **IDEA v2（更新版）** | `../IDEA/v2/idea-brief-v2.pdf` | 4 页：原 3 页 + 独立「AI 工具使用情况」页；第 1–3 页三处法律表述已按 SRS 附录 D 口径修订 |
| 7 | 补充材料（可选） | `ai-artifacts/`、`review/` | 提示词记录、合规清单、评分 rubric、独立评审报告 |

> 建议：1–6 作为「主提交」，7 作为「补充材料」单独上传或打包为 zip。Canvas 若限制文件数，可把 3–7 打包为 `LeaseGuard-modelling-and-supplementary.zip`。

## 2. 目录导航

```
SRS/
├── LeaseGuard-SRS-v1.1.pdf              ← 提交版 SRS（定稿）
├── LeaseGuard-SRS-v1.1.docx             ← 可编辑 SRS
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
│   ├── assets/                          ← Page Shield 概念标（7 屏侧栏使用）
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

## 3. 提交前检查清单

- [x] **团队名/团队信息**：已统一为「租安 LeaseGuard 团队」（v1.1）；如需改名，改 `src/sections/00-cover.md` 后重出 PDF。
- [ ] **成员信息**：学号、姓名、分工无误（2453198 黄茁宇、2453273 彭浩、2453204 苏黄罡）。
- [ ] **人工逐章终审完成**：事实、论证、法律口径、数据引用、图表文字均经三人人工确认。
- [x] **PDF 能打开且目录页码对**：`LeaseGuard-SRS-v1.1.pdf` 目录 133/133 条目标注页码与实际页一致。
- [x] **页脚**：p2–p141 均含「第 X 页 / 共 141 页」，封面不编号。
- [x] **页眉**：p2–p141 统一为「租安 LeaseGuard · SRS」，不标版本号。
- [x] **图片无缺失**：22/22 张图已嵌入，`SRS/models/png/` 与 `SRS/mockups/png/` 引用全部命中；UI V2 七屏 7/7 比对通过。
- [ ] **IDEA v2**：4 页、第 4 页为 AI 工具使用；页眉团队名仍为占位，若与 SRS 一起提交需同步替换。
- [ ] **文件名**：按 Canvas 要求命名（建议 `学号_姓名_LeaseGuard_SRS.pdf` 或课程指定格式）。
- [ ] **补充材料**：如 Canvas 要求 AI 工件单独提交，上传 `ai-artifacts/` 与 `review/`。
- [ ] **不要提交**：`.tmp/`、`tools/vendor/`（22MB jar）、`.DS_Store`、旧版中间图。

## 4. 文件格式与复现

- SRS 源：`src/` 下 Markdown，按 `00-cover.md` → `00-preface.md` → `01-toc.md` → `02–11` → `appendices A–H` 顺序合并。
- 构建（Windows）：`python tools/build_v11.py`（合并 → 两遍目录 → docx → Word 导出 PDF → 写入元数据）。依赖：python-docx、PyMuPDF、Microsoft Word。
- 构建（macOS/LibreOffice）：`python3 tools/build_fallback.py`（需 soffice 与 poppler；输出文件名为 v1.0，可按需改 `OUT_PDF`）。
- 图表：PlantUML 用 `!pragma layout smetana`（无 Graphviz 环境）；自制图用 Chrome headless 截图。
- 原型：`mockups/html/*.html` 可直接在浏览器打开（无外部依赖、离线可用）。

## 5. 已知说明

- 团队名已统一为「租安 LeaseGuard 团队」；其余内容已定稿。
- 市场数据为二手转引，正文已标注并给出 W10 前一手验证计划（访谈/问卷/纠纷复盘）。
- 法规条文已核对至中国政府网《住房租赁条例》（国令 812 号）与《民法典》相关条文；产品输出不构成法律意见。
- AI 使用：Idea 阶段 Qwen3.8-Flash（Qoder）用于报告可视化；SRS 阶段 DeepSeek Harness 多智能体协作辅助起草与审校；详见 SRS 第 11 章与 IDEA v2 第 4 页。
