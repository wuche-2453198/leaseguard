# Part II 当前交付状态

更新：2026-11-19。课程最终提交为 2026-11-20 19:00。

| 工件 | 当前内容与状态 |
|---|---|
| Design Summary | 一页中文总结，交代进展、变化原因和待验证事项 |
| Architecture and Key Decisions | 租赁业务逻辑图、部署与技术视图、Agent 和审批边界、备选与取舍 |
| Design Models | 第 3 章为关键模型选图，独立模型文件收录完整 UML 与契约 |
| Updated Requirements | CHG-01 至 CHG-14，沿用 Part I SRS 编号 |
| UI and UX Design | LeaseLine 十屏、案件进度与待办、补证和重确认示例 |
| Open Issues and Risks | PRE 反馈处置、原型走查与 Part III PoC 判据 |
| AI Tools Reflection | 使用、贡献、局限、纠错与人工验证；删除无可核验账本支撑的工时/费用估算 |
| Annotated References | 6条直接影响设计的资料，每条注释正文200–300英文词 |
| Team member contributions | 三人均分，各占 1/3；UI 设计归黄茁宇，苏黄罡转可用性与无障碍评审 |

正文和模型的实际页数、图数见 [正文构建报告](review/build-report.md) 和 [模型构建报告](review/models-pack-report.md)。校验见 [结构检查](review/check-report.md) 与 [LeaseLine 走查](review/leaseline-validation-2026-11-19.md)。

已完成的关键边界修正（确认绑定、出域、删除、恢复、幂等与降级）保留在精简稿。性能、准确率、供应商条件与灾难恢复仍在Part III验证。

课堂展示版本与节奏另见 [展示说明](slides/README.md)，课程场次以 Canvas 为准。

本轮成品和源包位于 [`deliverables/`](deliverables/)。
