# Part II 构建报告（build_design.py）

> 自动生成，请勿手改。复现：`python3 tools/build_design.py`

| 项 | 值 |
|---|---|
| 生成时间 | 2026-11-09 17:19:24 |
| 输出 DOCX | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.docx` |
| 输出 PDF | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.pdf` |
| PDF 页数 | 72 |
| 构建遍数 | 2（pass1、pass2） |
| 目录条目 | 73 条，命中 73 条 |
| 图片 | 12/12 已嵌入 |
| 图片宽度 | 12 张，宽 14.5–14.5 cm（12/12 张落在 14–15 cm） |
| 表格 | 32 个 |
| 合并稿 | 1301 行 / 约 6.7 万字 / H1 12 / H2 64 |
| 耗时 | 总计 8.5 s（md2docx 0.6 s / PDF 2.4 s / 两遍合计） |

## 页数体检

| 指标 | 值 |
|---|---|
| 本稿页数 / canon D5 预算 | 72 / ≤40 页 |
| 非空白字符 / 每页密度 | 65,156 / 905 字 |
| 对照 SRS v2.0 | 74 页 / 764 字/页（体积 1.15×） |
| 按 SRS 密度折算页数 | 85 页 |

> 结论：页数主要取决于内容体积，不是版式；若要满足 ≤40 页，需要砍正文或调整 D5 预算。

## 需要关注

- 主文档 72 页，超出 canon D5 的 ≤40 页预算 32 页；正文 65,156 字（SRS v2.0 的 1.15 倍，905 字/页），按 SRS 密度需约 85 页 —— 是内容体积问题，不是排版问题；压到 40 页需砍约 44% 正文，或改 canon D5 预算

## 章节与规模

| 章 | 文件 | 汉字数 |
|---|---|---|
| 00 | `00-cover.md` | 79 |
| 00 | `00-summary.md` | 626 |
| 01 | `01-architecture.md` | 3713 |
| 02 | `02-adrs.md` | 2988 |
| 03 | `03-models.md` | 2130 |
| 04 | `04-requirements.md` | 1532 |
| 05 | `05-uiux.md` | 2894 |
| 06 | `06-open-issues.md` | 1759 |
| 07 | `07-references.md` | 201 |
| 08 | `08-ai-reflection.md` | 1347 |
| 09 | `09-contributions.md` | 464 |

## 构建警告（md2docx）

- 无

## 复现

```bash
python3 tools/check_design.py            # 先机检
python3 tools/build_design.py            # 两遍目录 + PDF
open .local/build/design/LeaseGuard-Design-pass2.pdfsrc.pdf
```
