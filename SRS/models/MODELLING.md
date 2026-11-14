# 租安 LeaseGuard 建模文件 v2.0

## LeaseGuard Modelling Files

系统分析与设计 · System Analysis and Design · Assignment 1（Part I）

团队：租安 LeaseGuard 团队

黄茁宇 · 彭浩 · 苏黄罡

版本 v2.0 · 2026-11-13 同步修订 · 对应 SRS：LeaseGuard-SRS-v2.0.pdf

源文件包：SRS/models/

<!-- coverend -->

# 一、用途与图例

本文件是 SRS v2.0 的独立建模文件，收录系统全部 22 张模型图，每张图给出图名、类型、SRS 图号、源文件与关联章节/用例，可直接对照 SRS 正文与源文件阅读。

- **覆盖范围**：上下文图 1 张、用例图 3 张、活动图 7 张、时序图 1 张、定位图与甘特图各 1 张、旅程图 1 张、UI 原型 7 张。
- **与 SRS 的关系**：22 张中 10 张与 SRS 正文一一对应（图 5-2、5-3、5-5～5-8、8-3～8-6）；其余 12 张（M-01、M-04、M-05、M-07、M-11～M-17、M-22）为补充建模证据，不进正文，但均可在源文件包中找到可编辑版本。
- **图例**：蓝底圆角框为正常业务流程或用例；绿底泳道/框为 Agent 编排器、工具与规则服务；橙底为法律顾问与判定节点；灰线框或云/队列为外部系统与线下接收方。

**编号与术语**

- **M 编号**：本文件与源文件包的模型编号（M-01–M-22），与 SRS 图号独立。
- **SRS 图号**：SRS v2.0 正文图号（图 x-y）；标「—」表示该图不进 SRS 正文。
- **自主等级**：A0 仅建议；A1 确认后执行；A2 授权内自动（可逆、内部、低影响）；A3 高影响自动（本项目永久禁用）。
- **人工交接统一口径**：转人工 = 系统在四类阈值（争议金额 > ¥5,000、进入诉讼或仲裁、租客主动要求、低置信且命中高风险）任一命中时**自动创建交接任务（A2）**，内部可逆、接单前可撤回；法律顾问处理与租客采纳意见为人工（A1）；导出需租客确认，发送与提交由租客自行完成；系统代发与代提交不在范围。

# 二、图目录

| M 编号 | 图名 | 类型 | SRS 图号 | 源文件 | 关联章节 / UC |
|---|---|---|---|---|---|
| M-01 | 系统上下文图 | 上下文图 | —（补充） | `puml/fig5-1-context.puml` | §5.1；UC-01–UC-16 |
| M-02 | 租客侧用例图 | 用例图 | 图 5-2 | `puml/fig5-2-usecase-tenant.puml` | §5.2；UC-01–UC-14 |
| M-03 | 治理与人工侧用例图 | 用例图 | 图 5-3 | `puml/fig5-3-usecase-governance.puml` | §5.2；UC-11、UC-15、UC-16 |
| M-04 | 合同审查子用例图 | 用例图 | —（不进 SRS） | `puml/fig5-3-usecase-contract-review.puml` | §5.2；UC-02–UC-05、UC-15 |
| M-05 | agent 工具调用与人工交接泳道图 | 泳道活动图 | —（补充） | `puml/fig5-4-handoff.puml` | §5.5；5.6 节；UC-11 |
| M-06 | 合同审查主流程 | 活动图 | 图 5-5 | `puml/fig5-5-activity-contract-review.puml` | §5.5；UC-02–UC-05 |
| M-07 | 合同审查异常与重试子流程 | 活动图 | —（不进 SRS） | `puml/fig5-6-activity-review-exception.puml` | §5.5；UC-02、UC-11 |
| M-08 | 入住存证流程 | 活动图 | 图 5-6 | `puml/fig5-6-activity-evidence.puml` | §5.5；UC-06、UC-07 |
| M-09 | 退租押金核算流程 | 活动图 | 图 5-7 | `puml/fig5-7-activity-deposit.puml` | §5.5；UC-08、UC-09、UC-11 |
| M-10 | 争议材料与人工交接流程 | 活动图 | 图 5-8 | `puml/fig5-8-activity-dispute.puml` | §5.5；UC-10–UC-12 |
| M-11 | 规则库版本发布与回归 | 活动图 | —（不进 SRS） | `puml/fig5-10-activity-rule-release.puml` | §5.6、§7；UC-15 |
| M-12 | agent 编排与人机交接时序图 | 时序图 | —（不进 SRS） | `puml/fig5-11-sequence-agent-handoff.puml` | §5.6；表 5-3；UC-02、UC-11、UC-16 |
| M-13 | 市场定位：立场 × 干预深度 | 定位图（HTML） | —（补充） | `figs/fig3-1-positioning.html` | §3.3 |
| M-14 | 16 周交付计划与里程碑（甘特图） | 甘特图（HTML） | —（补充） | `figs/fig4-1-gantt.html` | §4.1 |
| M-15 | 租客旅程图（7 阶段） | 旅程图（HTML） | —（不进 SRS） | `figs/figG-1-journey.html` | §5 需求来源（用户研究） |
| M-16 | 上传与解析进度 | UI 原型 | —（补充） | `../mockups/html/01-upload.html` | 第 8 章补充原型；UC-02 |
| M-17 | 风险清单 | UI 原型 | —（补充） | `../mockups/html/02-risk-list.html` | 第 8 章补充原型；UC-03、UC-04 |
| M-18 | 风险卡详情 | UI 原型 | 图 8-3 | `../mockups/html/03-risk-card.html` | §8.4；UC-03–UC-05 |
| M-19 | 入住存证 | UI 原型 | 图 8-4 | `../mockups/html/04-evidence.html` | §8.5；UC-06、UC-07 |
| M-20 | 押金核算 | UI 原型 | 图 8-5 | `../mockups/html/05-deposit.html` | §8.6；UC-08、UC-09 |
| M-21 | 争议材料包 | UI 原型 | 图 8-6 | `../mockups/html/06-dispute.html` | §8.7；UC-10–UC-12 |
| M-22 | 自主边界与数据设置 | UI 原型 | —（补充） | `../mockups/html/07-autonomy.html` | 第 8 章补充原型；UC-11、UC-13、UC-14 |

# 三、建模图

## M-01 系统上下文图（图 5-1）

![M-01 系统上下文图（图 5-1）](png/fig5-1-context.png)

界定系统边界：租客、法律顾问、运营标注员、系统管理员为参与者；LLM 供应商（仅脱敏文本出域）、通知网关、12315/调解机构/人民法院（仅生成材料）、可信时间戳服务为外部系统，房东/中介只作为线下接收方。关联 §5.1 与全部 16 个用例。

## M-02 租客侧用例图（图 5-2）

![M-02 租客侧用例图（图 5-2）](png/fig5-2-usecase-tenant.png)

租客侧 14 个用例及其 include/extend 关系：UC-02 include UC-03，UC-03 extend UC-04、UC-05，UC-06 extend UC-07，UC-08 include UC-09，UC-10 include UC-12。关联 §5.2、UC-01–UC-14。

## M-03 治理与人工侧用例图（图 5-3）

![M-03 治理与人工侧用例图（图 5-3）](png/fig5-3-usecase-governance.png)

UC-11 自动创建内部任务后，法律顾问可执行 UC-16 接单复核；两者是先后过程，建单不保证必定接单；运营标注员与系统管理员共同执行 UC-15（发布规则库版本并跑回归）。关联 §5.2、UC-11/15/16。

## M-04 合同审查子用例图（补充）

![M-04 合同审查子用例图](png/fig5-3-usecase-contract-review.png)

细化 UC-02–UC-05 与 UC-15 的关系，并注明 UC-02 的内部步骤（本地 OCR 与版式还原 → 条款抽取 → 规则匹配 → 风险卡与缺失条款），其中规则匹配使用 UC-15 发布的规则版本。该图不进 SRS 正文，作为 M-02/M-03 的补充证据保留。

## M-05 agent 工具调用与人工交接泳道图（图 5-4）

![M-05 agent 工具调用与人工交接泳道图（图 5-4）](png/fig5-4-handoff.png)

编排器先检查授权，再在白名单内调用工具（含重试与交接 ≤8 次、token ≤60k）并做阈值判断；命中四类阈值时**系统自动创建交接任务（A2）**并立即告知租客，法律顾问 48 h 内接单目标，随后复核（A1），租客决定是否采纳（A1）。对外发送与提交始终由租客完成，图中不设 A3 节点。关联 §5.5、5.6 节、UC-11。

## M-06 合同审查主流程（图 5-5）

![M-06 合同审查主流程（图 5-5）](png/fig5-5-activity-contract-review.png)

上传合同 → 本地 OCR 与校验 → 条款抽取 → 规则逐条比对 → 风险卡、缺失条款与修订建议；低置信且高风险或用户主动要求时，系统自动创建交接任务（A2）交法律顾问复核（A1）。修订函仅生成草稿，租客确认后自行导出。关联 UC-02–UC-05。

## M-07 合同审查异常与重试子流程（补充）

![M-07 合同审查异常与重试子流程](png/fig5-6-activity-review-exception.png)

校验未通过时标注失败原因（页数/清晰度/OCR 置信度），在任务总预算内允许重试；仍不达标则由系统自动创建交接任务（A2）或告知无法处理并保留请求记录，达标后返回主流程。该图不进 SRS 正文，作为图 5-5 失败路径的补充证据，关联 UC-02、UC-11。

## M-08 入住存证流程（图 5-6）

![M-08 入住存证流程（图 5-6）](png/fig5-6-activity-evidence.png)

租客按交割清单逐项拍照或录像，Agent 受控环境计算哈希并记录模拟时间，与合同附件比对生成证据缺口；缺口补拍提醒为 A2，存证包封装校验后由租客确认归档（A1）。关联 UC-06、UC-07。

## M-09 退租押金核算流程（图 5-7）

![M-09 退租押金核算流程（图 5-7）](png/fig5-7-activity-deposit.png)

从合同提取押金与可扣项，录入房东主张后逐条核对合同依据与存证证据，生成「主张/依据/证据」三列对照表与应退金额（A0 仅建议）。命中人工交接阈值时系统自动创建交接任务（A2），顾问复核后由租客决定是否采纳（A1）。关联 UC-08、UC-09、UC-11。

## M-10 争议材料与人工交接流程（图 5-8）

![M-10 争议材料与人工交接流程（图 5-8）](png/fig5-8-activity-dispute.png)

租客选择 12315/调解/小额诉讼通道，Agent 汇总事实时间线、证据目录与文书草稿；逐项确认后，命中阈值即由系统自动创建交接任务（A2）。顾问复核文书与证据链（A1），最后生成提交清单与时效日历，由租客导出材料并自行提交。关联 UC-10–UC-12。

## M-11 规则库版本发布与回归（补充）

![M-11 规则库版本发布与回归](png/fig5-10-activity-rule-release.png)

运营标注员提出规则变更后，规则与评测服务执行静态自检与标注回归集评测（recall / precision / F1），未达门禁则循环修订；管理员审批为 A1，灰度 10% 与异常回滚为 A2，全量发布为 A1。该图不进 SRS 正文，关联 UC-15 与第 7 章 NFR。

## M-12 agent 编排与人机交接时序图（补充）

![M-12 agent 编排与人机交接时序图](png/fig5-11-sequence-agent-handoff.png)

一次合同审查的完整调用序列：创建任务后依次调用 `ocr_extract`、`clause_extract`、`rule_match`、`doc_generate`，展示风险清单（A0 仅建议）并记录修订函确认（A1）；命中阈值时 `human_handoff` **由系统自动创建交接任务（A2）**，顾问以 48 h 内接单为目标（A1），租客决定是否采纳（A1）。工具调用含重试与交接 ≤8 次、单任务 token ≤60k。关联 §5.6、表 5-3、UC-02/11/16。

## M-13 市场定位图（历史定位草图，不进精简 SRS）

![M-13 市场定位：立场 × 干预深度（历史定位草图，不进精简 SRS）](png/fig3-1-positioning.png)

以「立场（中立—租客侧）× 干预深度」两轴定位：LeaseGuard 落在「中立工具 + 相邻专业服务」象限，为团队定位假设，不证明竞品能力或市场空白。关联 §3.3 市场与竞争定位。

## M-14 16 周交付计划与里程碑（历史计划草图，不进精简 SRS）

![M-14 16 周交付计划与里程碑（历史计划草图，不进精简 SRS）](png/fig4-1-gantt.png)

给出 16 周计划、M0–M6 里程碑与 R0.1 walking skeleton、R0.5 beta、R1.0 final 三个发布的时间对应。关联 §4.1；SRS 表格为当前计划，历史甘特草图不证明进度已完成。

## M-15 租客旅程图（补充）

![M-15 租客旅程图（7 阶段）](png/figG-1-journey.png)

租客从找房到纠纷处理的 7 阶段旅程，标注各阶段痛点与系统介入点（审查、存证、核算、材料）。该图不进 SRS 正文，作为团队假设的旅程草图保留，不是已完成用户研究的证据，正文以第 5 章用例承载对应需求。

## M-16 上传与解析进度（图 8-1）

![M-16 上传与解析进度（图 8-1）](../mockups/png/01-upload.png)

上传合同后的五步解析进度与 OCR 重试提示，给出「P95 ≤ 180 s」的等待预期与数据处置说明。关联 第 8 章补充原型、UC-02。

## M-17 风险清单（图 8-2）

![M-17 风险清单（图 8-2）](../mockups/png/02-risk-list.png)

按风险等级筛选的清单，行内给出条款位置、风险等级与置信度，可进入风险卡与缺失条款。关联 第 8 章补充原型、UC-03、UC-04。

## M-18 风险卡详情（图 8-3）

![M-18 风险卡详情（图 8-3）](../mockups/png/03-risk-card.png)

原文高亮 + 编号批注，按「依据 / 改法 / 应留证据 / 置信度」分段呈现，底部固定免责声明；修订函起草为 A2，导出前另行确认当前内容（A1）。关联 §8.4、UC-03–UC-05。

## M-19 入住存证（图 8-4）

![M-19 入住存证（图 8-4）](../mockups/png/04-evidence.png)

按 6 区域 14 项逐项核验，展示证据缺口、补拍提醒与存证包哈希；归档前需租客确认（A1）。关联 §8.5、UC-06、UC-07。

## M-20 押金核算（图 8-5）

![M-20 押金核算（图 8-5）](../mockups/png/05-deposit.png)

「主张 / 依据 / 证据」三列对照与应退金额建议（A0 仅建议），界面明确标注「非法律结论」；进入争议材料前需租客确认（A1）。关联 §8.6、UC-08、UC-09。

## M-21 争议材料包（图 8-6）

![M-21 争议材料包（图 8-6）](../mockups/png/06-dispute.png)

材料完整度、事实时间线、文书草稿与提交清单三栏，界面不提供代提交入口（A3 禁用），对外提交由租客自行完成。关联 §8.7、UC-10–UC-12。

## M-22 自主边界与数据设置（图 8-7）

![M-22 自主边界与数据设置（图 8-7）](../mockups/png/07-autonomy.png)

A0–A3 等级表与动作授权表：A3 禁用、删除用破坏色、开关只读展示；人工交接条件明确为**系统在阈值触发时自动创建交接任务（A2）**，法律顾问处理与意见采纳为人工（A1），确认导出后由租客自行发送或提交。关联 第 8 章补充原型、UC-11、UC-13、UC-14。

# 四、源文件清单与复现命令

## 4.1 源文件清单

| 类型 | 数量 | 位置 |
|---|---|---|
| PlantUML 源文件（M-01–M-12） | 12 | `puml/*.puml` |
| PlantUML 导出图 | 12 | `png/fig5-*.png` |
| HTML/CSS 自制图（M-13–M-15） | 3 | `figs/*.html` |
| HTML 自制图导出 | 3 | `png/fig3-1-positioning.png`、`png/fig4-1-gantt.png`、`png/figG-1-journey.png` |
| UI 原型源文件（M-16–M-22） | 7 | `../mockups/html/*.html` + `../mockups/mockup.css` + `../mockups/assets/` |
| UI 原型导出图 | 7 | `../mockups/png/01–07-*.png` |
| 索引与说明 | 2 | `README.md`、`MODELLING.md` |

PNG 与源文件同名；本文件共引用 22 张图（15 张位于 `png/`，7 张位于 `../mockups/png/`）。

## 4.2 复现命令

```bash
# 1) PlantUML 12 张 → png/（需 Java；jar 已随仓库提供）
java -jar tools/vendor/plantuml.jar -tpng \
  -o "$PWD/SRS/models/png" SRS/models/puml/*.puml

# 2) HTML 自制 3 张 → png/（Chrome headless，@2x）
bash tools/render_html.sh \
  SRS/models/figs/fig3-1-positioning.html \
  SRS/models/png/fig3-1-positioning.png 1600 1000 2
# fig4-1-gantt.html、figG-1-journey.html 同理（换成同名路径）；
# 截图后按内容裁去多余白边，使图表紧贴画布

# 3) UI 原型 7 张 → ../mockups/png/（1600×1000 视口、@2x）
bash tools/render_html.sh \
  SRS/mockups/html/01-upload.html \
  SRS/mockups/png/01-upload.png 1600 1000 2
# 02–07 同理；批量命令见 ../mockups/README.md 第 3 节

# 4) 生成本文件 DOCX 与 PDF
python3 tools/md2docx.py SRS/models/MODELLING.md \
  -o SRS/models/modelling.docx --src-root SRS/models \
  --pdf-out .tmp/modelling.pdfsrc.docx --pdf-font-map auto \
  --title "租安 LeaseGuard 建模文件 v2.0" \
  --author "租安 LeaseGuard 团队" \
  --subject "System Analysis and Design · Assignment 1"
FONTCONFIG_FILE="$PWD/tools/design-fontconfig.conf" \
  soffice "-env:UserInstallation=file://$PWD/.tmp/model-lo-profile" --headless \
  --convert-to pdf --outdir SRS/models .tmp/modelling.pdfsrc.docx
cp SRS/models/modelling.pdfsrc.pdf \
  SRS/LeaseGuard-建模文件-v2.0.pdf
pdfinfo SRS/LeaseGuard-建模文件-v2.0.pdf | grep -E "Pages|Page size"
```

说明：渲染环境无 Graphviz，PlantUML 统一使用 `!pragma layout smetana`；字体为 `PingFang SC`，`dpi 200`。所有图片均为自制，未使用网络素材或第三方 logo。
