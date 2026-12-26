# 建模文件索引 Modelling Files Index（v2.0）

本目录是 SRS v2.0 的建模文件源文件与导出图，共 **22 张图（M-01–M-22）**，当前正文选图与补充图的对应关系以下表和 MODELLING.md 为准；历史图号保留。

- 交付件：`SRS/LeaseGuard-建模文件-v2.0.pdf`（22 张图 + 图目录 + 说明）；本目录 `MODELLING.md` 为可编辑源稿。
- 22 张中 **15 张**进入 SRS 正文（图 3-1、5-1、5-2、5-3、5-5～5-8、8-1～8-7）；其余 **7 张**为补充：M-04、M-05、M-07、M-11、M-12、M-14、M-15。

## 1. 图表索引

| M | SRS 图号 | 图名 | 类型 | 源文件 | 正文位置 |
|---|---|---|---|---|---|
| M-01 | 图 5-1 | 系统上下文图 | 上下文图 | `puml/fig5-1-context.puml` | §5.1 |
| M-02 | 图 5-2 | 租客侧用例图 | 用例图 | `puml/fig5-2-usecase-tenant.puml` | §5.2 |
| M-03 | 图 5-3 | 治理与人工侧用例图 | 用例图 | `puml/fig5-3-usecase-governance.puml` | §5.2 |
| M-04 | —（不进 SRS） | 合同审查子用例图 | 用例图 | `puml/fig5-3-usecase-contract-review.puml` | — |
| M-05 | —（补充） | agent 工具调用与人工交接泳道图 | 泳道活动图 | `puml/fig5-4-handoff.puml` | §5.5 |
| M-06 | 图 5-5 | 合同审查主流程 | 活动图 | `puml/fig5-5-activity-contract-review.puml` | §5.5 |
| M-07 | —（不进 SRS） | 合同审查异常与重试子流程 | 活动图 | `puml/fig5-6-activity-review-exception.puml` | — |
| M-08 | 图 5-6 | 入住存证流程 | 活动图 | `puml/fig5-6-activity-evidence.puml` | §5.5 |
| M-09 | 图 5-7 | 退租押金核算流程 | 活动图 | `puml/fig5-7-activity-deposit.puml` | §5.5 |
| M-10 | 图 5-8 | 争议材料与人工交接流程 | 活动图 | `puml/fig5-8-activity-dispute.puml` | §5.5 |
| M-11 | —（不进 SRS） | 规则库版本发布与回归 | 活动图 | `puml/fig5-10-activity-rule-release.puml` | — |
| M-12 | —（不进 SRS） | agent 编排与人机交接时序图 | 时序图 | `puml/fig5-11-sequence-agent-handoff.puml` | — |
| M-13 | 图 3-1 | 市场定位：立场 × 干预深度 | 定位图（HTML） | `figs/fig3-1-positioning.html` | §3.4 |
| M-14 | —（补充） | 16 周交付计划与里程碑（甘特图） | 甘特图（HTML） | `figs/fig4-1-gantt.html` | §4.1 |
| M-15 | —（不进 SRS） | 租客旅程图（7 阶段） | 旅程图（HTML） | `figs/figG-1-journey.html` | §5 任务链梳理 |
| M-16 | 图 8-1 | 风险清单 | UI 原型 | `../mockups/png/leaseline/02-list.png` | §8.3 |
| M-17 | 图 8-2 | 风险卡与修订函 | UI 原型 | `../mockups/png/leaseline/03-card.png` | §8.4 |
| M-18 | 图 8-3 | 入住存证 | UI 原型 | `../mockups/png/leaseline/04-evidence.png` | §8.5 |
| M-19 | 图 8-4 | 退租押金核算 | UI 原型 | `../mockups/png/leaseline/05-reconcile.png` | §8.6 |
| M-20 | 图 8-5 | 争议材料 | UI 原型 | `../mockups/png/leaseline/06-dispute.png` | §8.7 |
| M-21 | 图 8-6 | 人工交接 | UI 原型 | `../mockups/png/leaseline/09-handoff.png` | §8.8 |
| M-22 | 图 8-7 | 授权与数据 | UI 原型 | `../mockups/png/leaseline/07-autonomy.png` | §8.9 |

导出 PNG 与源文件同名、放在 `png/`（PlantUML 与前 3 张 HTML 自制图，共 15 张）；UI 原型截图在 `../mockups/png/leaseline/`（7 张）。22 张合计 12 张 PlantUML + 3 张 HTML 自制 + 7 张 UI 原型。

## 2. 渲染与复现

```bash
# PlantUML 12 张 → png/
java -jar tools/vendor/plantuml.jar -tpng -o "$PWD/SRS/models/png" SRS/models/puml/*.puml

# HTML/CSS 自制 3 张（M-13/14/15，源在 figs/）→ png/
bash tools/render_html.sh SRS/models/figs/fig3-1-positioning.html \
  SRS/models/png/fig3-1-positioning.png 1600 1000 2
# fig4-1-gantt.html、figG-1-journey.html 同理；截图后按内容裁去多余白边

# UI 原型 7 张（M-16–M-22）：源 DESIGN/ui/leaseline/index.html
# 深链 ?view=list|card|evidence|reconcile|dispute|handoff|autonomy
# 截图方法见 DESIGN/ui/README.md；导出到 ../mockups/png/leaseline/
```

- PlantUML 使用 `tools/vendor/plantuml.jar`；每个 `.puml` 含 `!pragma layout smetana`（无 Graphviz 环境，纯 Java 布局）、字体 `PingFang SC`、`dpi 200`。
- 修改 `.puml` 或截图后，需重渲染对应 PNG，并同步 `MODELLING.md`；重新生成 `SRS/LeaseGuard-建模文件-v2.0.pdf`（命令见 `MODELLING.md` 第四节）。

## 3. 质量检查

- 每张 PNG 渲染后逐张目检：中文可读、无 tofu、无重叠/裁切、连线不穿越用例椭圆。
- `.puml` 静态检查：必须包含 `!pragma layout smetana`；缺失时会渲染成 Graphviz 错误图（绿字），绿色像素占比 > 1% 即视为失败图，需修复后重渲染。
- 图号、文件名、正文引用三者一致：正文引用路径为 `models/png/<文件名>.png`（第 8 章为 `mockups/png/leaseline/<文件名>.png`）。
- 人工交接口径（Canon §6）：图中一律写「系统自动创建交接任务（A2）」，不得写成「用户点按钮才转人工」或「转人工为 A1」；顾问人工处理，租客决定采纳；导出需确认当前内容，发送与提交由租客自行在系统外完成；确认不能开启 A3 禁止动作。
