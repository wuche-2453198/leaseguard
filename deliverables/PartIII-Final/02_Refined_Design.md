# 02  设计演进与架构

## 三个视角

图一说明谁能改变案件。租客确认审查和核算，顾问提交意见，运营人员维护规则，管理员负责发布。授权只作用于相应案件。顾问接单后查看任务快照，无法替租客作决定。

## 逻辑架构

> 租客提交合同 → 本地审查 → 租客确认 → 核算与材料  
> 房间照片 → 归档与校验 → 逐项关联扣款 → 核算版本  
> 租客授权 → 顾问查看任务快照 → 回填意见 → 租客决定  

![图一 逻辑架构](diagrams/逻辑架构.png)

图二展示本机部署。浏览器只访问网页与 API。Worker 无公开端口。任务表和案件表共享数据库，数据库停机会同时影响两条路径。

## 部署架构

> 浏览器 → Vite 5173 → FastAPI 8000 → PostgreSQL 16  
> 独立 Worker → 轮询 processing_jobs → 写回进度与结果  
> API 与 Worker → 本机文件目录 → 原件与生成物  

![图二 部署架构](diagrams/部署架构.png)

图三展示处理工具。SQLAlchemy 映射业务对象，Alembic 管理迁移。文件按摘要存储，核算输入与确认版本绑定。

## 技术架构

> React 19 与 TypeScript → FastAPI → SQLAlchemy → PostgreSQL  
> pypdf 或 RapidOCR → 本地 YAML 初筛 → 人工核对 → ReportLab  
> 选中条文并授权 → 可选模型 → 核对引用 → 展示建议或回退  

![图三 技术架构](diagrams/技术架构.png)

图源见 diagrams。当前结构依据 main 的 SRS/design/architecture.md、architecture-diagrams.md、implementation-status.md 和 app/contracts/RISKS.md。技术栈以 app/package.json 为准，未将旧版样式库列为现版依赖。

## Part II 以来的变更记录

对照 main 的 DESIGN/src/sections/02-adrs.md 第 2.1 至 2.7 节。旧文档描述设计目标，以下差异表示本次实现范围，不能据此推断旧版曾上线。

|决策|Part II 与备选|Part III 的选择、理由及代价|
|---|---|---|
|异步任务|单节点 Compose，备选为同步请求或微服务|本机多进程配数据库队列。OCR 不占用长连接，减少运维依赖。轮询有延迟，须监测积压。|
|合同处理|计划采用版面引擎和模型抽取解释|pypdf 与 RapidOCR 配本地规则，模型按需补查。断网可初筛，复杂版式需要人工核对。|
|Agent 权限|确定性编排，备选为模型自由调用|通过有限问题和版本号限制动作。减少越权，遇到范围外需求要转到业务页面。|
|证据与确认|证据链和版本绑定，备选为仅核对上传状态|核算与材料共用准入条件。发现文件变化时阻止沿用旧结果，用户需解除引用或重新组装。|
|界面与进度|任务流与状态提示，备选为只显示最终结果|联调版整合租客工作台，main 增加公开首页和直达路由。入口更明确，需持续验证返回路径和移动端。|
|外发与恢复|规划统一网关和独立备份域|选择片段并重新授权后才能发送风险审查请求。筛选仍可能漏识别，备份恢复能力待演练。|

## 变更路径

> 第六轮双金额选择 → 第七轮语义对照 → 第八轮物件补证 → 第九轮统一准入  
> 联调版工作台 → main 公开首页与路由验收 → 后续独立试点  

![图四 变更路径](diagrams/变更路径.png)

变更证据见联调版 app/evidence/agent/round6.md 至 round9.md、fd732c1 和 main 的 reports/README.md。SRS/design/requirement-changes.md 记录需求口径，不能代替实现验收。
