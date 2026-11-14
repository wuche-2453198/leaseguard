# Part II 构建报告（build_design.py）

> 自动生成，请勿手改。复现：`python3 tools/build_design.py`

| 项 | 值 |
|---|---|
| 生成时间 | 2026-11-13 20:58:55 |
| 输出 DOCX | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.docx` |
| 输出 PDF | `.local/deliverables/DESIGN/LeaseGuard-Design-v1.0.pdf` |
| PDF 页数 | 28 |
| 构建遍数 | 2（pass1、pass2） |
| 目录条目 | 10 条，命中 10 条 |
| 图片 | 6/6 已嵌入 |
| 图片宽度 | 6 张，宽 14.5–14.5 cm（6/6 张落在 14–15 cm） |
| 表格 | 6 个 |
| 合并稿 | 355 行 / 约 2.5 万字 / H1 12 / H2 26 |
| 耗时 | 总计 7.2 s（md2docx 0.2 s / PDF 2.4 s / 两遍合计） |

## 页数体检

| 指标 | 值 |
|---|---|
| 本稿页数 | 28 页 |
| 非空白字符 / 每页密度 | 24,254 / 866 字 |
| 对照 SRS v2.0 | 74 页 / 764 字/页（体积 0.43×） |
| 按 SRS 密度折算页数 | 32 页 |

> 页数仅作规模记录；验收以交付覆盖、内容正确、一致性与可读性为准。

## 章节与规模

| 章 | 文件 | 汉字数 |
|---|---|---|
| 00 | `00-cover.md` | 78 |
| 00 | `00-summary.md` | 674 |
| 01 | `01-architecture.md` | 2330 |
| 02 | `02-adrs.md` | 1113 |
| 03 | `03-models.md` | 577 |
| 04 | `04-requirements.md` | 706 |
| 05 | `05-uiux.md` | 982 |
| 06 | `06-open-issues.md` | 860 |
| 07 | `07-references.md` | 141 |
| 08 | `08-ai-reflection.md` | 507 |
| 09 | `09-contributions.md` | 252 |

## 构建警告（md2docx）

- 无

## 复现

```bash
python3 tools/check_design.py            # 先机检
python3 tools/build_design.py            # 两遍目录 + PDF
open .local/build/design/LeaseGuard-Design-pass2.pdfsrc.pdf
```
