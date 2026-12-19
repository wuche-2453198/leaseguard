# 项目阶段说明

## Part III · 三人并行开发

[前端、后端、Agent 编排](IMPLEMENTATION/DEVELOPMENT.md)已分别提供独立入口，见[隔离测试与联调结果](IMPLEMENTATION/evidence/three-layers.md)。当前 Agent 使用本地工具和规则，尚未接入真实模型。

已将第三次作业原文与中文译文放在本地 `course/assignments/`。当前完成[阶段评估](IMPLEMENTATION/README.md)和[三人分工方案](IMPLEMENTATION/DIVISION-OF-LABOR.md)，三项职责均待认领。[旧原型实测](IMPLEMENTATION/validation.md)确认不同输入共用预设风险清单、补证后另一页仍能下载旧材料。

[新版原型](IMPLEMENTATION/DEVELOPMENT.md)已支持独立开发和全流程联调。合同文字审查、押金核算、合成旧照归档、跨页旧请求拦截和 TXT 下载已在本机验证，见[首轮结果和覆盖边界](IMPLEMENTATION/evidence/2026-12-19-foundation.md)。待完成独立样本评测、真实用户走查、成员复核和正式交付。

第 15 或 16 周全员汇报，场次以 Canvas 为准。场前提交幻灯片与演示视频，2027-01-01 19:00 前提交纳入问答反馈的[九项最终成果](docs/course-map.md#part-iii)。

## 前两阶段

Part II Design 的 2026-11-19 修订稿回应 PRE 三项反馈，统一租房逻辑架构、退租核算时序和 LeaseLine 补证交互，成品位于 [`DESIGN/deliverables/`](DESIGN/deliverables/)。先看 [设计文档导航](docs/design-doc-map.md)，课堂展示另见 [展示入口](DESIGN/slides/README.md)。

Part I SRS 于 2026-11-16 完成全文可读性修订：主 PDF 80 页，保留 11 章、16 个 UC、七组详规、四段活动图、22 个术语、七屏 LeaseLine 界面及 48 条 FR；授权理由仍在补充材料。详见 [修订记录](SRS/review/readability-revision-2026-11-16.md)。

SRS 结构检查为 PASS 17 / WARN 1 / FAIL 0；WARN 是中文引言的计数口径。成员分工与 AI 使用按第 10、11 章记录；需求指标是验收目标，试点结果另按第 7 章验证计划记录。已提交的历史版本与本次修订件分开，当前未重新上传 Canvas。

历史交付入口为 [SRS 说明](SRS/README.md) 与 [课程要求映射](docs/course-map.md)。修改前基线保存在 .local/archive/srs-before-concision-2026-11-13/；Part II CHG 的原始比较对象保持不变。
