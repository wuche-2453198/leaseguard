# 构建与评审清单 Build Manifest（给 reviewer）

> **当前仓库状态：SRS v1.1 定稿（Final · Ready for Submission，141 页，Windows Word 构建）+ UI V2 原型设计更新（2026-10-23）。**
> 注意：v1.1 定稿 PDF 内的第 8 章配图仍为旧版（v1.0 设计）；`SRS/mockups/` 与第 8 章源文件已更新为 UI V2，若需把 UI V2 写入最终 PDF，需在 Windows 上运行 `python tools/build_v11.py` 重建。

- **SRS 定稿**：`SRS/LeaseGuard-SRS-v1.1.pdf`（141 页 A4；md5 `c04bc262da084313bf8305f3e029daef`）· `.docx`
- **构建环境**：Windows + Microsoft Word（COM 导出 PDF）+ Python（`tools/build_v11.py`）；本机为 macOS，无法复现 Word 分页（LibreOffice 重排约 179 页），故不替换定稿 PDF
- **UI 原型（V2）**：`SRS/mockups/`（7 屏 HTML/CSS + 3200×2000 PNG + `DESIGN.md` v2）；锁定参考为用户提供的 shadcn/ui monochrome 风格
- **评审材料**：`SRS/review/`（compliance checklist、rubric、independent review、merge-review）
- **提交包**：`dist/`（运行 `bash tools/make_submission_zip.sh` 生成，SRS 使用 v1.1）
- **已知差异（需人工决策）**：UI V2 未进入 v1.1 PDF；提交时可选择「v1.1 PDF + 独立 mockups 包」或先在 Windows 重建 PDF
