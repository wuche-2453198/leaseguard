# 构建与评审清单 Build Manifest（给 reviewer）

> **当前仓库状态：SRS v1.1 定稿（Final · Ready for Submission，141 页，Windows Word 构建）+ UI V2 原型设计已落版（2026-10-23）。**
> v1.1 PDF 已在 Windows 上运行 `python tools/build_v11.py` 重建；第 8 章图 8-1～8-7 已与 UI V2 源文件逐张比对通过，不再是旧版配图。

- **SRS 定稿**：`SRS/LeaseGuard-SRS-v1.1.pdf`（141 页 A4；md5 `6d195841ca47310dce253ce14074a58d`）· `.docx`
- **构建环境**：Windows + Microsoft Word（COM 导出 PDF）+ Python（`tools/build_v11.py`，两遍 TOC）；本次已在 Windows 复现 141 页并完成 TOC/页脚/图片复核
- **UI 原型（V2）**：`SRS/mockups/`（7 屏 HTML/CSS + 3200×2000 PNG + `DESIGN.md` v2）；7 屏侧栏均使用 `assets/leaseguard-app-icon-128.png` Page Shield 标；已嵌入 SRS 第 8 章
- **评审材料**：`SRS/review/`（compliance checklist、rubric、independent review、merge-review）
- **提交包**：`dist/`（运行 `bash tools/make_submission_zip.sh` 重新生成，SRS 使用 v1.1 + UI V2）
- **复核结果**：目录 133/133、页脚 p2–p141、图 22/22（UI V2 7/7）、横向宽表 8 页、页眉无版本号；`tools/check_srs.py` → PASS 13 / WARN 1 / FAIL 0
- **剩余团队项**：IDEA v2 四页页眉仍保留「请输入文本」团队名占位，提交前由团队确认并同步重出（SRS 本体已使用「租安 LeaseGuard 团队」）。
