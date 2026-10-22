# 建模文件说明 Modelling Files Index

本目录是 SRS v1.0 的建模文件（Canvas 提交件之二）。每张图都有可编辑源文件与导出 PNG，文件名与 SRS 正文图号一一对应。

## 1. 图表索引 Figure Index

| 图号 | 图名 | 导出图（PNG） | 源文件 | 正文位置 |
|---|---|---|---|---|
| 图 3-1 | 市场定位图：立场 × 干预深度 | `png/fig3-1-positioning.png` | `figs/fig3-1-positioning.html` | 3.4 节 |
| 图 4-1 | 16 周交付计划与里程碑（甘特图） | `png/fig4-1-gantt.png` | `figs/fig4-1-gantt.html` | 4.4 节 |
| 图 5-1 | 系统上下文图 | `png/fig5-1-context.png` | `puml/fig5-1-context.puml` | 5.1 节 |
| 图 5-2a | 租客侧主用例图（UC-01–UC-14） | `png/fig5-2a-usecase-tenant.png` | `puml/fig5-2a-usecase-tenant.puml` | 5.2 节 |
| 图 5-2b | 治理与人工侧用例图（UC-11/15/16） | `png/fig5-2b-usecase-governance.png` | `puml/fig5-2b-usecase-governance.puml` | 5.2 节 |
| 图 5-3 | 合同审查子用例图（UC-02–05、UC-15） | `png/fig5-3-usecase-contract-review.png` | `puml/fig5-3-usecase-contract-review.puml` | 5.2 节 |
| 图 5-4 | agent 工具调用与人机交接泳道图 | `png/fig5-4-handoff.png` | `puml/fig5-4-handoff.puml` | 5.6 节 |
| 图 5-5 | 合同审查主流程活动图 | `png/fig5-5-activity-contract-review.png` | `puml/fig5-5-activity-contract-review.puml` | 5.5 节 |
| 图 5-6 | 合同审查异常与重试子流程活动图 | `png/fig5-6-activity-review-exception.png` | `puml/fig5-6-activity-review-exception.puml` | 5.5 节 |
| 图 5-7 | 入住存证流程活动图 | `png/fig5-7-activity-evidence.png` | `puml/fig5-7-activity-evidence.puml` | 5.5 节 |
| 图 5-8 | 退租押金核算流程活动图 | `png/fig5-8-activity-deposit.png` | `puml/fig5-8-activity-deposit.puml` | 5.5 节 |
| 图 5-9 | 争议材料与人工交接流程活动图 | `png/fig5-9-activity-dispute.png` | `puml/fig5-9-activity-dispute.puml` | 5.5 节 |
| 图 5-10 | 规则库版本发布与回归活动图 | `png/fig5-10-activity-rule-release.png` | `puml/fig5-10-activity-rule-release.puml` | 5.5 节 |
| 图 5-11 | agent 编排与人机交接时序图 | `png/fig5-11-sequence-agent-handoff.png` | `puml/fig5-11-sequence-agent-handoff.puml` | 5.6 节 |
| 图 8-1 | 上传与解析进度 | `../mockups/png/01-upload.png` | `../mockups/html/01-upload.html` | 8.2 节 |
| 图 8-2 | 风险清单 | `../mockups/png/02-risk-list.png` | `../mockups/html/02-risk-list.html` | 8.3 节 |
| 图 8-3 | 风险卡详情 | `../mockups/png/03-risk-card.png` | `../mockups/html/03-risk-card.html` | 8.4 节 |
| 图 8-4 | 入住存证 | `../mockups/png/04-evidence.png` | `../mockups/html/04-evidence.html` | 8.5 节 |
| 图 8-5 | 押金核算 | `../mockups/png/05-deposit.png` | `../mockups/html/05-deposit.html` | 8.6 节 |
| 图 8-6 | 争议材料包 | `../mockups/png/06-dispute.png` | `../mockups/html/06-dispute.html` | 8.7 节 |
| 图 8-7 | 自主边界与数据设置 | `../mockups/png/07-autonomy.png` | `../mockups/html/07-autonomy.html` | 8.8 节 |
| 图 G-1 | 租客旅程图（7 阶段） | `png/figG-1-journey.png` | `figs/figG-1-journey.html` | 附录 G.5 |

合计 22 张图：PlantUML 12 张（第 5 章）+ HTML/CSS 自制 3 张（3-1、4-1、G-1）+ UI 原型 7 张（第 8 章）。

## 2. 渲染与复现 Rendering

- **PlantUML（12 张）**：使用 `tools/vendor/plantuml.jar`；每个 `.puml` 含 `!pragma layout smetana`（本机无 Graphviz，Smetana 纯 Java 布局），字体 `PingFang SC`、`dpi 200`。
  ```bash
  java -jar tools/vendor/plantuml.jar -tpng -o "$PWD/SRS/models/png" SRS/models/puml/*.puml
  ```
- **HTML/CSS 自制图（3 张）**：源在 `figs/`，Chrome headless 截图（1600×900、2x）；详见 `tools/render_html.sh`。
- **UI 原型（7 张）**：`../mockups/html/*.html` + `../mockups/mockup.css`，Chrome headless 截图（1600×1000 @2x）；详见 `../mockups/DESIGN.md`。
- 所有图片均为自制（数据来源见正文与第 9 章），未使用网络素材或第三方 logo。

## 3. 质量检查 Quality Checks

- 每张 PNG 渲染后逐张目检：中文可读、无 tofu、无重叠/裁切、连线不穿越用例椭圆。
- `.puml` 静态检查：必须包含 `!pragma layout smetana`；缺失时会渲染为 Graphviz 错误图（绿字），构建脚本对绿色像素占比 > 1% 的图报警。
- 图号、文件名、正文引用三者一致；未引用的中间稿已清理。

## 4. 与正文的对应关系

- 第 5 章：图 5-1–5-11 支撑作业要求「use case diagrams for all major interactions」「activity/BPMN diagrams for primary business processes」「agent inputs/tools and human handoff」。
- 第 3、4 章与附录 G：图 3-1、4-1、G-1 为战略、路线图与用户研究的支撑材料。
- 第 8 章：7 屏原型为 UI mockups 要求，源文件可直接在浏览器离线打开。
