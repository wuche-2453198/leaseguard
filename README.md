# 租安 LeaseGuard — 租房合同风险审查与押金维权 agent

> 课程项目仓库 · System Analysis and Design · 2026–2027 学年第一学期 · Assignment 1（Part I: Ideate & Requirements Analysis）

> ## ✅ 当前阶段：SRS v1.1 定稿（Final · Ready for Submission）
> **SRS PDF/DOCX 已在 Windows 重建，UI V2 的 7 屏图文已进入第 8 章；提交包已重新生成于 `dist/`。** 机器复核：141 页、目录 133/133、页脚 p2–p141 共 140 页（封面不编号）、图片 22/22（其中 UI V2 7/7）。提交操作与仓库推送由团队执行；IDEA v2 的团队名占位仍需团队确认（见 [STATUS.md](STATUS.md)）。

租安 LeaseGuard 是一个面向个人住宅租客的 agent：把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**。MVP 覆盖四段：合同审查、入住存证、退租核算、争议材料。

## 当前进度

| 阶段 | 状态 | 产物 |
|---|---|---|
| Idea（2026-10-12） | 完成 | `IDEA/idea-brief.pdf`（3 页 v1） |
| Idea v2（2026-10-22） | 完成 | `IDEA/v2/idea-brief-v2.pdf`（4 页，新增独立「AI 工具使用情况」页） |
| **SRS v1.1** | **已定稿（可提交）** | `SRS/LeaseGuard-SRS-v1.1.pdf`（141 页）＋ `.docx` ＋ 建模/原型/审核报告；**第 8 章已同步 UI V2 的 7 屏图文（PDF 已重建）** |
| Design（Part II） | 未开始 | — |
| Implementation（Part III） | 未开始 | — |

自动化检查：`tools/check_srs.py` → PASS 13 / WARN 1 / FAIL 0（WARN 为前置部件 `01-revision.md` 缺失，属历史提示）；目录页码 133/133 按实际 PDF 复核通过、页脚 p2–p141 共 140 页（封面不编号）、图引用 22/22（UI V2 7/7 逐张比对）、横向宽表 8 页、页眉无版本号。

## 团队

- 团队名：请输入文本
- 2453198 黄茁宇（Product Owner · 规则库与后端）
- 2453273 彭浩（Agent 管线 · OCR 与评测）
- 2453204 苏黄罡（前端 · 存证与文书生成）

## 目录结构

```
.
├── STATUS.md                  # 当前阶段说明（人工审查与优化中）
├── IDEA/                      # Idea 阶段材料
│   ├── idea-brief.md/.pdf     # v1（3 页）
│   ├── page1-3.svg/png        # v1 页面源文件
│   ├── v2/                    # v2（4 页）：page1-4.svg、idea-brief-v2.pdf、README
│   └── ai-artifacts/          # Idea 阶段提示词记录
├── SRS/                       # SRS 阶段（主交付）
│   ├── LeaseGuard-SRS-v1.1.pdf/.docx          # SRS 定稿（141 页，可提交）
│   ├── LeaseGuard-SRS-方案与审核报告.pdf/.docx # 详细方案 + 审核优化报告（19 页）
│   ├── README.md              # 工作稿说明书
│   ├── src/                   # Markdown 源：11 章 + 附录 A–H
│   ├── models/                # 12 张 PlantUML 图源 + PNG + 3 张自制图 + 索引
│   ├── mockups/               # 7 屏高保真原型（HTML/CSS/PNG + 设计系统）
│   ├── ai-artifacts/          # AI 提示词与工件（第 11 章佐证）
│   ├── review/                # 合规清单、rubric、独立评审、评审处置、构建清单
│   └── _shared/               # 事实底座与章节方案（写作规范）
├── tools/                     # 可复现工具链
│   ├── build_fallback.py      # Markdown → Word → PDF（含两遍目录、横排宽表）
│   ├── md2docx.py             # A4 Word 渲染器
│   ├── render_puml.sh / render_html.sh / render_svg_pdf.sh
│   ├── check_srs.py           # 结构自检
│   └── make_submission_zip.sh # 提交包打包
├── dist/                      # 打包产物（本地生成，不入库；见 .gitignore）
├── lecture/                   # 课程讲义（本地保留，不入库）
└── System Analysis & Design Assignment_1.pdf  # 作业说明
```

## 主要交付文件

- SRS 定稿（v1.1，可提交）：[`SRS/LeaseGuard-SRS-v1.1.pdf`](SRS/LeaseGuard-SRS-v1.1.pdf) / [`.docx`](SRS/LeaseGuard-SRS-v1.1.docx)
- 方案与审核报告：[`SRS/LeaseGuard-SRS-方案与审核报告.pdf`](SRS/LeaseGuard-SRS-方案与审核报告.pdf)
- IDEA v2：[`IDEA/v2/idea-brief-v2.pdf`](IDEA/v2/idea-brief-v2.pdf)
- 建模索引：[`SRS/models/README.md`](SRS/models/README.md)
- 原型说明：[`SRS/mockups/DESIGN.md`](SRS/mockups/DESIGN.md)
- 工作稿说明：[`SRS/README.md`](SRS/README.md)
- 阶段说明与人工审查待办：[`STATUS.md`](STATUS.md)

## 如何构建 / 复现

环境：Python 3 + `python-docx`、LibreOffice（`soffice`）、Java（PlantUML）、Chrome（原型截图）。PlantUML jar 不入库，可从 Maven 下载到 `tools/vendor/plantuml.jar`。

```bash
# 1) 重建 SRS（合并 → 两遍目录 → docx → PDF）
python3 tools/build_fallback.py

# 2) 重建审核报告
python3 tools/md2docx.py SRS/review/SRS-方案与审核报告.md \
  -o SRS/LeaseGuard-SRS-方案与审核报告.docx \
  --src-root SRS/src --pdf-out .tmp/report/report-pdfsrc.docx --pdf-font-map auto
HOME=$PWD/.tmp/home soffice --headless --convert-to pdf --outdir .tmp/report .tmp/report/report-pdfsrc.docx

# 3) 结构自检
python3 tools/check_srs.py

# 4) 生成打包（dist/）
bash tools/make_submission_zip.sh
```

图表渲染与工具细节见 [`tools/README.md`](tools/README.md)。

## 仓库范围说明

以下内容**不纳入版本库**（见 `.gitignore`），仅在本地保留或按需生成：

- `lecture/`：课程讲义 PDF（体积大、版权归课程组）
- `.tmp/`：本地构建缓存
- `dist/`：由 `tools/make_submission_zip.sh` 生成的审查用打包产物（尚不可直接提交）
- `tools/vendor/`：PlantUML jar（约 22MB，可重新下载）
- `IDEA/v2/backup/`：Chrome 备选 PDF（主版本已归档）

## AI 工具使用披露

- **Idea 阶段**：Qwen3.8-Flash（在 Qoder 中调用）用于三页报告的可视化制作（版面、图表/图形资产、排版导出）。
- **SRS 阶段**：DeepSeek Harness 多智能体协作（deepseek-v4.1-flash）辅助大纲、章节起草、图表代码、原型与交叉审校。
- 所有需求决策、事实核验、法律边界与最终定稿由团队人工负责；详见 SRS 第 11 章与 IDEA v2 第 4 页。

## 说明

- 本项目为课程作业，仅用于教学与评审；产品输出为信息整理与风险提示，不构成法律意见。
- 文中法规引用来自《住房租赁条例》（国令第 812 号）与《民法典》公开文本；示例合同、金额、个人信息均为合成或脱敏数据。
- 数据来源与二手转引说明见 SRS 第 2 章、第 9 章。
