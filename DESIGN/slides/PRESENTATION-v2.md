> 2026-11-14 补充：用户已将 v2.0 调整为 11 页。本次在该修改版上另存 [v2.0 PPTX（11 页）](versions/LeaseGuard-Design-Slides-v2.0-20261114.pptx)，并按当前页序编写 [约六分钟简短演讲稿](versions/LeaseGuard-Design-v2.0-简短演讲稿.md)。以下 13 页节奏属于初次制作记录；当前排练请使用新演讲稿的 11 页顺序。各版本归档见 [versions/ 版本索引](versions/LeaseGuard-PPT-全部版本索引.md)。

# Design 展示 v2.0：节奏与制作说明

制作日期：2026-11-14。使用本机 [ppt-master](/Users/huangsirsmacbookairm5/.codex/skills/ppt-master/SKILL.md) 的 Generate PPTX Default 路线，自由设计；两阶段确认均由用户在确认页提交。完整规则与锁定值在源包的 `design_spec.md`、`spec_lock.md`。

## 六分钟节奏

这是计时与内容索引，不包含逐页讲稿。建议三位成员分别承担 A、B、C 段，姓名由团队认领。11 页正文合计 360 秒，备用页仅用于问答；实际时长需要彩排确认。

| 页 | 核心内容 | 秒 | 累计 | 建议段落 |
|---|---|---:|---|---|
| 1 | 租安 LeaseGuard：让每条建议有据可查 | 15 | 0:15 | A |
| 2 | 三个冲突，推动设计改变 | 25 | 0:40 | A |
| 3 | 逻辑架构：业务内聚、长任务异步 | 45 | 1:25 | A |
| 4 | 部署与技术：当前选择及代价 | 35 | 2:00 | A |
| 5 | 判定链与领域绑定：模型辅助、规则判断 | 35 | 2:35 | B |
| 6 | 用例实现：任务续跑、持久投递与累计预算 | 35 | 3:10 | B |
| 7 | 自动建单、顾问复核、租客采纳的边界 | 35 | 3:45 | B |
| 8 | Design 风险卡 UI：原文、规则、证据 | 40 | 4:25 | C |
| 9 | 核算 UI 与 A1：确认绑定当前版本 | 40 | 5:05 | C |
| 10 | Part III 高风险假设与验证计划 | 35 | 5:40 | C |
| 11 | 结论：把边界做实，再验证能力 | 20 | 6:00 | A |
| 12 | 备用：来源如何影响设计选择 | — | — | 问答 |
| 13 | 备用：AI 反思与成员职责 | — | — | 问答 |

## 作业要求覆盖

Assignment 2 要求 6 分钟、全员到场、课前上传 Canvas；没有规定幻灯片页数。九项是最终设计材料的要求，无须把完整文档逐段搬进六分钟展示。

| 作业关注点 | 展示位置 |
|---|---|
| Part I 后的进展、变化与原因 | 2、11 |
| 逻辑、部署、技术三视角与备选取舍 | 3、4；判定方案对比见 5 |
| 领域、结构与交互模型 | 3、5、6、7；完整模型见 Design 独立模型文件 |
| 需求更新及追溯 | 2 的 13 项变更与原编号；明细保留在 Design 第 4 章 |
| UI、UX 与关键用户流程 | 7–9，使用当前 Design 实际原型 |
| Agent 角色、工具、状态、编排与守卫 | 3、5–7、9 |
| 未决风险与 Part III PoC | 4、6、10 |
| 注释参考、AI 局限、成员贡献 | 12、13；完整注释与记录见 Design 第 7–9 章 |

## 视觉与素材

- 画布 1280×720；象牙白 `#F5F3ED`、深绿 `#173F35`、锈红 `#AD4B32`。编辑式标题与细线路表达证据、边界和人的确认。
- 标题声明 SimSun / Cambria，正文 Microsoft YaHei / Arial。当前 Mac 放映 PDF 使用并嵌入宋体 SC、Hiragino Sans GB、Arial、Caladea 等可用替代字体。PDF 可直接保持当前字形；PPTX 文本、线路与形状可编辑。
- P01：AI 生成纸面合同与证据线路隐喻，无文字、无虚构架构。原图和生成提示词在源包 `images/image_prompts.json`、`images/image_prompts.md`。
- P08：`DESIGN/ui/leaseline/png/03-card-desktop@2x.png`，完整风险卡原型截图。
- P09：`DESIGN/ui/leaseline/png/05-reconcile-desktop@2x.png`，另从同一原型实际打开并截取 `section.a1` 作为确认面板；未重画或 AI 生成 UI。
- 风险卡 0.91、金额与案件内容均为合成示例；recall、P95、RPO、RTO 等为待验证目标。
- 没有通用底部备注、演讲者 Notes、配音或对象动画。保留实质内容中的结论、限制和来源；备用页清楚标注不计入六分钟主讲。

## 构建与验证

1. 主代理逐页编写 `svg_output/*.svg`；经过第 5 页早期检查与完整最终检查。
2. ppt-master 最终 SVG 检查：13 页，0 错误、0 警告；运行 `finalize_svg.py` 构建自包含预览，`svg_to_pptx.py --no-notes` 导出原生可编辑 PPTX。原始导出及 postflight 报告保留在本机工程中。
3. LibreOffice 导入中英混排时，原始导出的紧凑文本框发生意外换行。使用 [兼容处理脚本](../../tools/fix_pptx_text_compat.py) 仅增加文本框横向余量并明确关闭自动缩放，保持文字、字号、格式、图片、形状 ID 和非幻灯片包部件不变。此处理只对原始导出执行一次。
4. 从兼容处理后的包渲染 13 页 PDF，逐页检查排版；检查 PDF 中无文字越出画布，PPTX 无 Notes 部件。最终包的 XML 与已检查的渲染输入语义一致。

最终验证与兼容处理报告在源包 `validation/`。完整复现命令见源包 `REPRODUCE.md`。原始材料与旧文档修改前备份在 `.local/archive/design-slides-before-remake-2026-11-14/`。

## 使用

成品在 `.local/dist-design-slides/`，与 Design 正文提交包分开，避免文档打包覆盖幻灯片。课前上传成品、三人彩排及收到反馈后的修订仍由团队执行；本次没有上传 Canvas。
