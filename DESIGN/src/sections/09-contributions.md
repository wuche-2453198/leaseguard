# 9 团队分工与贡献 Team Member Contributions

> 贡献比例沿用 SRS v2.0 第 10 章的 36%/33%/31%；AI 不列为贡献主体，使用见第 8 章。

## 9.1 三方向分工 Team and Roles

表 9-1 成员、Part II 角色与占比

| 成员 | Part II 角色 | 主要设计交付物 | 占比 |
|---|---|---|---|
| 黄茁宇 | 架构负责人、统稿 | 架构三视角、ADR、技术选型、出域与证据链、QAS、Design Summary | 36% |
| 彭浩 | 模型与需求负责人 | 类图/顺序图/状态机与契约、13 条变更、开放问题与验证矩阵、agentic 9 项 | 33% |
| 苏黄罡 | UI/UX 与支撑材料负责人 | 屏幕与流程、A1 组件与状态、375 规则、无障碍、参考与 AI 反思统稿 | 31% |

## 9.2 四类贡献 Four Contribution Types

- **分析**：黄（范围收敛、法规核对、成本-可靠性测算、质量属性排序）；彭（16 UC/48 FR/34 NFR 追溯、agent 边界、评测门禁）；苏（屏幕与任务链路、可用性走查、证据流程、参考素材）。
- **建模**：黄（C4/EGR/DEP、QAS、风险表）；彭（CLS/SEQ/STM、TOOL/CLAUSE 契约、INV、用例实现五步）；苏（UI-flow、屏清单、A1 组件、移动规则）。
- **设计**：黄（模块化单体与分层、确定性编排、出域单收口、哈希链与部署）；彭（三段式裁决、异步队列与幂等、规则门禁、工具契约）；苏（信息层级、状态与降级、375 规则、WCAG 口径）。
- **决策**：黄（D1/D2、ADR-01/02/05/06/09/11/13、拒绝微服务）；彭（ADR-03/04/07/10/12/14、8 步/60k、不做 RAG）；苏（D3、A1/A3 界面证明、移动方案）。

## 9.3 交付物所有者 Deliverable Owners

表 9-2 每件交付物的主笔与复核

| 交付物 | 主笔 | 复核 |
|---|---|---|
| 1 Design Summary | 黄 | 彭、苏 |
| 2 Architecture and Key Decisions | 黄（agentic 相关：彭） | 彭、苏 |
| 3 Design Models | 彭 | 黄、苏 |
| 4 Updated Requirements | 彭 | 黄 |
| 5 UI and UX Design | 苏 | 黄、彭 |
| 6 Open Issues and Risks | 彭 | 黄 |
| 7 AI Tools Reflection | 苏统稿，黄终审 | 全员 |
| 8 Annotated References | 黄 4 条、彭 3 条、苏 3 条，苏统稿 | 全员 |
| 9 Team Member Contributions | 黄统稿 | 全员确认 |

## 9.4 贡献声明 Contribution Statement

本设计文档由三名成员共同完成，各章经团队讨论与交叉复核。比例为 36%/33%/31%，与 SRS v2.0 第 10 章一致。AI 按第 8 章披露的方式用于调研、起草、图源与结构核对，未替代架构判断、事实核验与法律边界，不计入成员贡献。
