# 架构图

本页保存架构说明所引用的模型图，均以 Markdown 内的 Mermaid 代码表示。C4-01 到 C4-04 分别给出系统上下文、容器、合同审查组件和一次审查的动态协作。DEP-01、EGR-01 与 LOG-01 分别描述部署、出域控制和业务职责。图用于先理解边界，具体约束见[系统架构](architecture.md)。

## C4-01 系统上下文

```mermaid
flowchart LR
    T["租客<br/>主参与者"]
    L["法律顾问<br/>次参与者，UC-11 / UC-16"]
    O["运营标注员 / 管理员<br/>次参与者，UC-15"]
    LL["房东 / 中介<br/>线下接收，非系统参与者"]
    SYS["租安 LeaseGuard<br/>合同审查 · 入住存证 · 退租核算 · 争议材料<br/>确定性编排器 + 8 个白名单工具<br/>只做风险提示与材料整理，不提供法律意见"]
    LLM["LLM 供应商<br/>仅脱敏字段，零留存、不训练、境内"]
    NT["短信 / 邮件网关<br/>仅已授权渠道"]
    TSA["第三方时间戳<br/>正式接入预留"]
    GOV["12315 / 调解 / 法院<br/>只接收租客自行导出的材料"]
    T -->|"合同审查 / 入住存证 / 押金核算 / 材料下载"| SYS
    L -->|"复核回填（人工处理）"| SYS
    O -->|"规则发布（确认后执行 / 授权内自动）"| SYS
    SYS -->|"经过出域检查的最小脱敏内容"| LLM
    SYS -->|"提醒（授权内自动）"| NT
    SYS -->|"启用后仅发哈希"| TSA
    T -.->|"下载后自行提交材料"| GOV
    T -.->|"自行发送修订函或协商"| LL
    LL -.->|"线下交接与扣款主张"| T
```

实线表示系统交互，虚线表示线下活动。原件与证件留在私有域；导出须经租客确认。阈值命中时系统自动创建交接任务，顾问处理与回填是人工动作，租客采纳需要确认。

## C4-02 容器图

```mermaid
flowchart TB
    T["租客"]
    L["顾问 / 运营"]
    subgraph BOUND["单节点运行边界"]
        WEB["Web SPA<br/>LeaseLine / 交接工作台 / 规则管理"]
        subgraph APIC["API 服务（FastAPI）"]
            API["案件应用接口<br/>授权校验 / 业务事务 / SSE"]
            RELAY["Outbox 投递器<br/>后台读取已提交的投递意图"]
        end
        WRK["编排 Worker（Celery）<br/>状态机、规则匹配、交接与通知"]
        OCR["本地 OCR<br/>合同文字与版式抽取"]
        PG[("PostgreSQL<br/>业务状态 / 审计 / outbox")]
        MINIO[("MinIO<br/>原件 / 存证 / 导出件")]
        REDIS[("Redis<br/>异步任务队列")]
        EGRESS["出域网关<br/>唯一外联 + 反向白名单"]
    end
    LLM["LLM 供应商<br/>真实接入须核验"]
    TSA["第三方时间戳<br/>正式接入预留"]
    SMS["短信 / 邮件网关"]
    T -->|"办理租房事项"| WEB
    L -->|"复核 / 规则管理"| WEB
    WEB -->|"REST 请求 / SSE 订阅"| API
    API -->|"事务持久化案件与投递意图<br/>读取已提交状态"| PG
    PG -->|"已提交的 outbox 记录"| RELAY
    RELAY -->|"发布任务引用"| REDIS
    REDIS -->|"至少一次投递"| WRK
    API -->|"暂存原件 / 下载授权"| MINIO
    WRK -->|"私有域内提取合同页"| OCR
    WRK -->|"写入结果与进度"| PG
    WRK -->|"读原件 / 写存证与导出件"| MINIO
    WRK -->|"校验内容与目的地"| EGRESS
    EGRESS -->|"脱敏内容"| LLM
    EGRESS -.->|"启用后仅发哈希"| TSA
    EGRESS -->|"授权通知"| SMS
```

业务状态、审计记录和待投递消息保存在数据库中，队列只负责投递。模型、通知和时间戳都必须经过出域网关，Worker 和 API 都不能直接连接外部服务。

## C4-03 合同审查组件

```mermaid
flowchart LR
    T["租客"]
    subgraph PIPE["编排 Worker：合同审查管线配置"]
        ORCH["Case Orchestrator<br/>确定性状态机"]
        STEPS["Step Registry<br/>8 次工具调用模板 + 有限分支"]
        TOOLS["Tool Registry<br/>8 工具 + Schema + 等级"]
        GUARD["GuardrailChain<br/>6 层守卫"]
        BUDGET["BudgetMeter<br/>不超过 8 次工具调用 / 60k token / ¥0.60"]
        CTX["ContextAssembler<br/>token 预算装配"]
        CKPT["CheckpointStore<br/>每步快照"]
        HT["HandoffTriggerEvaluator<br/>四阈值判定"]
        FALL["FallbackRouter<br/>降级阶梯"]
    end
    OCR["本地 OCR"]
    RULE["规则引擎<br/>只读快照"]
    EGRESS["出域网关<br/>唯一外联"]
    DB[("PostgreSQL / MinIO")]
    T --> ORCH
    ORCH --> GUARD
    GUARD --> STEPS
    STEPS --> TOOLS
    TOOLS --> OCR
    TOOLS --> RULE
    TOOLS --> EGRESS
    TOOLS --> DB
    TOOLS --> HT
    GUARD --> FALL
    ORCH --> BUDGET
    ORCH --> CTX
    ORCH --> CKPT
```

工具注册表管理工具名称、输入输出 Schema 和授权等级。预算、上下文、检查点、交接判定和降级都由编排器管理，守卫链在调用前后检查输入、授权、工具、预算、出域和输出。

## C4-04 一次合同审查的动态视图

```mermaid
sequenceDiagram
    autonumber
    actor T as 租客
    participant WEB as Web SPA
    participant API as API 服务
    participant ORCH as Orchestrator 状态机
    participant GRD as Guardrails 六层
    participant OCR as 本地 OCR
    participant EG as 出域网关
    participant RULE as 规则引擎
    participant HT as Handoff Trigger
    participant DB as PostgreSQL / MinIO
    T->>WEB: 选择不超过 20 页的合同
    WEB->>API: POST /cases（幂等键）
    API->>DB: 原件暂存校验；数据库事务建 TaskRun，冻结版本并写 outbox
    API->>ORCH: outbox 投递（可重投、去重）
    ORCH->>GRD: 输入与授权守卫
    GRD-->>ORCH: 通过
    ORCH->>OCR: ocr_extract（本地）
    OCR-->>ORCH: 文本与逐页置信度
    ORCH->>EG: clause_extract（代名化后）
    EG-->>ORCH: Clause[] 与字段置信度
    ORCH->>RULE: rule_match（冻结版本）
    RULE-->>ORCH: 命中、条号与定位
    ORCH->>GRD: 输出守卫（条号存在性校验）
    ORCH->>HT: 四阈值判定
    alt 任一阈值命中
        HT->>DB: 自动创建 HandoverTask（授权内自动）
        HT-->>T: 立即通知反馈时间与费用边界
    end
    ORCH->>DB: RiskCard、成本台账与三版本水印
    ORCH-->>API: 分阶段进度事件
    API-->>T: 返回带完成范围的结果（P95 目标不超过 180 s）
    Note over ORCH,DB: 工具消息均经 ToolRegistry 的授权、预算、审计包装。BudgetMeter 按调用计量：不超过 8 次工具调用、累计 60k token、单次不超过 ¥0.60；预留交接调用，第 9 次调用阻断，续跑不重置预算。OCR 或抽取失败只给局部覆盖；只有解释失败且输入完整时才省略解释。
```

创建任务时，业务记录、冻结规则版本、检查点与发件箱意图落在同一数据库事务中。外部模型只看到经过出域网关的代名化文本，任何阶段失败都要保留已经完成的覆盖范围。

## DEP-01 部署与故障域

```mermaid
flowchart TB
    T["租客 / 顾问"]
    subgraph HOST["云主机：单节点"]
        subgraph COMPOSE["Docker Compose"]
            PROXY["caddy 反向代理<br/>TLS 1.3"]
            WEB["web<br/>SPA 构建产物"]
            API["api（FastAPI）<br/>含 outbox 投递器"]
            WRK["worker<br/>Celery 分段队列"]
            OCR["ocr<br/>独立进程，并发限 1"]
            EG["egress-gateway<br/>唯一外联"]
            PG[("postgres 16<br/>WAL 归档 15 min")]
            REDIS[("redis 7")]
            MINIO[("minio + 对象锁")]
            BK["backup<br/>WAL + 每小时对象增量"]
        end
    end
    LLM["LLM 供应商（外部域）<br/>境内与零留存须合同核验"]
    subgraph BACKUP["团队控制的境内私有备份域<br/>与运行主机独立故障域"]
        VAULT[("基础备份 + 连续 WAL + 对象版本<br/>删除台账 / 清单 / 密钥恢复权限")]
    end
    TSA["第三方时间戳<br/>正式接入预留"]
    SMS["短信 / 邮件网关"]
    CI["CI：pytest + 条款级回归 + 门禁"]
    T -->|"HTTPS"| PROXY
    PROXY --> WEB
    PROXY --> API
    API -->|"业务事务 / 读取已提交 outbox"| PG
    API -->|"发布异步任务引用"| REDIS
    API --> MINIO
    REDIS -->|"至少一次投递"| WRK
    WRK --> OCR
    WRK --> PG
    WRK --> MINIO
    WRK --> EG
    EG --> LLM
    EG -.->|"启用后仅发哈希"| TSA
    EG --> SMS
    BK --> PG
    BK --> MINIO
    BK -->|"加密备份 / 清单"| EG
    EG -->|"专用目的地策略"| BACKUP
    CI -.->|"交付镜像"| COMPOSE
```

出域网关统一连接外部服务，通知、LLM 和备份各用独立策略。备份目标与业务主机不共享故障域。试点期恢复目标为 RPO 1 h、RTO 不超过 4 h，需在整机空环境验证；R1.0 按 SRS 提升到可用性 99.5%、RPO 15 min、RTO 4 h。恢复时先核对共同水位和删除台账。备份费用单独核算，不占用 SRS 规定的模型调用月度 300 元预算。

## EGR-01 出域数据流

```mermaid
flowchart TD
    SRC["原件<br/>合同照片或 PDF（不超过 20 页）· 存证照片"]
    OCR["本地 OCR 与版式还原<br/>PP-StructureV3 私有服务器进程，无网络"]
    RED["PII 代名化<br/>Presidio + 中文 recognizer + 正则兜底<br/>per-case salt；映射表仅存本地加密库"]
    WL["字段、值类型、文本内容与目的地校验<br/>未知键默认拒绝；text 白名单不豁免 PII 检查<br/>识别失败或不确定即阻断"]
    ALLOW["允许：Egress Builder<br/>组装最小出域 payload"]
    BLK["阻断：写审计，自动创建 HandoverTask<br/>并告知租客"]
    LLM["LiteLLM 到境内供应商<br/>默认 DeepSeek V4.1 Flash，备选 qwen-plus<br/>零留存、不训练、境内须合同核验<br/>未核验只用合成样例或 mock"]
    BACK["结构化结果回填<br/>占位映射仅在本地还原<br/>代名化不宣称完全匿名"]
    DB[("案件库 / 对象存储<br/>原件与映射仅在私有处理域<br/>独立备份见 DEP-01")]
    LEDGER["出域台账 OutboundDataRecord<br/>字段名、计数、token，不记值；租客可见"]
    SRC -->|"原件"| OCR
    OCR -->|"文本 + 版式 + 逐页置信度"| RED
    RED -->|"代名化后候选字段"| WL
    WL -->|"通过"| ALLOW
    WL -->|"失败或越界字段"| BLK
    ALLOW -->|"最小 payload"| LLM
    LLM -->|"结构化结果"| BACK
    BACK -->|"回填结果与版本水印"| DB
    ALLOW -->|"出域成功"| LEDGER
    BLK -->|"出域阻断"| LEDGER
```

原件、证件、人脸、签名和原始聊天记录出域次数为 0，日志中的个人信息为 0。脱敏失败时任务被阻断并自动交接，不放行该次外发。内容检查失败即阻断，不能靠字段白名单放行。

## LOG-01 租房业务职责与交接

```mermaid
flowchart TB
    Tenant["租客"]
    Counsel["法律顾问"]
    UI["LeaseLine 案件入口<br/>进度、待办、责任人、下一步"]
    subgraph System["业务系统"]
        Case["案件与合同 · 同一案件 ID<br/>保存版本化输入、权限与当前状态"]
        Review["合同审查<br/>定位押金条款与风险依据"]
        Evidence["入住存证<br/>归档交割清单、照片并标明缺口"]
        Deposit["退租核算<br/>逐条核对房东主张、合同依据与证据"]
        Packet["争议材料<br/>汇总时间线、证据目录、草稿"]
        Handoff["人工交接<br/>持久建单、指派、复核和意见回填"]
    end
    Tenant -->|"合同、交割记录、房东主张"| UI
    UI -->|"读取案件状态 / 提交用户操作"| Case
    Case -->|"合同与冻结规则版本"| Review
    Case -->|"交割清单与照片"| Evidence
    Review -->|"押金条款定位与规则版本"| Deposit
    Evidence -->|"存证版本 / 明示缺口"| Deposit
    Deposit -->|"当前已确认核算版本（确认后执行）"| Packet
    Deposit -->|"命中任一阈值（授权内自动）"| Handoff
    Handoff <-->|"指派与脱敏快照 / 回填复核意见"| Counsel
```

争议材料在租客逐项确认后下载，之后由租客自行提交。人工交接可以由任一活动阶段触发，接单、撤回和超时独立于业务阶段，不阻断材料准备。
