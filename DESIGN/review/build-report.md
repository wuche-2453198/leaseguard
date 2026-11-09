# Part II 构建报告（build_design.py）

> 自动生成，请勿手改。复现：`python3 tools/build_design.py`

| 项 | 值 |
|---|---|
| 生成时间 | 2026-11-09 17:03:56 |
| 输出 DOCX | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.docx` |
| 输出 PDF | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.pdf` |
| PDF 页数 | 124 |
| 构建遍数 | 2（pass1、pass2） |
| 目录条目 | 78 条，命中 78 条 |
| 图片 | 17/17 已嵌入 |
| 图片宽度 | 17 张，宽 9.6–14.5 cm（16/17 张落在 14–15 cm） |
| 表格 | 48 个 |
| 合并稿 | 1952 行 / 约 11.8 万字 / H1 12 / H2 69 |
| 耗时 | 总计 12.6 s（md2docx 1.0 s / PDF 3.5 s / 两遍合计） |

## 页数体检

| 指标 | 值 |
|---|---|
| 本稿页数 / canon D5 预算 | 124 / ≤40 页 |
| 非空白字符 / 每页密度 | 112,938 / 911 字 |
| 对照 SRS v2.0 | 74 页 / 764 字/页（体积 2.00×） |
| 按 SRS 密度折算页数 | 148 页 |

> 结论：页数主要取决于内容体积，不是版式；若要满足 ≤40 页，需要砍正文或调整 D5 预算。

> ⚠️ 竖长图按页高上限收缩（宽度低于 14 cm 的图）：9.6×21.5 cm

## 需要关注

- 1 张图片宽度不在 14–15 cm 区间（竖长图受页高约束）
- 主文档 124 页，超出 canon D5 的 ≤40 页预算 84 页；正文 112,938 字（SRS v2.0 的 2.00 倍，911 字/页），按 SRS 密度需约 148 页 —— 是内容体积问题，不是排版问题；压到 40 页需砍约 68% 正文，或改 canon D5 预算

## 章节与规模

| 章 | 文件 | 汉字数 |
|---|---|---|
| 00 | `00-cover.md` | 79 |
| 00 | `00-summary.md` | 626 |
| 01 | `01-architecture.md` | 7030 |
| 02 | `02-adrs.md` | 5896 |
| 03 | `03-models.md` | 5677 |
| 04 | `04-requirements.md` | 4714 |
| 05 | `05-uiux.md` | 6601 |
| 06 | `06-open-issues.md` | 4842 |
| 07 | `07-references.md` | 488 |
| 08 | `08-ai-reflection.md` | 3096 |
| 09 | `09-contributions.md` | 1655 |

## 构建警告（md2docx）

- 无

## 复现

```bash
python3 tools/check_design.py            # 先机检
python3 tools/build_design.py            # 两遍目录 + PDF
open .local/build/design/LeaseGuard-Design-pass2.pdfsrc.pdf
```
