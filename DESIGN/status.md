# Part II 当前交付状态

更新：2026-11-14。课程最终提交：2026-11-20 19:00。本文记录当前文件状态，不将文件存在等同最终课程验收。

| 工件 | 当前内容与状态 |
|---|---|
| Design Summary | 一页中文总结，交代进展、变化原因和待验证事项 |
| Architecture and Key Decisions | 三视角、Agent边界、五组质量目标、六组关键决策；原ADR编号保留 |
| Design Models | 主文档2张核心UML；独立模型31页、11图及契约 |
| Updated Requirements | 单一变更表，13条变化/理由/追溯；取消表后重复详述 |
| UI and UX Design | 2张实际界面、4条用户流；十屏原型与移动样张另附 |
| Open Issues and Risks | 合并为5组PoC实验，保留OI追溯、判据和失败调整 |
| AI Tools Reflection | 使用、贡献、局限、纠错与人工验证；删除无可核验账本支撑的工时/费用估算 |
| Annotated References | 6条直接影响设计的资料，每条注释正文200–300英文词 |
| Team member contributions | 保留三成员四类职责；实际完成与署名须成员核对 |

主文档28页、6张选图；完整模型31页。结构机检23 PASS / 1 WARN / 0 FAIL；WARN为课堂反馈处置记录尚缺。模型文件只同步主文档引用，11张图和模型范围不变。

已完成的关键边界修正（A1绑定、出域、删除、恢复、幂等与降级）保留在精简稿。性能、准确率、供应商条件与灾难恢复仍在Part III验证。

PPT与放映PDF已于2026-11-14用本机ppt-master重制，11页主讲（360秒节奏）+2页备用，无演讲者备注；UI来自Design当前原型，现行确认与交接边界已同步。成品见`.local/dist-design-slides/`与[展示说明](slides/PRESENTATION-v2.md)。旧PPT保留作历史文件。课程展示场次以Canvas为准；展示前上传slides、全员6分钟展示，以及收到反馈后的处置记录仍须完成。

原作业核对和删减依据见[精简核对记录](review/design-concision-review-2026-11-13.md)。成品和源包输出在`.local/deliverables/DESIGN/`及`.local/dist-design/`。
