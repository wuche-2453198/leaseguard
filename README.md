# 租安 LeaseGuard

租安帮助租客在同一个案件里核对合同、整理入住存证、核算押金和准备争议材料。系统给出风险提示和参考金额，租客自行决定是否采纳、导出和提交。

当前开发分支为 `agent-integration`。在 [app](app/) 开发和运行应用，在 [SRS](SRS/README.md) 查阅需求与设计。

| 要做的事 | 从这里开始 |
|---|---|
| 了解技术选型、架构和各项接口 | [技术手册](SRS/design/technical-guide.md) · [系统架构图](SRS/assets/architecture/leaseguard.svg) |
| 安装、启动、管理账号 | [运行指南](app/README.md) |
| 确认已实现的功能与限制 | [实现状态](SRS/design/implementation-status.md) |
| 修改页面或接口 | [React 页面](app/src/views/) · [前端请求](app/src/api.ts) · [FastAPI](app/backend/) |
| 修改合同核对和补证流程 | [编排逻辑](app/agent/) · [押金与追问](app/contracts/AGENT.md) · [风险审查](app/contracts/RISKS.md) · [存证](app/contracts/EVIDENCE.md) |
| 维护合同规则 | [规则格式与发布流程](app/rules/README.md) |

服务启动后，在 `app/` 运行 `npm test`，检查[首页](http://127.0.0.1:5173/)和经前端代理访问的[健康接口](http://127.0.0.1:5173/api/health)。检查只读，不调用模型。新增或恢复其他测试前，先说明要发现什么问题、使用哪些数据、如何操作、如何判定结果及是否有外部调用或写入，待项目负责人确认。

旧实现与课程交付物可从 `agent`、`main` 分支查阅。请勿提交本机密钥、数据库、合同原件或个人资料。
