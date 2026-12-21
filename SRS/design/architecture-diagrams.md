# 架构图

本页展示租安的本地部署和可选模型调用。版本和模块现状见[当前软件版本与实现状态](implementation-status.md)，后续生产目标见[系统架构](architecture.md)第 1.8 节。

[查看系统总图](../assets/architecture/leaseguard.svg) · [技术选型、设计理由与接口手册](technical-guide.md)

## C4-01 系统上下文

```mermaid
flowchart LR
    T["租客<br/>注册与办理四项业务"]
    C["法律顾问<br/>查看获授权案件与回填意见"]
    O["运营标注员<br/>维护与回归规则"]
    A["系统管理员<br/>账号管理与规则审批"]
    SYS["租安 LeaseGuard<br/>合同审查 · 入住存证 · 退租核算 · 争议材料"]
    PG[("PostgreSQL 16<br/>业务状态、账号、任务、审计")]
    FS[("本机文件目录<br/>原件与导出物")]
    L["房东 / 中介<br/>线下沟通"]
    G["12315 / 调解 / 法院<br/>线下受理"]
    T -->|"网页操作"| SYS
    C -->|"人工交接"| SYS
    O -->|"规则草稿、校验、回归"| SYS
    A -->|"账号发放、规则发布"| SYS
    SYS --> PG
    SYS --> FS
    SYS -.->|"按次授权的文本请求"| MODEL["同济模型服务"]
    T -.->|"自行发送或提交导出文件"| L
    T -.->|"自行提交材料"| G
```

本地流程不依赖模型。租客可授权系统调用指定的外部模型服务。房东、中介、12315、调解机构和法院都在系统边界外接收租客自行保存或提交的文件。

## C4-02 容器图

```mermaid
flowchart TB
    T["租客 / 法律顾问 / 运营 / 管理员"]
    subgraph HOST["本机运行环境"]
        WEB["React 单页应用<br/>Vite 开发服务器 :5173"]
        API["FastAPI 应用 :8000<br/>账号、案件、/api/v1 领域接口"]
        WRK["后台 Worker<br/>backend.cli worker"]
        PG[("PostgreSQL 16 :55432<br/>业务记录、processing_jobs、审计")]
        FS[("backend/.data/sha256<br/>按内容哈希保存文件")]
        DOC["文档与规则引擎<br/>pypdf · RapidOCR · PyMuPDF · PyYAML · reportlab"]
    end
    T -->|"浏览器访问"| WEB
    WEB -->|"代理 /api"| API
    API -->|"SQLAlchemy 事务"| PG
    API -.->|"授权后按功能发送"| MODEL["同济模型服务"]
    API -->|"写入或读取文件"| FS
    WEB -.->|"轮询任务与业务记录"| API
    WRK -->|"领取并更新 processing_jobs"| PG
    WRK -->|"读取原件、写入导出物"| FS
    WRK --> DOC
```

API 与 Worker 使用同一套 Python 代码，启动为两个进程。`processing_jobs` 同时承担任务队列和状态记录，当前没有独立消息中间件。文件保存到本机目录，数据库保存文件元数据、内容哈希和所属案件。

## C4-03 合同审查组件

```mermaid
flowchart LR
    T["租客"]
    subgraph API["FastAPI 合同接口"]
        UP["上传文件<br/>SHA-256 与类型校验"]
        START["创建 ContractReview 与 ProcessingJob"]
        FIX["逐页修正<br/>重新识别与匹配"]
        CONF["确认审查<br/>阻止低置信页面"]
        PDF["导出修订函 PDF<br/>10 分钟签名链接"]
    end
    subgraph WORKER["Worker：contract_review"]
        EXTRACT["extract_pages<br/>pypdf 文字提取"]
        OCR["RapidOCR<br/>文本不足时识别页面图片"]
        FIELDS["extract_fields<br/>租金、押金、租期等字段"]
        CLAUSE["split_clauses<br/>按条拆分"]
        RULE["review_contract<br/>YAML 关键词规则"]
        RESULT["保存风险、缺失条款与修订函<br/>写站内通知"]
    end
    DB[("PostgreSQL")]
    FS[("本地文件目录")]
    T --> UP
    UP --> FS
    UP --> DB
    T --> START
    START --> DB
    DB --> EXTRACT
    EXTRACT --> OCR
    EXTRACT --> FIELDS
    FIELDS --> CLAUSE
    CLAUSE --> RULE
    RULE --> RESULT
    RESULT --> DB
    T --> FIX
    FIX --> DB
    T -.->|"可选"| REVIEW["预览并授权"]
    REVIEW --> SCAN["API 调用模型并校验原文引用"]
    SCAN --> DB
    T --> CONF
    CONF --> PDF
    PDF --> FS
```

合同页数超过 20 页时任务失败。单页文字少于 20 个字符时尝试 OCR，置信度低于 0.75 的页面标记为需要人工核对。内置 v0.2 检查押金金额、返还时间、月租金、租期和维修责任。本地初筛使用关键词，模型审查由租客另行授权。

## C4-04 一次合同审查的动态视图

```mermaid
sequenceDiagram
    autonumber
    actor T as 租客
    participant WEB as React 页面
    participant API as FastAPI
    participant DB as PostgreSQL
    participant FS as 本地文件目录
    participant W as Worker
    T->>WEB: 注册、登录并进入案件
    WEB->>API: POST /api/auth/register 或 /login
    API-->>WEB: 会话 Cookie、角色与 CSRF 令牌
    T->>WEB: 上传合同 PDF、文本或图片
    WEB->>API: POST /api/v1/cases/{id}/files
    API->>FS: 校验类型，按 SHA-256 写入文件
    API->>DB: 保存 StoredFile 记录
    API-->>WEB: 返回文件元数据与 10 分钟下载链接
    WEB->>API: POST /api/v1/cases/{id}/contract-reviews
    API->>DB: 创建 ContractReview 与 ProcessingJob
    API-->>WEB: 202 返回审查记录与任务
    W->>DB: 轮询到期任务
    W->>FS: 读取合同文件
    W->>W: 提取页面、OCR、识别字段、拆条与匹配规则
    W->>DB: 分阶段提交进度、结果与站内通知
    loop 前端轮询
        WEB->>API: GET /api/v1/jobs/{id}
        API->>DB: 读取任务阶段与进度
        API-->>WEB: 返回阶段、进度和错误
        WEB->>API: GET /api/v1/contract-reviews/{id}
        API-->>WEB: 返回审查状态与风险项
    end
    alt 存在低置信页面
        T->>WEB: 核对并修改页面文本
        WEB->>API: POST /api/v1/contract-reviews/{id}/pages/{page}/correct
        API->>DB: 重新匹配规则，提升修订号并清除确认
    end
    opt 租客选择片段并授权模型审查
        WEB->>API: POST /api/v1/contract-reviews/{id}/agent/risks
        API->>API: 核对授权与版本，调用模型，校验引文
        API-->>WEB: 返回复核结果或保留本地初筛
    end
    T->>WEB: 确认审查并导出修订函
    WEB->>API: POST /api/v1/contract-reviews/{id}/confirm
    WEB->>API: POST /api/v1/contract-reviews/{id}/revision-letter
    API->>FS: 写入 PDF 与 StoredFile
    API-->>WEB: 返回下载链接
    WEB->>API: GET /api/v1/downloads/{token}
    API->>FS: 读取 PDF
    API-->>T: 下载修订函
```

浏览器不直接连接 PostgreSQL 或文件目录。任务完成后，状态和下载链接都以服务端记录为准。

## DEP-01 Windows 本机部署与故障域

```mermaid
flowchart TB
    U["本机 Chrome / Edge"]
    subgraph WS["开发工作站"]
        START["npm run start:all<br/>start-all.mjs"]
        VITE["Vite :5173"]
        API["FastAPI :8000"]
        WRK["Worker 进程"]
        subgraph DATA["%LOCALAPPDATA%\\LeaseGuard"]
            PG[("PostgreSQL 16<br/>data\\pg16 · :55432")]
            LOG["logs\\postgres.log"]
            BK["backups\\*.sql<br/>手动 pg_dump"]
        end
        FS[("app\\backend\\.data\\sha256")]
    end
    U -->|"http://127.0.0.1:5173"| VITE
    VITE -->|"代理 /api"| API
    API -->|"psycopg"| PG
    API --> FS
    WRK -->|"轮询 processing_jobs"| PG
    WRK --> FS
    START --> VITE
    START --> API
    START --> WRK
    START -->|"pg_ctl 启动或迁移"| PG
    PG --> LOG
    PG -.->|"npm run db:backup"| BK
```

这一结构只适合本机原型。PostgreSQL 数据目录和文件存储都在同一台工作站上，手动备份只导出开发数据库，没有连续 WAL、对象版本、跨故障域副本或自动恢复演练。生产部署目标见[系统架构](architecture.md)第 1.8 节。

## EGR-01 当前数据边界

```mermaid
flowchart TD
    U["租客浏览器"]
    subgraph LOCAL["本机受控范围"]
        API["FastAPI"]
        W["Worker"]
        DB[("PostgreSQL<br/>字段、文本、核算与审计")]
        FS[("本地文件目录<br/>合同、存证、导出 PDF / JSON")]
        OCR["RapidOCR 与 pypdf"]
        RULE["YAML 规则引擎"]
        PDF["reportlab"]
    end
    U -->|"上传文件与填写内容"| API
    API --> DB
    API --> FS
    W --> FS
    W --> OCR
    W --> RULE
    W --> PDF
    OCR --> W
    RULE --> W
    PDF --> W
    W --> DB
    API -->|"签名下载链接，10 分钟有效"| U
    API -.->|"用户授权后发送筛选文本或合成诉求"| MODEL["同济模型服务"]
    MODEL -.->|"候选提示，交由 API 核验"| API
```

合同与存证原文件保存在本机。选择模型审查时，发送的条文仍可能包含未识别的隐私信息。发送前应逐段检查，发送后无法撤回。详见[授权范围](../../app/contracts/RISKS.md)。

## LOG-01 租房业务职责与交接

```mermaid
flowchart TB
    Tenant["租客"]
    Counsel["法律顾问"]
    UI["LeaseLine 案件入口<br/>进度、待办与下一步"]
    subgraph System["当前业务模块"]
        Case["案件与权限<br/>所有者、案件级顾问授权"]
        Review["合同审查<br/>页面、字段、风险与修订函"]
        Evidence["入住存证<br/>清单、文件哈希与归档链"]
        Deposit["退租核算<br/>主张、合同依据与证据对照"]
        Packet["争议材料<br/>通道草稿、确认与 PDF"]
        Handoff["人工交接<br/>建单、接单、意见与采纳"]
    end
    Tenant -->|"合同、存证、房东主张"| UI
    UI -->|"读取状态 / 提交操作"| Case
    Case -->|"案件 ID"| Review
    Case -->|"案件 ID"| Evidence
    Case -->|"案件 ID"| Deposit
    Review -->|"押金字段与风险提示"| Deposit
    Evidence -->|"已归档证据与缺口"| Deposit
    Deposit -->|"已确认核算版本"| Packet
    Deposit -->|"金额或人工请求触发"| Handoff
    Review -->|"低置信且高风险时触发"| Handoff
    Handoff <-->|"任务快照与复核意见"| Counsel
```

争议材料由租客确认并导出，提交动作留在系统外。人工交接在待接单阶段可以撤回；超过 48 小时未接单时通知管理员。租客采纳意见后旧争议材料失效，需要按当前核算重新组装。
