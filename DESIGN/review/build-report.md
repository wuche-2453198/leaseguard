# Part II 构建报告（build_design.py）

> 自动生成，请勿手改。复现：`python3 tools/build_design.py`

| 项 | 值 |
|---|---|
| 生成时间 | 2026-11-20 10:15:08 |
| 输出 DOCX | `DESIGN\deliverables\LeaseGuard-Design-v1.0.docx` |
| 输出 PDF | `DESIGN\deliverables\LeaseGuard-Design-v1.0.pdf` |
| PDF 页数 | 30 |
| 构建遍数 | 2（pass1、pass2） |
| 目录条目 | 10 条，命中 10 条 |
| 图片 | 7/7 已嵌入 |
| 图片宽度 | 7 张，宽 13.0–14.5 cm（7/7 张落在 12.5–15 cm） |
| 表格 | 8 个 |
| 合并稿 | 426 行 / 约 2.8 万字 / H1 12 / H2 28 |
| 耗时 | 总计 15.3 s（md2docx 0.9 s / PDF 5.0 s / 两遍合计） |

## 页数体检

| 指标 | 值 |
|---|---|
| 本稿页数 | 30 页 |
| 非空白字符 / 每页密度 | 27,918 / 931 字 |
| 对照 SRS v2.0 | 80 页 / 697 字/页（体积 0.50×） |
| 按 SRS 密度折算页数 | 40 页 |

> 页数仅作规模记录；验收以交付覆盖、内容正确、一致性与可读性为准。

## 章节与规模

| 章 | 文件 | 汉字数 |
|---|---|---|
| 00 | `00-cover.md` | 86 |
| 00 | `00-summary.md` | 730 |
| 01 | `01-architecture.md` | 3921 |
| 02 | `02-adrs.md` | 1766 |
| 03 | `03-models.md` | 1061 |
| 04 | `04-requirements.md` | 990 |
| 05 | `05-uiux.md` | 1626 |
| 06 | `06-open-issues.md` | 1218 |
| 07 | `07-references.md` | 169 |
| 08 | `08-ai-reflection.md` | 528 |
| 09 | `09-contributions.md` | 336 |

## 构建警告（md2docx）

- 无

## 复现

```bash
python3 tools/check_design.py            # 先机检
python3 tools/build_design.py            # 两遍目录 + PDF
open .local\build\design\LeaseGuard-Design-pass2.pdfsrc.pdf
```
