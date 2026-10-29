# 租安 LeaseGuard — SRS v2.0 说明（精简修订版 · 可提交）

> **当前版本：v2.0（2026-10-29），回应 SRS 作业反馈的精简修订版。**
> 反馈三点及处置：① 补齐独立**建模文件**（PDF + 源文件包）；② 正文由约 6.3 万汉字压到约 2.5 万汉字、11 章保留而附录只留 A/B；③ 统一**人工交接**口径（转人工任务=系统自动创建 A2；顾问处理/用户采纳/对外动作=A1；A3 永久禁用）。
> 机器复核：`python3 tools/check_srs.py` → **PASS 14 / WARN 0 / FAIL 0**。

本目录是 **System Analysis and Design · Assignment 1（Part I）** 的交付目录。Canvas 要求两件套：**规格文档（specification document）+ 建模文件（modelling files）**，本版均已独立成件。

## 1. 交付件清单

| # | 提交件 | 文件 | 说明 |
|---|---|---|---|
| 1 | **SRS（规格文档）** | `LeaseGuard-SRS-v2.0.pdf` / `.docx` | A4；11 章 + 附录 A/B；17 张图、48 张表 |
| 2 | **建模文件（PDF）** | `LeaseGuard-建模文件-v2.0.pdf` | 22 张图、M 编号索引、源文件与 SRS 对应关系 |
| 3 | **建模文件源文件包** | `dist/LeaseGuard-建模文件源文件-v2.0.zip` | PlantUML 源 + PNG + HTML/CSS + 索引说明，可复现 |
| 4 | UI 原型 | `mockups/` | 7 屏 HTML/CSS 源 + PNG + 设计说明（已嵌入第 8 章） |
| 5 | 前序材料 | `../IDEA/v2/idea-brief-v2.pdf` | IDEA v2（4 页，团队名已统一） |
| 6 | 内部材料 | `review/`、`ai-artifacts/`、`_shared/` | 一致性审计、AI 工件、事实底座；按需作为补充材料 |

> v1.0/v1.1 旧稿、旧附录 C–H 与旧评审材料已归档至 `archive/previous/`，不再提交、不被正文引用。

## 2. 目录导航

```
SRS/
├── LeaseGuard-SRS-v2.0.pdf / .docx        ← SRS 提交版（可编辑版同源）
├── LeaseGuard-建模文件-v2.0.pdf           ← 建模文件（22 图 + 索引）
├── README.md                              ← 本文件
├── src/
│   ├── sections/ 00-cover, 00-preface, 01-toc, 02–11
│   └── appendices/ A-ears-fr（48 条 FR）、B-agency-record（13 条）
├── models/
│   ├── MODELLING.md                       ← 建模文件文字源
│   ├── README.md                          ← M 编号—图号—文件索引
│   ├── puml/（12 张 PlantUML 源）
│   ├── png/（导出图）
│   └── figs/（定位图/甘特图/旅程图 HTML 源）
├── mockups/（7 屏原型与设计系统）
├── ai-artifacts/（AI 提示词与工件）
├── review/（v1.1 不一致清单、v2.0 一致性审计）
├── _shared/（canon、旧 outline、brief）
└── archive/v1.1/（旧稿归档）
```

## 3. 章节与内容

| 章 | 内容 | 对应作业要求 |
|---|---|---|
| 1 | 目录 | §1 |
| 2 | 引言：问题与证据、范围、用户、成功判据、约束、自 idea 以来的变化 | §2（400–800 words） |
| 3 | 战略分析：SMART 目标、SWOT、TOWS、竞品与定位、价值主张与商业模式假设、战略→需求 | §3 |
| 4 | 路线图：16 周交付策略、R0.1/R0.5/R1.0、S0–S5、甘特图、DoR/DoD、范围变更 | §4 |
| 5 | 用例与流程：16 个用例简述、5 个详细规格、5 张活动/交接图、agent 工具与人工交接、追溯 | §5 |
| 6 | 术语表（18 条） | §6（≥10） |
| 7 | 补充规约：6 类常规 NFR + AI 准确性/延迟成本/自主性/隐私 + 验证计划 | §7 |
| 8 | UI 原型：7 屏与设计原则、可用性验证 | §8（≥4） |
| 9 | 参考文献（2 部书 + 2 篇论文 + 2 部法规，均带注释） | §9 |
| 10 | 团队分工与贡献 | §10 |
| 11 | AI 工具反思（六项） | §11 |
| A | 48 条 EARS 功能需求 | 支撑第 5、7 章可测试性 |
| B | 13 条授权记录（Agency Justification Record） | 支撑 7.3.3 自主性 |

## 4. 构建与复现（macOS / LibreOffice）

```bash
# 1) SRS：Markdown 合并 → 两遍目录 → docx → PDF（输出 SRS/LeaseGuard-SRS-v2.0.*）
python3 tools/build_fallback.py

# 2) 结构自检（11 章、16 UC、≥5 详规、≥4 活动图、术语、原型、文献、AI 六项、图片存在）
python3 tools/check_srs.py

# 3) 建模文件 PDF（MODELLING.md → docx → PDF）
python3 tools/md2docx.py SRS/models/MODELLING.md \
  -o SRS/models/modelling.docx --src-root SRS/models \
  --pdf-out .tmp/modelling.pdfsrc.docx --pdf-font-map auto \
  --title "租安 LeaseGuard 建模文件 v2.0" --author "租安 LeaseGuard 团队" \
  --header-left "租安 LeaseGuard · 建模文件 v2.0"
HOME=$PWD/.tmp/home soffice --headless --convert-to pdf --outdir .tmp .tmp/modelling.pdfsrc.docx
cp .tmp/modelling.pdfsrc.pdf "SRS/LeaseGuard-建模文件-v2.0.pdf"

# 4) 图表与原型
bash tools/render_puml.sh       # PlantUML 12 张
bash tools/render_html.sh       # 定位图/甘特图/旅程图
# 原型截图命令见 mockups/README.md 第 3 节

# 5) 提交包（dist/）
bash tools/make_submission_zip.sh
```

依赖：Python 3（`python-docx`）、LibreOffice（`soffice`）、poppler（`pdftotext`/`pdfinfo`）、Java + PlantUML jar、Chrome。字体：正文宋体/黑体声明；本机 PDF 用思源宋体/黑体映射。

## 5. 一致性口径（v2.0 关键）

- **人工交接**：四类阈值（争议金额 >¥5,000、进入诉讼/仲裁、用户主动要求、低置信且高风险）任一命中 → 系统**自动创建**交接任务（A2，可撤回）并通知租客；法律顾问处理与租客采纳意见为 A1；对外发送/提交由租客确认；代提交属 A3，永久禁用。
- **自主等级**：A0 仅建议、A1 确认后执行、A2 授权内自动可逆动作、A3 永久禁用。
- **关键指标**：P95 ≤180 s；高风险 recall ≥95%、全量 ≥90%、precision ≥85%；单次审查 ≤¥0.60、完整案件 ≤¥1.50、月预算 ≤¥300；SUS ≥75；存证 SHA-256 校验 100%；评测集 300+30、κ ≥0.75。
- 术语与编号以 `_shared/v2-canon.md` 为准；正文不得出现附录 C–H、BR-xx、v1.1 页数等旧口径。

## 6. 提交前人工确认（不阻塞构建）

- 团队成员、学号与贡献比例（第 10 章，36%/33%/31%）按实际核对。
- IDEA v2 已统一团队名；如课程要求不同团队名，替换 `../IDEA/v2/page1-4.svg` 与 SRS 封面后重出 PDF。
- 文件名按 Canvas 要求命名（如 `学号_姓名_LeaseGuard_SRS.pdf`）。
- 声明：本材料为信息整理与风险提示，不构成法律意见；示例合同、金额与个人信息均为合成或脱敏数据。
