# 租安 LeaseGuard — 租房合同风险审查与押金维权 agent

> 课程项目仓库 · System Analysis and Design · 2026–2027 学年第一学期 · Assignment 1（Part I: Ideate & Requirements Analysis）

> ## ✅ 当前阶段：SRS v2.0 精简修订版（回应作业反馈 · 可提交）
> 针对老师对 v1.1 的三点反馈——**缺少建模文件、内容太多难读、前后不一致（如转人工自动/人工确认混用）**——本版完成重构：新增独立《建模文件 v2.0》PDF 与源文件包；正文由约 6.3 万汉字压到约 2.5 万汉字，附录由 A–H 收敛为 A/B；统一人工交接与自主等级口径。机器复核：`tools/check_srs.py` → **PASS 14 / WARN 0 / FAIL 0**；SRS PDF 75 页、17 图、48 表；建模文件 22 图。

租安 LeaseGuard 是一个面向个人住宅租客的 agent：把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**。MVP 覆盖四段：合同审查、入住存证、退租核算、争议材料；输出信息整理与风险提示，**不提供法律意见**。

## 当前进度

| 阶段 | 状态 | 产物 |
|---|---|---|
| Idea（2026-10-12） | 完成 | `IDEA/idea-brief.pdf`（3 页 v1） |
| Idea v2（2026-10-22） | 完成 | `IDEA/v2/idea-brief-v2.pdf`（4 页，含独立 AI 使用页） |
| SRS v1.0/v1.1（2026-10-23） | 已提交 → 收到反馈 | 归档于 `SRS/archive/previous/` |
| **SRS v2.0（2026-10-29）** | **当前交付** | `SRS/LeaseGuard-SRS-v2.0.pdf/.docx`＋《建模文件 v2.0》PDF＋源文件包 |
| Design（Part II） | 未开始 | — |
| Implementation（Part III） | 未开始 | — |

## 对作业反馈的处置

| 反馈 | 处置 | 位置 |
|---|---|---|
| 缺少建模文件 | 新增独立《LeaseGuard 建模文件 v2.0》PDF（22 图 + M 编号索引 + 与 SRS 图号/源文件对应）与源文件包 | `SRS/LeaseGuard-建模文件-v2.0.pdf`、`dist/LeaseGuard-建模文件源文件-v2.0.zip` |
| 内容太多、难读 | 正文约 6.3 万 → 2.5 万汉字；11 章保留，附录只留 A/B；删除重复表格与过程叙述；每章结论先行 | 全文档，详见 `SRS/README.md` |
| 前后不一致（转人工） | 统一口径：**转人工 = 系统自动创建交接任务（A2，可撤回）；顾问处理、用户采纳、对外动作 = A1；A3 永久禁用** | 5.6 节、7.3.3 节、附录 B、模型图与原型 07 屏 |

## 主要交付文件

- SRS 提交版：[`SRS/LeaseGuard-SRS-v2.0.pdf`](SRS/LeaseGuard-SRS-v2.0.pdf) / [`.docx`](SRS/LeaseGuard-SRS-v2.0.docx)
- 建模文件：[`SRS/LeaseGuard-建模文件-v2.0.pdf`](SRS/LeaseGuard-建模文件-v2.0.pdf)（22 图）
- 建模源文件索引：[`SRS/models/README.md`](SRS/models/README.md) / [`SRS/models/MODELLING.md`](SRS/models/MODELLING.md)
- 原型说明：[`SRS/mockups/DESIGN.md`](SRS/mockups/DESIGN.md)
- 工作稿说明与构建命令：[`SRS/README.md`](SRS/README.md)
- 提交说明：[`交付说明.md`](交付说明.md)、[`STATUS.md`](STATUS.md)
- 一致性审计：[`SRS/review/audit-v1-findings.md`](SRS/review/audit-v1-findings.md)（旧版）与 `SRS/review/audit-v2-report.md`（v2.0）

## 目录结构

```
.
├── README.md / STATUS.md / 交付说明.md    # 项目与提交说明（v2.0 口径）
├── IDEA/                     # Idea 阶段材料（v1 三页、v2 四页）
├── SRS/                      # SRS 阶段（主交付）
│   ├── LeaseGuard-SRS-v2.0.pdf / .docx    # SRS 提交版
│   ├── LeaseGuard-建模文件-v2.0.pdf       # 建模文件（22 图）
│   ├── src/sections/         # 00 封面/00 文档说明/01 目录/02–11 章
│   ├── src/appendices/       # A EARS 功能需求（48 条）、B 授权记录（13 条）
│   ├── models/               # MODELLING.md、README、puml/、png/、figs/
│   ├── mockups/              # 7 屏原型 HTML/CSS/PNG + DESIGN.md
│   ├── ai-artifacts/         # AI 提示词与工件（第 11 章佐证）
│   ├── review/               # 旧版不一致清单、v2.0 审计
│   ├── _shared/              # v2-canon（事实底座）与写作规范
│   └── archive/previous/     # 旧版 SRS、旧附录 C–H、旧评审归档
├── tools/                    # 构建/渲染/检查/打包脚本
├── dist/                     # Canvas 提交包（本地生成，见 .gitignore）
├── lecture/                  # 课程讲义（本地保留，不入库）
└── System Analysis and Design Assignment_1.pdf
```

## 如何构建 / 复现

环境：Python 3 + `python-docx`、LibreOffice（`soffice`）、poppler、Java（PlantUML）、Chrome。

```bash
# 1) 重建 SRS（Markdown → 两遍目录 → docx → PDF）
python3 tools/build_fallback.py

# 2) 结构自检（11 章 / 16 UC / 5 详规 / 活动图 / 术语 / 原型 / 文献 / AI 六项 / 图片）
python3 tools/check_srs.py

# 3) 重建建模文件 PDF
python3 tools/md2docx.py SRS/models/MODELLING.md -o SRS/models/modelling.docx \
  --src-root SRS/models --pdf-out .tmp/modelling.pdfsrc.docx --pdf-font-map auto \
  --title "租安 LeaseGuard 建模文件 v2.0" --author "租安 LeaseGuard 团队" \
  --header-left "租安 LeaseGuard · 建模文件 v2.0"
HOME=$PWD/.tmp/home soffice --headless --convert-to pdf --outdir .tmp .tmp/modelling.pdfsrc.docx
cp .tmp/modelling.pdfsrc.pdf "SRS/LeaseGuard-建模文件-v2.0.pdf"

# 4) 重新打包提交件
bash tools/make_submission_zip.sh
```

## 仓库范围说明

- 不入库（见 `.gitignore`）：`lecture/`、`.tmp/`、`dist/`、`tools/vendor/`、`IDEA/v2/backup/`。
- v1.0/v1.1 产物已归档到 `SRS/archive/previous/`，不再作为提交件。

## AI 工具使用披露

- **Idea 阶段**：Qwen3.8-Flash（Qoder 中调用）用于三页报告可视化。
- **SRS v1.x**：DeepSeek Harness 多智能体协作（deepseek-v4.1-flash）辅助起草、建模、原型与审校。
- **SRS v2.0 精简重构**：同一工具链完成章节重写、图号重排、建模文件生成与独立一致性审计；所有需求决策、事实核验、法律边界与最终文本由团队人工负责。详见 SRS 第 11 章。

## 说明

- 本项目为课程作业，仅用于教学与评审；产品输出为信息整理与风险提示，不构成法律意见。
- 法规引用来自《住房租赁条例》（国令第 812 号）与《民法典》公开文本；示例合同、金额与个人信息均为合成或脱敏数据。
