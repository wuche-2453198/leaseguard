# 课堂展示材料包（Part II Design · 6 分钟）

> 2026-11-09 · 本目录是展示的**唯一文字来源**，可直接交给 PPT 制作 Agent。
> 背景与完整设计见 [../README.md](../README.md)；调研依据见 [../review/research/INDEX.md](../review/research/INDEX.md)。

## 1. 包里有什么

| 文件 | 作用 | 给谁看 |
|---|---|---|
| `SLIDE-CONTENT.md` | **11 页逐页内容 + 讲稿 + 版式与图规格** | 制作 Agent 的**内容来源**；演示者排练用 |
| `PPT-SPEC.md` | 16:9 视觉/字体/色板/图与图片规范/导出/交接 Prompt | 制作 Agent 的**视觉与技术要求** |
| `FACTS-QA.md` | 数字与口径白名单、术语、Q&A 10 问、禁止内容 | 制作 Agent 的**事实校验器**；答辩用 |
| `diagrams/*.mmd` | 7 张图的 Mermaid 源（C4/DFD/流程/时序/类图/状态机） | 制作 Agent 改图用；可照 SLIDE-CONTENT 手工重绘 |
| `diagrams/png/*.png` | **已渲染好的单色 PNG（2400px 宽、中文正常）** | **可直接插入 PPT**；优先用于 S3/S7/S8 |
| `CUE-CARDS.md` | 三位演示者的一页提示卡（时间/必说数字/交接句/彩排检查） | 排练与上台用 |

## 2. 三条不可协商的约束

1. **6 分钟、全员到场、幻灯上课前上传 Canvas**——三者任一失手都是硬扣分。
2. **11 页正文 + 3 页备用**；页面文字照抄 `SLIDE-CONTENT.md`，不新增页/数据/结论。
3. **数字与 A0–A3、人工交接口径不得改**；冲突时以 `FACTS-QA.md` → `SRS/_shared/v2-canon.md` 为准。

## 3. 交接步骤（建议）

1. 把本目录全部文件（`SLIDE-CONTENT.md`、`PPT-SPEC.md`、`FACTS-QA.md`、`CUE-CARDS.md`、`diagrams/` 的 PNG+mmd）连同 `brand/logo/` 与 `SRS/mockups/png/` 一并交给制作 Agent。
2. 直接使用 `PPT-SPEC.md` §5 的「交接 Prompt」开头。
3. 产出 `.pptx` + `.pdf` 后，按 `PPT-SPEC.md` §6 的 9 条验收；重点抽查 S3/S4/S6/S10 的文字与数字。
4. 三位演示者各自认领页面（A/B/C 见 `SLIDE-CONTENT.md` §0），各自熟悉自己那页的备注讲稿。
5. **至少彩排 2 次**：第 1 次对稿计时，第 2 次脱稿计时；超时按 `SLIDE-CONTENT.md` 附录 A 裁剪。
6. 上课前一晚导出 PDF 并上传 Canvas；本地 U 盘/本机各留一份。

## 4. 制作顺序（给制作 Agent）

1. 先搭母版：16:9 + 色板/字号/页脚/页码/logo（`PPT-SPEC.md` §2）。
2. 逐页填内容（`SLIDE-CONTENT.md`），先纯文字版跑通 11 页。
3. 再补图：**优先直接用 `diagrams/png/`**；S4/S5/S6 建议原生形状重绘；不能贴图时按每页「盒子与箭头」规格手绘。
4. 贴备注讲稿（每页「讲述」段），核对计时。
5. 导出 PDF → 按 §6 checklist 自检 → 交付。

## 5. 图表方案

- **已提供 PNG**：`diagrams/png/` 下 7 张图（C4 容器、出域 DFD、三段式、Harness、顺序图、类图、交接状态机），2400px 宽、中文正常、单色、已裁白边，可直接插入。
- 简单线性图（S4/S5/S6）建议原生形状重绘；复杂图可直接贴 PNG。
- 若完全没有绘图能力：使用 `SLIDE-CONTENT.md` 附录 C 的「单页文字兜底」方案，仍可撑满 6 分钟。
- 需要改图时改 `diagrams/*.mmd` 后用 Mermaid 重渲染（见 `diagrams/README.md`）。

## 6. 最小应急版（若展示就在本周）

用 `SLIDE-CONTENT.md` 附录 B 的 7 页版：S1、S3、S4、S5、S6、S10、S11；S2/S7/S8/S9 口头带过。三张图（C4 L2、出域 DFD、一个决策流程）即可支撑全部叙事。
