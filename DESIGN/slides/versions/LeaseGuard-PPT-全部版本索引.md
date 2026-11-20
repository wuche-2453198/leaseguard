# LeaseGuard 答辩 PPT · 全部版本

本目录集中存放 Part II Design 课堂展示 PPT 的所有已定稿版本（16:9，可编辑 PPTX），一个版本一个文件，便于对照、取用与追溯。制作过程稿（ppt-master 逐次导出、评审对比件）仍留在本地 `.local/`，不在此目录。

## 版本一览

| 版本 | 文件 | 日期 | 页数 | 大小 | SHA256（前 16 位） | 状态 |
|---|---|---|---|---|---|---|
| v1.0 原始导出 | [`LeaseGuard-Design-Slides-v1.0始-20261113.pptx`](LeaseGuard-Design-Slides-v1.0始-20261113.pptx) | 2026-11-13 09:25 | 12 | 316K | `014bbe6a142f7a1f` | 过程稿，边界修订前 |
| v1.0 | [`LeaseGuard-Design-Slides-v1.0-20261113.pptx`](LeaseGuard-Design-Slides-v1.0-20261113.pptx) | 2026-11-13 15:43 | 12 | 1.1M | `dc1f297cfc1d075a` | 已定稿，历史版本 |
| v2.0 | [`LeaseGuard-Design-Slides-v2.0.pptx`](LeaseGuard-Design-Slides-v2.0.pptx) | 2026-11-14 16:06 | 11 | 2.0M | `dfdc1d186d601c50` | 用户在 v2 基础上调整为 11 页后的最新稿 |
| v2.3 | [`LeaseGuard-Design-Slides-v2.3.pptx`](LeaseGuard-Design-Slides-v2.3.pptx) | 2026-11-20 | 12 | 2.0M | `b454ad604cda492c` | **当前展示版**（2026-11-20） |
| v3.0 | [`LeaseGuard-Design-Slides-v3.0.pptx`](LeaseGuard-Design-Slides-v3.0.pptx) | 2026-11-14 13:26 | 13（11 主讲 + 2 附录） | 1.9M | `c95794bfd5719c1b` | 已作废，仅作历史对照 |

配套讲稿：[`LeaseGuard-Design-v2.0-简短演讲稿.md`](LeaseGuard-Design-v2.0-简短演讲稿.md)（约六分钟，按 v2.0 的 11 页顺序编写）。

## 各版本差异

- **v1.0**：12 页，ppt-master 首次制作，标题为口语化短句。`原始导出` 是边界修订（A0–A3 / 委托记录口径）之前的一版，仅 316K，图片尚未嵌入完整，保留作对照。
- **v2.0**：在 v1.0 基础上重写标题为正式书面语，并把页数压到 11 页；正文强调自动建单（A2）、顾问复核与租客采纳（A1）分开表达，A1 绑定当前内容与去向、变更后失效，A3 无 UI/API/状态。当前 16:06 的版本是用户在此基础上的最新调整。
- **v2.3**：在 v2.x 结构上调整版式与叙述顺序，12 页；与 v2.0 的 11 页结构不同，正式展示前需确认采用哪一版。
- **v3.0（已作废）**：换用「租途线路图」视觉体系重新制作，11 页主讲（360 秒）+ 2 页附录；UI 全部取自 `DESIGN/ui/` 的 LeaseLine 真实原型，AI 生图仅用于封面主视觉、结论底纹与闸机图版。

## 使用约定

- 各版本事实依据一致：Assignment 2、`DESIGN/src/sections/`、`DESIGN/_shared/design-canon.md`。
- 目标值与合成案例分别标注，不作实测结论；本机生成不代表已上传 Canvas 或已完成课堂展示。
- 放映 PDF 需在本机 PowerPoint 导出（`bash tools/export_pptx_pdf.sh`），导出后逐页目检。
- **当前展示入口以 [`../README.md`](../README.md) 为准**；本目录只负责版本存档，不裁定哪一版用于正式展示。

## 来源

| 本目录文件 | 归档自 |
|---|---|
| v1.0 | 原 `SRS/LeaseGuard-PartII-Design-V1.0.pptx`（2026-11-14 迁入本目录） |
| v1.0 原始导出 | `.local/archive/LeaseGuard-PartII-Design-V1.0-原始.pptx` |
| v2.0 | `.local/dist-design-slides/LeaseGuard-Design-Slides-v2.0.pptx` |
| v2.3 | 用户本机（2026-11-20 并入） |
| v3.0 | `.local/dist-design-slides/LeaseGuard-Design-Slides-v3.0.pptx` |
| v2.0 简短演讲稿 | `.local/dist-design-slides/LeaseGuard-Design-v2.0-简短演讲稿.md` |

本地交付目录 `.local/dist-design-slides/` 继续作为工作区（含 `SHA256SUMS.txt` 与 `交付说明.txt`），本目录为入库存档，两者内容一致。
