# 项目阶段说明 Project Status

**当前阶段：SRS v1.1 定稿（Final · Ready for Submission）**
**状态：已定稿 · 可提交 Canvas（提交操作与文件命名由团队执行）**

本仓库的 SRS 主交付件为 `SRS/LeaseGuard-SRS-v1.1.pdf`（141 页）与其可编辑版 `.docx`。v1.1 在 v1.0 人工审查候选稿基础上完成收尾：替换团队名占位、统一版本标识与页脚、页眉只保留品牌与文档类型（不标版本号）、同步第 2/4 章与附录 C/H 的版本口径、重建 PDF 并复检目录页码与图引用。旧的 v1.0 产物已从仓库移除，构建可复现（见下）。

> ℹ️ **2026-10-23 UI V2 设计更新（已落版）**：`SRS/mockups/` 与第 8 章源文件已替换为锁定 shadcn/ui monochrome 参考的 7 屏新原型（见 `SRS/mockups/DESIGN.md` v2）。已在 Windows 运行 `python tools/build_v11.py` 重建 v1.1 PDF；第 8 章图 8-1～8-7 已与 UI V2 源文件逐张比对通过。

## 已完成并复核（机器可验证）

- **排版统一**：项目符号（• / ◦）全部改为数字序号（一级 1.、二级 （1），悬挂缩进）；正文 452 段统一首行缩进 2 字符、两端对齐、行距 1.4、段后 3pt；题注居中并与表格同页；标题禁止落单。
- **结构自检**：`python tools/check_srs.py` → PASS 13 / WARN 1 / FAIL 0。
  - WARN 为历史提示「缺少 `01-revision.md`（前置部件）」；修订记录实际写在 `00-preface.md` 的 0.1 节版本历史表中，不影响正文结构。
- **PDF 复核**（对最终 141 页文件）：
  - 目录页码 **133/133 命中**（逐条比对目录条目标注页与标题实际所在页）；
  - 页脚 **p2–p141 共 140 页（封面不编号）**；
  - 页眉统一为「租安 LeaseGuard · SRS」，不标版本号；
  - 图 **22/22** 全部嵌入，`models/png` 与 `mockups/png` 引用全部命中；
  - UI V2 **7/7**：图 8-1～8-7 与 `mockups/png` 逐张感知比对一致，第 8 章文字含 `shadcn/ui`、`monochrome` 等 V2 设计口径；
  - 横向宽表 **8 页**，竖排表格无溢出；
  - 全文 `请输入文本` **0** 处、`TODO/FIXME` **0** 处；
  - PDF 元数据标题/作者已写入（`租安 LeaseGuard SRS v1.1` / `租安 LeaseGuard 团队`）。

## 复现方式（Windows 环境）

```bash
# 依赖：Python 3（python-docx、PyMuPDF）+ Microsoft Word（COM 导出 PDF）
python tools/build_v11.py      # 合并 → 两遍目录 → docx → Word 导出 PDF → 复核元数据
python tools/check_srs.py      # 结构自检
```

> 说明：原 `tools/build_fallback.py` 依赖 LibreOffice（`soffice`）与 poppler（`pdftotext`/`pdfinfo`），本机不具备；`tools/build_v11.py` 为其等价替代（Word COM + PyMuPDF），输出文件名与 PDF 元数据带 v1.1，页眉只保留品牌与文档类型。

## 仍需团队人工确认（不阻塞提交，但建议核对）

1. **团队名**：已按 `租安 LeaseGuard 团队` 统一；如课程要求的团队名不同，替换 `src/sections/00-cover.md` 与 IDEA v2 页眉后重出 PDF。
2. **IDEA v2**：若与 SRS 一并提交，其页眉/页脚仍为占位名，需按同一名称替换并重出（见附录 H.5 O-01）。
3. **AI 成本/工时**：第 11 章为组内估算，可按平台账单校准（附录 H.5 O-02）。
4. **贡献比例**：第 10 章为 36% / 33% / 31%，可按实际调整。
5. **提交命名**：按 Canvas 要求命名文件（如 `学号_姓名_LeaseGuard_SRS.pdf`）。
6. **打包**：`dist/` 已由 `bash tools/make_submission_zip.sh` 重新生成（8 个文件；SRS 使用 v1.1 与 UI V2 重建版）。

> 更新人：项目组 · 更新时间：2026-10-23 · 版本：SRS v1.1
