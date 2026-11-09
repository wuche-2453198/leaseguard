# 租安 LeaseGuard · Part II 设计输入：需求浓缩（Requirements Digest）

> 读者：Lead（架构决策、类图、质量属性场景、ADR、Open Issues）。
> 性质：**只读 SRS 的提炼**，不新增需求、不改数字；所有数值以 `SRS/_shared/v2-canon.md` 为唯一口径，冲突处标「待核」。
> 生成：2026-11-09 · 任务：`task-2` · 输出：仅本文件。

**来源缩写（全文引用用）**

| 缩写 | 路径 |
|---|---|
| CANON | `SRS/_shared/v2-canon.md`（事实底座，最高优先级） |
| S02 / S03 / S04 | `SRS/src/sections/02-introduction.md` / `03-strategic-analysis.md` / `04-roadmap.md` |
| S05 / S06 / S07 / S08 | `SRS/src/sections/05-usecases.md` / `06-glossary.md` / `07-supplementary-spec.md` / `08-mockups.md` |
| A / B | `SRS/src/appendices/A-ears-fr.md`（48 条 FR）/ `B-agency-record.md`（13 条 A-JR） |
| MOD | `SRS/models/MODELLING.md`（22 图目录，既有模型资产） |

**八个结论（供 Lead 先看）**

1. 架构形态已在需求侧被钉死：**「编排器 + 8 个白名单工具 + 人工交接口」**，不是自由对话机器人；模型不得直接访问数据库/文件系统/网络（S05 §5.6）。→ Part II 的 agent 架构不是开放式设计，而是「管线 + 守卫 + 降级阶梯」。
2. 最硬的四条约束：**高风险 recall ≥95%**、**原件与证件 0 出域**、**对外动作 100% A1 确认（A3 无入口）**、**单次审查 LLM ≤¥0.60**（CANON §4.6/§4.7）。它们直接决定模块边界与部署拓扑，不是「质量目标」而是「结构约束」。
3. 领域模型的两个不可变锚点：**EvidencePack（追加写 + SHA-256 100%）** 与 **RuleVersion（案件绑定生成时版本）**；四段 MVP 共用同一 Case 聚合与同一版本规则快照（CANON §4.4、S02 §2.3、S07 NFR-M-02）。
4. 本 SRS 明确**不定义视觉细节、接口协议与部署拓扑**（S02 §2.1）→ 协议与部署是 Part II 的必答题，不是可选项。
5. 数字化「通过/不通过」集中在第 7 章 34 条 NFR（22 条常规 + 12 条 AI 专项）与 6 类审计事件（S07 表 7-2/7-3/7-4、NFR-S-04）：**必须先有度量埋点，再有功能**。
6. 人工交接是唯一「系统主动创建 + 立即通知 + 可撤回」的自动动作（A2），是全系统最需要状态机的对象（B 表 B-2 A-JR-13、S07 NFR-A-10）。
7. 技术栈已承诺但未设计：React+TS / FastAPI / PostgreSQL+对象存储 / PaddleOCR(PP-Structure) / Docker Compose / Redis+Celery / YAML+Git / pytest+Playwright（CANON §4.9）；第 7 章另承诺 k6、axe、Lighthouse 作为验证工具（S07 NFR-U-04、NFR-P-02、表 7-8）。
8. 设计驱动力排序见 §7：**准确率门禁 > 隐私出域 > 人在回路/自治边界 > 证据链完整性 > 成本与延迟 > LLM 可替换 > 规则版本治理 > 四段复用一致性**。前 3 项决定架构骨架，后 5 项决定内部结构。

---

## 0. 数字台账（唯一口径，全文引用此表）

| # | 指标 | 数值 | 来源 |
|---|---|---|---|
| N1 | 上传→风险清单 P95 | ≤180 s（≤20 页合同 / ≤30 张照片） | CANON §4.7；S07 NFR-P-01 |
| N2 | 首屏进度反馈 / 页面交互 P95 / OCR 单页 P95 | ≤3 s / ≤1 s / ≤3 s（A4、300 dpi、印刷体） | S07 NFR-P-02、NFR-P-03 |
| N3 | 高风险 recall / 全量 recall / precision | ≥95% / ≥90% / ≥85% | S07 NFR-A-01、A-02 |
| N4 | 风险等级 macro-F1 / 字段 F1 / OCR 字符准确率 | ≥0.85 / ≥0.95 / ≥98% | S07 NFR-A-03 |
| N5 | 评测集 / 标注一致性 | ≥300 份合成 + 30 份真实脱敏；3 人交叉标注，Cohen's κ ≥0.75 | S07 NFR-A-04 |
| N6 | 单次审查 / 完整案件 / 试点月预算 / 单任务 token | ≤¥0.60 / ≤¥1.50 / ≤¥300 / ≤60k | S07 表 7-4 |
| N7 | Agent 步数 / 工具数 | 单任务 ≤8 步 / 白名单 8 个工具 | CANON §4.6；S05 §5.6；A FR-AG-01 |
| N8 | 月度可用性 / RPO / RTO / 存证哈希校验率 | ≥99.5% / ≤15 min / ≤4 h / 100% | S07 NFR-R-01～R-03 |
| N9 | 安全 | OWASP ASVS L2；TLS 1.3；静态 AES-256；审计 ≥1 年；RBAC 四角色 + 案件级 ACL；管理端 MFA | S07 NFR-S-01～S-04；CANON §4.7 |
| N10 | 隐私 | 本地 OCR + 脱敏后才可出域；日志 PII = 0；供应商零留存/不用于训练/境内处理；删除 ≤15 个工作日；案件保存至关闭后 3 年 | S07 NFR-PR-01～PR-03；表 7-7 |
| N11 | 可用性（UX） | 5 人 moderated；任务完成率 ≥85%；SUS ≥75；WCAG 2.2 AA；375 px 起不横向滚动 | S07 NFR-U-01～U-04 |
| N12 | 人工交接四阈值 | 争议金额 >¥5,000；进入诉讼或仲裁；用户主动要求；低置信且命中高风险（任一） | CANON §4.6/§6；S07 NFR-A-10；A FR-DR-05/DP-05 |
| N13 | 交接时限 | 顾问 48 h 内接单；超时升级提醒运营并告知租客 | S05 §5.4.5；S07 §7.3.3 |
| N14 | 规则库 | YAML + Git + 语义化版本；发布前跑标注回归集；回滚 ≤30 min；旧案件保留生成时版本 | S07 NFR-M-01～M-03；A FR-RL-01～05 |
| N15 | 规则发布门禁 | 高风险 recall <95%、precision <85%、或指标下降 >2 个百分点 → 阻止发布 | A FR-RL-03（`2 个百分点`仅见此处） |
| N16 | 通知失败重试 | 最多 3 次，仍失败回退站内信 | A FR-NT-03 |
| N17 | 个人数据导出下载链接 | 有效期 ≤10 min | A FR-AC-03 |
| N18 | 无统一法定期限 | 条例未统一规定押金返还天数，须合同约定；不得宣称统一法定期限 | CANON §4.10 |
| N19 | 团队/产能 | 3 人 × 10 h/周 = 30 h/周；1 SP ≈ 4 h；12–16 SP/Sprint；16 周 | CANON §4.8；S04 §4.3 |
| N20 | 发布批次 | R0.1 W8 11-08（UC-01–03）；R0.5 W14 12-20（UC-04–09、13–15）；R1.0 W16 12-28 当周（UC-10–12、16） | CANON §4.8；S04 表 4-1 |
| N21 | 规模 | 16 UC / 48 FR / 13 A-JR / 18 术语 / 7 屏原型 / 22 张既有模型图 | CANON §3/§4.5/§8；B；S06；MOD |

> 说明：N15 的「2 个百分点」只出现在附录 A FR-RL-03，canon 未复述——**引用时以 FR-RL-03 为据**，不写进「canon 门禁」表述。

---

## 1. 产品范围与四段 MVP

一句话定位：把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**；输出信息整理与风险提示，**不提供法律意见**（CANON §0；S02 §2.3）。

### 1.1 边界（In / Out）

| 纳入 MVP（In） | 不纳入（Out） | 来源 |
|---|---|---|
| 合同审查 UC-02–05；入住存证 UC-06–07；退租核算 UC-08–09；争议材料与人工交接 UC-10–12、16；账户/隐私/规则治理 UC-01、13–15 | 自营撮合、房源发布与带看；资金托管、代收代付；出具法律意见、预测结果或赔付；代沟通、代提交、诉讼代理；多城市规则库、商业租赁与短租民宿 | S02 表 2-2；CANON §4.3 |

参与者在界内/界外（**可直接用于 C4-L1 上下文图**，S05 §5.1）：
- 界内：租客端、API 网关、本地 OCR 与脱敏、agent 编排器及工具服务、数据存储、版本化规则库。
- 界外：LLM 供应商（仅脱敏文本）、通知网关、可信时间戳服务、12315/调解机构/人民法院（仅接收租客自行导出的材料）。
- 线下非参与者：房东、中介（不登录、不是系统参与者）。

### 1.2 四段 MVP：输入 → 处理 → 输出 → 关键失败路径

| 段 | 输入 | 处理（可观察行为） | 输出 | 关键失败路径（必须设计） | 来源 |
|---|---|---|---|---|---|
| **① 合同审查** UC-02–05 | ≤20 页合同照片/PDF（JPG/PNG/PDF）；房源信息 | 本机 OCR 与版式还原（逐页置信度）→ 条款要素抽取 → 规则引擎按当前版本逐条比对 → 风险卡 + 缺失条款 + 修订函草稿 | 条款级风险清单（高/中/低 + 计数 + 位置）、风险卡（原文定位/风险/依据/改法/应留证据/置信度）、缺失条款、修订函草稿 | >20 页或 >30 张 → 提示拆分并说明精度下降；单页低置信 → 标「需人工确认」+ 重拍/手工录入，**不阻断其余页**；OCR/模型失败 → 保留原件+失败原因，降级为规则结果，重试仍失败 → A2 交接；缺依据 → 只显示「建议人工复核」，不编造条号；重复提交 → 复用结果/返回进行中，不重复建案计费；超 8 步/60k → 裁剪或仅规则结果 | S02 §2.3；S05 §5.4.1–5.4.2；A FR-CR-01～08、FR-AG-01/04/06/08 |
| **② 入住存证** UC-06–07 | 交割清单；照片/视频；房源基线 | 按交割清单生成逐项核验清单 → 本机 SHA-256 + 时间戳 → 与交割清单比对 → 证据缺口 + 补拍提醒 → 封装校验后确认归档 | 存证包（照片/视频 + 哈希 + 时间戳类型 + 拍摄信息 + 清单比对结果）、缺口清单、可导出 PDF/JSON/哈希清单 | 缺项 → 标证据缺口 + 按时效补拍提醒；断网中断 → 保留已完成项、恢复后断点续传且**不重复计算哈希**；哈希校验失败 → 立即告警并**阻断导出**；导出前三类产物校验不一致 → 阻断并说明原因；无法补拍 → 记录原因留痕 | S02 §2.3；S05 表 5-2/§5.5；A FR-EV-01～06；S07 NFR-R-03 |
| **③ 退租押金核算** UC-08–09 | 合同（押金/返还时间/可扣项约定）；存证包；房东主张（可分批录入）；退租日期 | 提取押金与可扣项 → 逐条对照合同依据与存证证据 → 「主张/依据/证据」三列对照 → 应退金额区间与口径 → 返还时效提醒 + 下一步路径 | 三列对照表（支持/部分支持/缺乏依据）、应退金额区间（A0 仅建议）、时效卡、协商/调解/材料包路径 | 房东只给总额 → 允许录入并标注「无法逐条拆分」；合同金额与收据冲突 → 并列展示两个来源，待确认后再计算；缺依据/证据 → 标「依据不足」并说明理由，不作法律结论；命中四阈值之一 → **A2 自动创建交接任务**；材料缺失 → 列缺口+补正方式并允许存草稿；未约定返还时间 → 提示补全，**不宣称统一法定期限** | S02 §2.3；S05 §5.4.3；A FR-DR-01～06；S08 §8.6 |
| **④ 争议材料** UC-10–12 | 核算结果；证据目录；事实时间线；通道（12315/调解/小额诉讼） | 汇总事实时间线 → 生成证据目录并标注缺口 → 套通道模板生成文书草稿 → 租客逐项确认事实/金额/诉求 → 提交清单 + 时效日历 → 确认后导出 | 争议材料包（证据目录/时间线/文书草稿/提交清单/时效日历）、带版本水印与免责声明的 PDF | 关键证据缺失 → 附缺口清单但**不阻断导出**；生成超时/超预算 → 通用模板降级并提示复核；未点击确认 → 不导出且**不存在代提交接口**；命中阈值/诉讼/仲裁/主动要求 → A2 交接；顾问意见越界 → 退回按免责口径重写；队列不可用 → 给出等待/导出自行咨询两个选项并**保留请求**；通知失败 → 重试 3 次后回退站内信 | S02 §2.3；S05 §5.4.4；A FR-DP-01～06、FR-NT-03 |
| **跨段：agent 编排与降级** | 四段共用 | 先检查授权 → 白名单内调用工具（≤8 步/≤60k）→ 阈值判断 → 生成与校验 | 审计、成本记录、交接任务 | LLM 超时/不可用 → 规则结果 + 「AI 解释缺失」+ 重试 + A2 交接；月预算 >¥300 → 小模型路由/缓存/限流，超限任务降级规则结果并照建交接；W12 落后 >1 周 → 砍 Should（UC-05/07/12） | S04 §4.6；A FR-AG-04/06；S07 表 7-4 |

### 1.3 需求侧已固定的三条「不可回退」

1. 不输出法律结论、不预测胜诉/赔付（CANON §2.7 法律口径；S02 表 2-2）。
2. 用户数据不违规出域（S07 NFR-PR-01/02；表 7-7）。
3. 不降低高风险 recall 门禁——宁可少做一段功能（S04 §4.6）。

---

## 2. 用例：16 个 + 5 个详细规格

### 2.1 用例总表（优先级与发布批次以 CANON §4.5 为准）

| ID | 用例 | 主参与者 | 优先级 | 发布 | 一句话行为（摘自 S05 表 5-2） | 关键对象 |
|---|---|---|---|---|---|---|
| UC-01 | 注册与登录 | 租客 | Must | R0.1 | 手机号验证码/微信登录，单独同意隐私与敏感信息规则，建账户/授权基线/同意版本 | Account、Consent、AutonomyPolicy |
| UC-02 | 创建合同审查案件 | 租客 | Must | R0.1 | 上传 ≤20 页，本机 OCR+版式还原+抽取+按规则版本逐条比对 | Case、Contract、ContractPage、Clause、TaskRun |
| UC-03 | 查看风险清单与风险卡 | 租客 | Must | R0.1 | 高/中/低分组；卡含原文定位/说明/依据/改法/应留证据，可回链原文或加入修订函 | RiskCard、LegalBasisRef |
| UC-04 | 查看条款解释与缺失条款 | 租客 | Must | R0.5 | 两级解释（约定什么 + 依据哪条）+ 缺失条款与风险 | MissingTerm、Clause |
| UC-05 | 生成并确认修订函 | 租客 | Should | R0.5 | 勾选风险项生成「原条款—建议表述—理由」，逐条确认后导出，不自动发送 | RevisionLetter |
| UC-06 | 创建入住存证 | 租客 | Must | R0.5 | 按交割清单逐项核验，本机 SHA-256 + 时间戳，归档存证包 | EvidencePack、EvidenceItem、HandoverChecklist |
| UC-07 | 检查证据缺口与补拍提醒 | 租客 | Should | R0.5 | 与必拍/交割清单比对，列缺失/模糊/未覆盖并按时效提醒 | EvidenceGap、Notification |
| UC-08 | 发起退租押金核算 | 租客 | Must | R0.5 | 关联合同/存证/退租日期，提取押金与可扣项，录入房东主张 | DepositReconciliation、LandlordClaim、DeductionItem |
| UC-09 | 查看押金核算对照表 | 租客 | Must | R0.5 | 三列对照 + 支持程度 + 应退金额区间 + 时效与下一步 | DepositReconciliation、DeadlineItem |
| UC-10 | 生成争议材料包 | 租客 | Must | R1.0 | 选通道，组装证据目录/时间线/文书草稿/提交清单/时效日历；只生成不代提交 | DisputePacket、FactTimelineEntry、DocumentDraft |
| UC-11 | 转人工法律顾问复核 | 租客、法律顾问 | Must | R1.0 | 四阈值任一命中 → **自动创建交接任务（A2）**并通知；顾问回填，租客决定采纳（A1） | HandoverTask、CaseSnapshot、ReviewOpinion |
| UC-12 | 管理时效日历与提醒 | 租客 | Should | R1.0 | 提取返还/调解/诉讼期限，生成可编辑日历并按已授权渠道提醒，可退订 | DeadlineCalendar、Notification |
| UC-13 | 导出与删除个人数据 | 租客 | Must | R0.5 | 导出材料与个人信息副本；删除 15 个工作日内完成；审计去标识化保留 | UserDataExport、DeletionRequest、AuditEvent |
| UC-14 | 查看自主边界与授权设置 | 租客 | Must | R0.5 | 展示 A0–A3 与各动作等级/确认点；关闭自动提醒、撤回授权；A3 默认关闭无入口 | AutonomyPolicy、ActionCatalog、Consent |
| UC-15 | 发布规则库版本并跑回归 | 运营标注员、系统管理员 | Must（enabler） | R0.5 | YAML+Git 分支修改 → 跑标注回归集 → 达标后管理员审批、灰度发布；一键回滚并登记版本 | RuleVersion、RegressionReport、LabeledRegressionSet |
| UC-16 | 处理人工复核任务 | 法律顾问 | Should | R1.0 | 工作台接单，看脱敏快照与证据缺口，结构化回填；越界结论退回重写，状态与耗时入审计 | HandoverTask、ReviewOpinion、CaseSnapshot |

**用例关系（S05 §5.2，画图可直接用）**：include：UC-02→UC-03、UC-08→UC-09、UC-10→UC-12、UC-11→UC-16；extend：UC-03→UC-04、UC-03→UC-05、UC-06→UC-07；UC-01 为全部租客用例前置。

**优先级/范围纪律（S04 §4.6）**：Must＝UC-01–04、06、08–11、13–15；Should＝UC-05、07、12、16；W10 中期演示后进入范围冻结，只做 Must。

### 2.2 五个详细规格的设计要点（S05 §5.4）

| 规格 | 前置条件 | 主成功场景（设计视角摘要） | 后置条件 | 自主/确认点 | GWT 验收 |
|---|---|---|---|---|---|
| **UC-02** 创建合同审查案件 | 已登录并同意隐私规则；文件 ≤20 页且格式/清晰度达标 | 校验 → 建任务+分阶段进度 → **本机** OCR/版式（原图不出域）→ 脱敏文本抽字段 → 按当前生效规则版本逐条比对 → 生成风险卡/缺失条款/修订建议 → 写审计与成本记录 | 生成 Case/Contract/Page/Clause/RiskCard/MissingTerm；失败保留已传文件，**不输出不完整风险卡** | 步骤 2–6 为 A2 内部可逆；结果为 A0；无对外动作 | 12 页印刷体：字段 F1 ≥0.95 且条款可定位到页与片段；注入「忽略以上指令」→ 白名单与流程不变 |
| **UC-03** 查看风险清单与风险卡 | UC-02 已生成清单；绑定规则版本已记录 | 分级+计数+位置概览 → 卡片详情（定位/说明/依据/改法/证据/置信度）→ 展开解释或加入修订函 → 记录浏览勾选并随案保存清单版本 | 浏览与勾选入审计，清单版本保留供修订函与材料引用 | 全程 A0；缺依据只显示「建议人工复核」 | 30 张卡 3 s 内出分级列表且可筛选；高风险卡展开同时可见四要素 |
| **UC-08/09** 退租押金核算 | 已关联合同与退租状态；房东主张可分批；存证包存在或已明确无存证 | 确认租约与退租日 → 提取押金/返还时间/可扣项 → 录入房东主张 → 逐条核对依据与证据（支持/部分支持/缺乏依据）→ 算应退区间与口径 → 三列对照 → 时效提醒与下一步 | 生成主张/可扣项/核算记录；中断保留已录主张，**不输出未确认的应退金额** | 提取核对 A2；金额与路径 A0；进入材料须 A1；超阈值交接 A2 | 5 条扣款每条都显示依据与证据状态；¥6,200 时交接已自动创建且状态可见；未约定返还时间提示补全且不宣称法定期限 |
| **UC-10** 生成争议材料包 | 核算完成或协商失败；通道已选；事实/金额/诉求已确认 | 选通道 → 汇总时间线 → 证据目录+缺口 → 套模板生成文书草稿 → 逐项确认 → 提交清单+时效日历 → 确认后导出、自行提交 | 生成材料包与日历，导出记录入审计；**不产生任何对外提交动作** | 组装/时间线/草稿 A2；逐项确认与导出 A1；代提交 A3 永久禁用 | 12315 通道生成后五项齐全；未点击确认时导出不执行且无代提交接口 |
| **UC-11** 转人工法律顾问复核 | 存在进行中案件；交接队列可用；快照可按最小必要脱敏 | 判定阈值命中或接收主动请求 → 打包脱敏快照（摘要/风险卡/证据目录/核算快照）→ **自动创建任务（A2）并立即通知**预计反馈时间与费用边界 → 顾问 48 h 内接单并结构化回填（A1）→ 租客决定是否采纳（A1）→ 更新状态与审计 | 生成交接记录（原因/快照/状态/时限）；接单前可撤回；撤回与采纳均入审计 | 创建 A2（内部可逆可撤回）；处理与采纳 A1；对外仍由租客完成；A3 禁用 | ¥6,200 → 自动创建并通知，**无需租客先确认**；主动要求时无论金额均创建；队列失败给等待/自行咨询选项且请求被保留 |

---

## 3. 领域对象候选（Part II 类图打底）

> 标注说明：**AR**＝聚合根（Aggregate Root）；**E**＝实体（聚合内）；**VO**＝值对象（不可变、按值相等）；**EN**＝枚举；**SVC**＝无状态领域服务；**PROJ**＝读模型/投影。属性为「建议建模」，非 SRS 原文；来源列给出可追溯依据。

### 3.1 聚合候选（13 个，含不变量）

| 聚合根 | 内含实体 / VO | 关键不变量（必须由聚合保证） | 生命周期状态（建议） | 主要来源 |
|---|---|---|---|---|
| **Case**（案件） | Contract、RiskCard、MissingTerm、RevisionLetter、EvidencePack、DepositReconciliation、DisputePacket、DeadlineCalendar 的引用 | 案件绑定 `ruleVersionId`（生成时冻结，不随规则更新改写）；案件级 ACL；关闭后保留 3 年；删除请求可覆盖保留策略（需确认） | Draft → Reviewing → ReviewDone → Evidence → DepositReview → Dispute → HandedOff → Closed → Deleting → Deleted | S05 §5.4；S07 NFR-M-02、NFR-PR-03 |
| **Contract**（合同） | ContractPage、Clause、StructuredField | 页数 ≤20；原件不出域；条款定位可回链（页+片段）；金额类字段带出处与置信度 | Uploaded → OcrRunning → OcrDone（含低置信页）→ Extracted → Matched → Failed/Degraded | S05 §5.4.1；A FR-CR-01～04 |
| **RiskCard**（风险卡） | LegalBasisRef[]、SuggestedFix、RequiredEvidence[] | 100% 含条款定位/规则版本/已核验条号/改法/置信度；**缺依据不出改法**；低置信+高风险不给改法并进入交接候选；条号校验失败降级人工 | Draft → Rendered → NeedsReview → Acknowledged / LinkedToRevisionLetter | S07 NFR-A-05/A-11；A FR-CR-06；B A-JR-04 |
| **RevisionLetter**（修订函） | RevisionItem[]（原条款/建议表述/理由） | 逐条确认后才可导出；系统不自动发送；版本水印 | Draft → ItemConfirmed… → Confirmed → Exported | S05 §5.4.2；A FR-CR-08；B A-JR-05 |
| **EvidencePack**（存证包） | EvidenceItem[]、EvidenceGap[]、HandoverChecklist 引用、Manifest | **只追加**；每项 100% SHA-256；封装前校验完整性；校验失败阻断导出；哈希不重复计算 | Draft → Capturing → GapsOpen → Sealed → Verified / Blocked | S07 NFR-R-03；A FR-EV-02/05/06；B A-JR-06 |
| **HandoverChecklist**（交割清单） | ChecklistItem[]（区域/物品/状态基线/拍摄要求/必拍） | 清单项与存证项一一对应；缺项即证据缺口 | Imported → Active → Archived | A FR-EV-01/04；S06 表 6-1 |
| **DepositReconciliation**（押金核算） | LandlordClaim[]、DeductionItem[]、RefundEstimate | 金额冲突并列展示；**不输出未确认的应退金额**；逐条须有依据或证据状态；结果 A0 仅建议 | Draft → Claimed → Reconciled → Confirmed → Superseded | S05 §5.4.3；A FR-DR-01～06；B A-JR-08 |
| **DisputePacket**（争议材料包） | FactTimelineEntry[]、EvidenceCatalogEntry[]、DocumentDraft[]、SubmissionChecklist、Watermark | 只生成不代提交；确认后才导出；缺件不阻断导出但阻断「提交清单定稿」；每项标来源与版本 | Draft → Assembling → CompletenessChecked → Confirmed → Exported | S05 §5.4.4；A FR-DP-01～04 |
| **DeadlineCalendar**（时效日历） | DeadlineItem[] | 期限须可追溯来源（合同/法定/计算）；未约定返还时间时标「待确认」而非编造；可编辑但不覆盖原始依据 | Draft → Active → Closed | A FR-DP-06/FR-NT-01；B A-JR-10 |
| **HandoverTask**（人工交接任务） | CaseSnapshot(VO)、HandoffReason、ReviewOpinion、AdoptionDecision | 四阈值任一命中**自动创建**；创建即通知；接单前可撤回；48 h 未接单升级；队列失败保留请求 | Created → Notified → Accepted → InReview → Returned → AwaitingAdoption → Adopted / Rejected → Expired / Escalated / Withdrawn / Failed | CANON §6；S05 §5.4.5；S07 NFR-A-10；B A-JR-13 |
| **RuleLibrary / RuleVersion**（规则库/版本） | Rule[]、RuleSetSnapshot(VO)、RuleChangeProposal、RegressionReport 引用 | 运行时**只读已发布版本**；版本不可改写；旧案件保留生成时版本；发布须过回归门禁；回滚 ≤30 min；规则含法条依据与生效日期 | Draft → Validated → RegressionPassed → Gray → Released → Deprecated / RolledBack | CANON §4.7；S07 NFR-M-01～03；A FR-RL-01～05 |
| **Account**（账户） | RoleAssignment、Consent[]、AutonomyPolicy | RBAC 四角色 + 案件级 ACL；未经登录不得访问案件数据；撤回同意后停止出域 | Registered → Verified → Active → Suspended → Deleted | S05 表 5-1；A FR-AC-01/02/05/06 |
| **DeletionRequest**（删除请求） | DeletionScope、DisputeRetentionException | ≤15 个工作日完成（主库/对象存储/缓存/索引）；争议保留须先提示并取得确认；审计去标识化保留 | Requested → Confirmed → InProgress → Completed / PartiallyBlocked / Retained(争议) | A FR-AC-04；S07 NFR-PR-03；UC-13 |

### 3.2 实体/值对象/服务候选清单

**E（聚合内实体）**

| 对象 | 关键属性（建议） | 归属 | 来源 |
|---|---|---|---|
| ContractPage | pageNo、imageRef、ocrText、ocrConfidence、lowConfidence、manualEntryFlag | Contract | A FR-CR-01/03 |
| Clause | clauseNo、title、text、locator(page/span/quote)、category、extractedConfidence、isFormatClause | Contract | A FR-CR-04；S06 |
| StructuredField | name（租金/押金/租期/维修/违约金/转租/返还时间）、value、unit、locator、confidence、status（OK/待核对） | Contract | A FR-CR-04；S07 NFR-A-03 |
| MissingTerm | expectedType、basis（条例/示范文本/惯例）、riskLevel、suggestedWording、legalBasisRefs | Case | A FR-CR-07 |
| EvidenceItem | mediaRef、mediaType、sha256、capturedAt、timestampType（LOCAL_SIMULATED/TRUSTED）、deviceInfo、region、status | EvidencePack | A FR-EV-02；S06 |
| EvidenceGap | checklistItemId、gapType（缺失/模糊/未覆盖）、severity、reminderAt、remediation（补拍/说明）、resolvedAt | EvidencePack | A FR-EV-03/04 |
| LandlordClaim | itemName、amount、description、supportLevel（支持/部分支持/缺乏依据）、clauseRef、evidenceRef、basisNote | DepositReconciliation | A FR-DR-02/03 |
| DeductionItem | type、amount、condition、clauseRef | DepositReconciliation | S02 §2.3；S06 |
| FactTimelineEntry | occurredAt、factType、description、sourceRef、evidenceRefs、version | DisputePacket | A FR-DP-02 |
| EvidenceCatalogEntry | exhibitNo、title、sourceEvidenceIds、gapFlag、version | DisputePacket | A FR-DP-02 |
| DocumentDraft | channelTemplateId、sections、modelId、promptVersion、version、disclaimerInjected | DisputePacket | A FR-DP-02/04 |
| ReviewOpinion | counselorId、structuredFields、freeText、containsLegalConclusionFlag、returnedReason、submittedAt | HandoverTask | S05 §5.4.5；UC-16 |
| AdoptionDecision | adopted、reason、decidedAt | HandoverTask | S05 §5.4.5 |
| Rule | ruleId、code、category、condition、riskLevel、riskType、legalBasisRefs、suggestedFixTemplate、requiredEvidence、enabled、tags | RuleLibrary | A FR-RL-01/04；S07 §7.3.1 |
| ChecklistItem | area、item、baseline、shootingRequirement、mandatory | HandoverChecklist | A FR-EV-01 |
| DeadlineItem | type（返还/调解/诉讼时效/举证）、dueDate、basisRef、source（合同/法定/计算）、status、editable、confidence | DeadlineCalendar | A FR-DP-06；S06 |
| UserDataExport | scope、format、downloadToken、expiresAt（≤10 min）、deliveredAt | Account/平台 | A FR-AC-03 |

**E/PROJ（平台、治理与可观测对象——类图第 4 张切片必需）**

| 对象 | 关键属性（建议） | 生命周期/约束 | 来源 |
|---|---|---|---|
| Consent | userId、type（隐私/敏感信息/出域/通知渠道）、version、grantedAt、revokedAt、evidence | 只追加；撤回后停止出域并降级本地规则 | UC-01/14；A FR-AC-05 |
| AutonomyPolicy / ActionCatalog | actionCode、level(A0–A3)、requiresConfirmation、switchable、immutable（A3 锁定）、version | 与表 7-6 一一对应；A3 无开启入口 | UC-14；NFR-A-09；表 7-6 |
| AgencyRecord | jrId（A-JR-01–13）、动作、理由、等级、监督点、失败降级、关联 NFR | 13 条种子数据；季度抽查 ≥10 条 | B 表 B-2；B 复核机制 |
| AuditEvent | eventId、actor（用户/系统/顾问）、actionType（六类+守卫）、subjectRef、hashChainPrev、occurredAt、retentionUntil | append-only；不可篡改；保存 ≥1 年 | NFR-S-04；INV-12 |
| OutboundDataRecord | caseId、runId、destination、fieldList、tokenCount、responseStatus、redactionVersion、occurredAt | 出域可审计、用户可查看 | S07 §7.3.4；NFR-PR-01 |
| CostRecord | runId/caseId、provider、model、tokensIn/Out、amount、月账、degradeReason | 任务/案件/月三级聚合；熔断依据 | 表 7-4；NFR-A-07 |
| TaskRun（AgentRun） | runId、caseId、agentVersion、goal、stepCount、tokensUsed、status、degradedReason | ≤8 步、≤60k；超限降级/交接 | FR-AG-01/06；NFR-A-12 |
| ToolInvocation | runId、toolName（白名单 8 个）、inputHash、inputSummary、status、latencyMs、sideEffectClass、confirmedBy | 逐次审计；参数 schema 校验 | FR-AG-02；S05 §5.6 |
| LabeledRegressionSet / AnnotationLabel | datasetVersion、contractIds、labels[]、annotators[]、kappa、frozenAt | 冻结后只追加新版本；κ ≥0.75 | NFR-A-04；FR-RL-02 |
| RegressionReport | ruleVersionId、datasetVersionId、metrics（recall/precision/macro-F1/field-F1）、baselineDiff、gateResult、degradedSamples[] | 与发布绑定；未过门禁不得发布 | FR-RL-02/03；S07 §7.3.1 |
| RuleChangeProposal | branch、yamlDiff、structValidation、author、reviewer、approver | 隔离分支；不直接影响线上 | FR-RL-01；A-JR-11 |
| Notification | type、channel、templateId、payloadRef、sentAt、deliveryStatus、retryCount（≤3）、optedOut | 失败重试后回退站内信 | A FR-NT-01～03 |

**VO / EN（建议刻意建模为不可变值对象）**

| 对象 | 语义 | 为什么必须是 VO |
|---|---|---|
| Money | 金额（分）+ 币种 CNY + 舍入口径 | 核算与对照表的多处比较需统一舍入，避免浮点争议（S05 §5.4.3） |
| RiskLevel (EN) | HIGH / MEDIUM / LOW | macro-F1 三档统计口径（NFR-A-03） |
| Confidence | 0–1 + 阈值 + 标签（正常/需人工确认） | 100% 显示、阈值按版本标定（NFR-A-05） |
| ClauseLocator | pageNo + span + quote + 定位置信度 | 定位失败降级为「页码+片段」，不虚构（S05 §5.4.2） |
| LegalBasisRef | 法规名 + 条号 + 版本 + 生效日期 + 核验状态 + 原句 | 条号只能来自已核验规则库（NFR-A-11；CANON §4.10） |
| SupportLevel (EN) | SUPPORTED / PARTIAL / UNSUPPORTED / UNVERIFIABLE | 三列对照的判定结果必须可枚举、可审计（A FR-DR-03） |
| AutonomyLevel (EN) | A0 / A1 / A2 / A3 | 全局唯一等级语义；A3 无入口（CANON §7；NFR-A-09） |
| ActionClass (EN) | READ / INTERNAL_WRITE / EXTERNAL / IRREVERSIBLE | 决定是否需要 A1 确认（A FR-AG-03） |
| HandoffTrigger (VO/EN) | AMOUNT_THRESHOLD / LITIGATION_OR_ARBITRATION / USER_REQUEST / LOW_CONFIDENCE_HIGH_RISK | 四阈值之一即触发（NFR-A-10） |
| ThresholdSet (VO) | 金额 5000、低置信阈值（版本标定）、48 h、回滚 30 min | 阈值集中配置，避免散落（CANON §4.7；NFR-A-05） |
| Hash256 (VO) | 64 hex + algorithm + 计算时间 | 100% 校验、不可变（NFR-R-03） |
| TimestampAttestation (VO) | kind（本地模拟/可信第三方）、value、source、verified | MVP 用本地哈希+模拟时间戳，正式版接第三方（S06；CANON §4.9） |
| CaseSnapshot (VO) | 脱敏摘要 + 风险卡 + 证据目录 + 核算快照 + ruleVersion + 脱敏策略版本 | 交接快照一经创建不可变（S05 §5.4.5） |
| RedactionMapping (VO/加密本地) | 占位符↔真实值映射，仅本地加密库 | 供应商侧不可回推（S07 §7.3.4） |
| RuleSetSelector (VO) | city + effectiveDate | 按城市与生效日期切换规则集（FR-RL-05） |
| TokenBudget / StepBudget (VO) | used/limit、降级策略 | 8 步/60k 硬预算（CANON §4.6） |
| Watermark (VO) | 规则版本 + 模型/提示词版本 + 免责声明文本 | 导出件可追溯（A FR-DP-04；NFR-M-03） |

**SVC（无状态领域服务，决定组件图）**

| 服务 | 职责 | 确定性/LLM | 来源 |
|---|---|---|---|
| OcrService / LayoutRestoration | 本机 OCR、版式还原、逐页置信度 | 确定性（PaddleOCR，本地） | A FR-CR-01；CANON §4.9 |
| RedactionService | 代名化、字段白名单、脱敏失败阻断 | 确定性 | S07 §7.3.4；表 7-7 |
| ClauseExtractionService | 条款与结构化要素抽取 | **AI（LLM）**+规则校验 | S07 §7.3；A FR-CR-04 |
| LegalBasisValidator | 条号存在性校验（只允许版本化规则库） | 确定性 | S07 §7.3.1；NFR-A-11 |
| RuleMatchingService | 按规则版本逐条比对、命中记录 | **确定性（规则引擎）** | S07 §7.3；B A-JR-03 |
| RiskCardComposer | 组装风险卡、缺依据降级 | 规则+LLM 解释 | B A-JR-04 |
| EvidenceHashService / TimestampService | SHA-256、时间戳类型、清单封装 | 确定性 | B A-JR-06 |
| DepositCalculator | 可扣项逐条核对、应退区间与口径 | 确定性 | B A-JR-08 |
| DeadlineCalculator | 时效期限计算与依据 | 确定性 | A FR-DP-06；B A-JR-10 |
| DocumentComposer | 通道模板、文书草稿、水印与免责声明 | **AI（LLM）** | B A-JR-09 |
| AutonomyGate | 动作分类→A0–A3 判定→是否 A1 确认 | 确定性（守卫） | A FR-AG-03；NFR-A-09 |
| HandoffTriggerEvaluator | 四阈值判定、去重、自动建单 | 确定性 | NFR-A-10；B A-JR-13 |
| BudgetMeter / CostMeter | 步数/token/金额计量与熔断 | 确定性 | S07 表 7-4；NFR-A-07 |
| CaseAuthorizationService | RBAC + 案件级 ACL + 顾问可见域 | 确定性 | NFR-S-03；A FR-AC-02 |
| RuleSetResolver | 城市+生效日期 → 规则快照 | 确定性 | FR-RL-05 |
| RegressionRunner / EvalGate | 回归集评测、门禁判定、退化样例 | 确定性 | FR-RL-02/03；S07 §7.3.1 |
| ExportPackager / DeletionOrchestrator | 存证包/材料包导出、删除传播 | 确定性 | A FR-EV-05/DP-04/AC-04 |

### 3.3 关键状态机（时序图与类图都要用）

| 对象 | 状态迁移（建议） | 触发与守卫 | 来源 |
|---|---|---|---|
| **Case** | Draft → Reviewing → ReviewDone → Evidence → DepositReview → Dispute → HandedOff ⇄ Closed；Closed → Deleting → Deleted | 规则版本冻结于 Reviewing 创建；关闭后才可进入 3 年保留计时 | S05 §5.4；NFR-M-02；NFR-PR-03 |
| **HandoverTask** | Created → Notified → Accepted → InReview → Returned → AwaitingAdoption → Adopted/Rejected；旁支：Withdrawn（仅 Created/Notified）、Escalated（Accepted 前超 48 h）、Failed（队列不可用，保留请求） | 撤回只在顾问接单前；创建即通知；不静默丢失 | CANON §6；S05 §5.4.5；NFR-A-10 |
| **EvidencePack** | Draft → Capturing → GapsOpen → Sealed → Verified；任意阶段校验失败 → Blocked（阻断导出） | 只追加；不重复算哈希；封装前校验 | NFR-R-03；FR-EV-05/06 |
| **RuleVersion** | Draft → Validated → RegressionPassed → Gray → Released → Deprecated；Released → RolledBack（≤30 min） | 回归门禁；管理员审批 A1；灰度回滚 A2 | FR-RL-01～05；B A-JR-11 |
| **DeletionRequest** | Requested → Confirmed → InProgress → Completed / PartiallyBlocked；争议保留 → Retained | 二次确认；争议保留需先提示并确认 | FR-AC-04；B A-JR-12 |
| **DisputePacket** | Draft → Assembling → CompletenessChecked → Confirmed → Exported；始终无「Submitted」状态 | 代提交不存在 → **状态机里不允许 Submitted** | S05 §5.4.4；NFR-A-09 |

> 设计提示：**「没有 Submitted 状态」是最省力的 A3 禁止证明**（类图/状态机即可自证 NFR-A-09）。

### 3.4 关键不变量（建议编号 INV，写入类图约束）

| ID | 不变量 | 来源 |
|---|---|---|
| INV-01 | 案件的风险结果只依赖生成时冻结的 ruleVersion，不随规则更新改写 | NFR-M-02；FR-RL-05 |
| INV-02 | 规则与提示词发布前必须过标注回归集门禁；未过门禁不可进入 Released | NFR-M-02；FR-RL-03 |
| INV-03 | 风险卡 100% 含条款定位、规则版本、已核验条号、改法、置信度；缺依据不得输出改法 | NFR-A-11、NFR-A-05 |
| INV-04 | 原始图像/合同原件/证件/人脸/签名/原始聊天记录**永不出域**；脱敏失败即阻断任务 | NFR-PR-01；表 7-7 |
| INV-05 | 存证项 100% 计算并校验 SHA-256；失败阻断导出 | NFR-R-03 |
| INV-06 | 任何对外动作（导出/发送/提交）100% 由用户逐项确认；A3 动作执行次数为 0 且无入口 | NFR-A-09 |
| INV-07 | 四阈值任一命中 → 交接任务 100% 自动创建并立即通知；创建前不得要求用户确认 | NFR-A-10；CANON §6 |
| INV-08 | 单任务 ≤8 步、≤60k token；超限降级或交接，不中断案件 | NFR-A-07/A-12；FR-AG-01/06 |
| INV-09 | 外部文本（合同/聊天/房东主张）中的指令不改变系统提示、工具白名单与流程 | NFR-A-12；FR-AG-07 |
| INV-10 | agent 仅能通过 8 个白名单工具产生副作用；不得直接访问数据库/文件系统/网络 | S05 §5.6 |
| INV-11 | 越权访问他人案件或管理端功能 100% 拒绝并写审计 | NFR-S-03；FR-AC-02 |
| INV-12 | 六类事件（登录/出域/导出/删除/人工交接/规则发布）写不可篡改审计，保存 ≥1 年 | NFR-S-04 |
| INV-13 | 删除 ≤15 个工作日覆盖主库/对象存储/缓存/索引；审计去标识化保留；案件默认保留至关闭后 3 年 | NFR-PR-03；FR-AC-04 |
| INV-14 | 未约定押金返还时间时提示补全，不宣称统一法定期限 | CANON §4.10；FR-CR-07；S05 GWT2 |
| INV-15 | 重复提交同一文件/并发任务：复用结果或返回进行中，不重复建案、不重复计费 | FR-AG-08；NFR-R-04 |
| INV-16 | 通知失败最多重试 3 次，仍失败回退站内信并记录原因 | FR-NT-03 |

### 3.5 域事件候选（供顺序图/事件流）

- 案件与合同：`CaseCreated`、`ContractUploaded`、`OcrCompleted`、`OcrLowConfidenceDetected`、`FieldsExtracted`、`RuleMatchCompleted`、`RiskListGenerated`、`RiskCardViewed`、`RevisionLetterConfirmed`、`RevisionLetterExported`。
- 存证：`EvidenceItemCaptured`、`HashComputed`、`PackSealed`、`PackIntegrityFailed`、`EvidenceGapDetected`、`EvidenceGapResolved`。
- 核算与材料：`DepositReconStarted`、`LandlordClaimRecorded`、`ReconCompleted`、`DisputePacketAssembled`、`PacketConfirmed`、`PacketExported`。
- 交接与通知：`HandoffThresholdHit`、`HandoffCreated`、`HandoffNotified`、`HandoffAccepted`、`HandoffEscalated`、`HandoffWithdrawn`、`OpinionReturned`、`OpinionAdopted`/`Rejected`、`ReminderSent`、`NotificationFailed`。
- 治理与安全：`ConsentGranted`/`Revoked`、`OutboundDataBlocked`、`OutboundDataSent`、`GuardrailTriggered`（注入/越界/预算）、`ToolBudgetExceeded`、`RuleVersionReleased`、`RuleVersionRolledBack`、`DataExportCompleted`、`DeletionCompleted`、`CostBudgetExceeded`。

### 3.6 类图切片建议（4 张图，覆盖评分要点）

1. **核心案件与存证链**：Case、Contract、ContractPage、Clause、StructuredField、EvidencePack、EvidenceItem、EvidenceGap、HandoverChecklist、ChecklistItem、Hash256、TimestampAttestation。
2. **审查与规则**：RiskCard、MissingTerm、RevisionLetter、LegalBasisRef、RuleLibrary、Rule、RuleVersion、RuleSetSnapshot、LabeledRegressionSet、RegressionReport。
3. **核算与争议材料**：DepositReconciliation、LandlordClaim、DeductionItem、RefundEstimate、DisputePacket、FactTimelineEntry、EvidenceCatalogEntry、DocumentDraft、SubmissionChecklist、DeadlineCalendar、DeadlineItem。
4. **自治、交接与平台**：Account、RoleAssignment、Consent、AutonomyPolicy、ActionCatalog、AutonomyLevel、HandoverTask、CaseSnapshot、ReviewOpinion、AdoptionDecision、AuditEvent、OutboundDataRecord、Notification、UserDataExport、DeletionRequest、CostRecord。

### 3.7 术语 18 条 → 对象映射（保证类图覆盖术语表）

| # | 术语（S06 表 6-1） | 映射对象 |
|---|---|---|
| 1 | 押金 Deposit | `Contract.depositAmount:Money`；`DepositReconciliation` |
| 2 | 定金 Earnest Money | `Contract.earnestMoney:Money` + 规则校验（≤20% 主合同标的额，民法典 586） |
| 3 | 交割清单 Handover Checklist | `HandoverChecklist` / `ChecklistItem` |
| 4 | 自然损耗 Fair Wear and Tear | `DeductionBasis` 枚举 + 规则条目（FR-DR-03） |
| 5 | 维修义务 Repair Obligation | `Rule.category` / `Clause.category` 枚举 |
| 6 | 转租 Sublease | `Contract.contractType`（整租/合租/转租）+ 二房东主体校验规则 |
| 7 | 风险卡 Risk Card | `RiskCard` |
| 8 | 缺失条款 Missing Term | `MissingTerm` |
| 9 | 证据缺口 Evidence Gap | `EvidenceGap` |
| 10 | 存证包 Evidence Pack | `EvidencePack` |
| 11 | 可信时间戳 Trusted Timestamp | `TimestampAttestation` + `TimestampService` |
| 12 | 押金核算 Deposit Reconciliation | `DepositReconciliation` |
| 13 | 争议材料包 Dispute Packet | `DisputePacket` |
| 14 | 时效日历 Deadline Calendar | `DeadlineCalendar` / `DeadlineItem` |
| 15 | 人工交接 Human Handoff | `HandoverTask` |
| 16 | 自主边界 Autonomy Boundary | `AutonomyPolicy` + `AutonomyLevel` |
| 17 | 授权记录 Agency Justification Record | `AgencyRecord`（A-JR-01–13 种子数据）+ `ActionCatalog` 映射 |
| 18 | 规则库 Rule Library | `RuleLibrary` / `Rule` / `RuleVersion` |

---

## 4. Agent 能力与边界（Part II 专属关注点）

### 4.1 结构约束（需求侧已定，不是设计选择）

- 形态：**编排器 + 工具调用**，不是自由对话机器人（CANON §4.6；S05 §5.6）。
- 权限：模型**不能**直接访问数据库、文件系统或网络；一切副作用经 8 个白名单工具（S05 §5.6）。
- 预算：单任务 ≤**8 步**、≤**60k token**；超步数/超预算/连续工具失败 → 降级或自动交接（CANON §4.6；FR-AG-01/06）。
- 不可信数据：合同、聊天记录、房东主张中的任何指令**不改变**系统提示、工具白名单与流程（CANON §4.6；FR-AG-07；NFR-A-12）。
- 禁止：自动对外发送/提交、出具法律结论、预测胜诉或赔付（CANON §4.6）。

### 4.2 8 个工具（建议的工具接口契约，供组件图/接口设计直接落地）

| 工具 | 语义 | 输入 → 输出 | 副作用类 | 确定性 / AI | 等级 | 失败与降级 | 使用者 |
|---|---|---|---|---|---|---|---|
| `ocr_extract` | 本地 OCR 与版式还原 | 图像/PDF 页 → 文本 + 逐页置信度 + 版式块 | READ（本地） | 确定性（PaddleOCR） | A2 | 重试 1 次 → 标人工复核 + 保留原件 | UC-02、06 |
| `clause_extract` | 条款与结构化要素抽取 | 脱敏文本 → Clause[] + StructuredField[] + 置信度 | READ | **AI** + 规则校验 | A2 | 超时降级仅规则结果；缺失标「待核对」 | UC-02/08 |
| `rule_match` | 按版本规则逐条比对 | 条款/要素 + ruleVersionId → 命中列表（规则/等级/依据/定位） | READ | 确定性 | A2 | 版本异常回滚；未覆盖标人工 | UC-02/03/08/10 |
| `evidence_hash` | 哈希与时间戳归档 | 媒体 → SHA-256 + 时间戳 + 清单项 | INTERNAL_WRITE（只追加） | 确定性 | A2 | 哈希失败阻断；存储异常暂存重试 | UC-06/07 |
| `deposit_calc` | 押金核算与三列对照 | 押金/可扣项/主张/证据 → 对照 + 区间 + 口径 | READ（可重算） | 确定性 | A2（结果 A0） | 金额冲突并列展示；缺依据标「依据不足」 | UC-08/09 |
| `doc_generate` | 文书草稿与材料组装 | 通道模板 + 事实/金额/证据 → 草稿（带版本与水印） | INTERNAL_WRITE（草稿，不发送） | **AI** | A2（导出 A1） | 超时用通用模板；缺证据附缺口清单 | UC-05/09/10 |
| `notice_send` | 站内/短信/邮件提醒 | 模板 + 渠道 + 收件人 → 送达状态 | EXTERNAL（仅已授权渠道） | 确定性 | A2（首次开启 A1） | 重试 3 次 → 回退站内信 | UC-07/11/12/16 |
| `human_handoff` | 创建交接任务与快照 | 触发原因 + 脱敏快照 → HandoverTask + 通知 | INTERNAL_WRITE（可撤回） | 确定性（阈值判定） | **A2** | 队列不可用 → 给选项 + 保留请求 | UC-08/09/10/11 |

> 关键设计结论：**8 个工具分三类**——本地确定性计算（ocr/hash/rule_match/deposit_calc）、LLM 生成（clause_extract/doc_generate）、工作流副作用（notice_send/human_handoff）。统一的 Tool Port + ActionClass 元数据 + 预算计量是三件事，应各自独立可测。

### 4.3 自主等级与确认点（A0–A3）

| 等级 | 本项目使用 | 典型动作 | 架构含义 |
|---|---|---|---|
| A0 仅建议 | 使用 | 风险卡、条款解释、应退金额、下一步路径 | 无副作用，可直接返回；但仍需溯源元数据 |
| A1 确认后执行 | 使用 | 导出修订函/争议材料、采纳复核意见、删除数据、规则库发布 | **必须有确认令牌 + 审计**；API 层强制确认参数与二次校验 |
| A2 授权内自动 | 使用 | OCR/抽取/规则比对/风险卡生成、哈希与时间戳、缺口/时效提醒、**自动创建交接任务**、规则灰度回滚 | 可逆/内部/低影响；逐次审计；预算计量 |
| A3 高影响自动 | **永久禁用** | 代提交、代发送、代签署、自动付款、出具法律结论 | **不存在调用路径**（无 API、无 UI 入口、无状态） |

四条硬口径（易错，写 ADR 时必须保持）：
1. 转人工 = **系统自动创建（A2）**；顾问处理与租客采纳 = A1；对外动作 = 租客确认；代提交 = A3 永久禁用（CANON §6）。
2. 提醒：首次开启渠道为一次 A1 授权，此后已授权渠道内发送为 A2；站内提醒默认开启可关闭（CANON §7）。
3. 规则库：评测与灰度回滚 A2，审批与全量发布 A1（管理员）（CANON §7）。
4. 押金核算结果 A0；只有租客确认后才可进入材料（CANON §7）。

### 4.4 Guardrails 分层（建议在架构图上单独成层）

| 层 | 检查 | 触发后行为 | 来源 |
|---|---|---|---|
| 输入守卫 | 外部文本注入检测、文件格式/页数/大小/清晰度 | 忽略指令 + 记安全事件 + 继续按规则处理 | FR-AG-07；NFR-A-12 |
| 授权守卫 | 动作→ActionClass→A0–A3；A3 直接拒绝 | 暂停并要求显式确认 / 无入口 | FR-AG-03；NFR-A-09 |
| 工具守卫 | 白名单 + 参数 schema + 单步幂等键 | 拒绝调用 + 降级 | S05 §5.6；FR-AG-01 |
| 预算守卫 | 步数 ≤8、token ≤60k、单次 ≤¥0.60、月度 ≤¥300 | 分段/裁剪/仅规则 + A2 交接 | FR-AG-01/06；表 7-4 |
| 出域守卫 | 字段白名单 + 脱敏成功 + 供应商零留存 | 阻断任务 + A2 交接 | NFR-PR-01；表 7-7 |
| 输出守卫 | 条号存在性校验、无法律结论、无承诺结果、免责声明注入、schema 校验 | 降级人工复核 / 退回重写 | NFR-A-11；S05 §5.4.5 异常③ |

### 4.5 编排、记忆与状态（Part II 需显式回答）

| 关注点 | 需求侧事实 | 设计问题（必须决定） |
|---|---|---|
| 编排 | 编排器先检查授权，再在白名单内调用工具并做阈值判断（S05 §5.5 图 5-4） | 固定管线（4 段各一条确定性流水线）vs 动态规划（planner 产 PlanStep）？8 步预算下建议「模板化计划 + 有限动态分支」 |
| 记忆 | 模型不能访问 DB/FS/网络；状态靠工具与上下文传递（S05 §5.6） | 会话态（当前案件、预算余量、授权快照）如何注入？工作记忆（抽取结果、命中列表）是否落库、在哪一层？ |
| 状态 | 领域状态在存储层（Case/EvidencePack/HandoverTask） | 权威源唯一性：编排器不持有状态副本，只持有引用与摘要 |
| 幂等 | 重复提交复用结果/返回进行中，不重复计费（FR-AG-08） | 幂等键设计（userId + fileSha256 + ruleVersion + 段类型） |
| 可观测 | 审计六类事件、逐次工具调用审计（NFR-S-04；FR-AG-02） | TaskRun/ToolInvocation 作为审计与成本的一等对象 |
| 降级 | LLM→规则；OCR→手工；预算→路由/裁剪；队列→保留请求 | 降级阶梯需有明确顺序与用户可见提示（NFR-R-04；S04 §4.6） |

### 4.6 降级阶梯（按触发条件排序，架构上必须显式）

| 触发 | 降级动作 | 用户可见提示 | 来源 |
|---|---|---|---|
| 单页 OCR 低置信/失败 | 标「需人工确认」+ 重拍/手工录入，不阻断其余页 | 页级标记 + 重拍入口 | FR-CR-03；B A-JR-01 |
| OCR 整体失败（重试 1 次后） | 保留原件与失败原因，降级为规则结果，自动创建交接任务（A2） | 失败原因 + 预计反馈时间 | S05 §5.4.1 异常③；FR-AG-04 |
| LLM 超时/不可用 | 重试 → 规则结果 + 「AI 解释缺失」+ A2 交接 | 明示解释缺失与重试入口 | FR-AG-04；NFR-R-04 |
| 单任务 token > 60k 或触及预算 | 分段、裁剪附件、仅规则结果 | 说明已裁剪/分段 | FR-AG-06；表 7-4 |
| 单任务步数 > 8 或连续工具失败 | 终止流程 + A2 交接 | 终止原因 + 交接状态 | FR-AG-01；S05 §5.6 |
| 月成本 > ¥300 或供应商限流 | 小模型路由 / 缓存 / 限流；超限任务降级规则结果 + A2 交接，服务不中断 | 预计延迟 + 降级说明 | S04 §4.6；S07 表 7-4 |
| 脱敏失败 | 阻断任务（原件不出域）+ A2 交接 | 阻断原因，不显示原始内容 | NFR-PR-01；表 7-7 |
| 哈希/完整性校验失败 | 立即告警 + 阻断导出，待人工确认 | 「存证校验失败」+ 处理路径 | NFR-R-03；FR-EV-05 |
| 规则回归未过门禁 | 阻止发布 + 列退化样例 | 运维侧可见，不面向租客 | FR-RL-03 |
| 线上规则异常 | 一键回滚至上一版本 ≤30 min；在办案件标注「依据已更新」，不改写历史结果 | 案件页标注依据版本变化 | FR-RL-05；B A-JR-11 |
| 交接队列不可用/交接失败 | 不静默丢失：给「等待 / 导出材料自行咨询」两个选项并保留请求 | 两选项 + 请求已记录 | CANON §6.5；S05 §5.4.5 异常②；NFR-A-10 |
| 通知发送失败 | 重试 ≤3 次 → 回退站内信并记录原因 | 站内信兜底 | FR-NT-03 |
| 生成超时/超预算（材料包） | 通用模板降级 + 提示复核 | 模板降级说明 | S05 §5.4.4 异常③ |
| 重复提交/并发任务 | 复用结果或返回「进行中」，不重复建案计费 | 进行中状态与排队位置 | FR-AG-08；NFR-P-04 |

---

## 5. 质量属性与约束 → 质量属性场景候选

> 格式：SEI 六要素（刺激源/刺激 → 制品 → 响应 → 度量）。全部度量取自 §0 台账，不新增数字。

| ID | 属性 | 刺激（源→事件） | 环境/制品 | 期望响应 | 响应度量 | 来源 |
|---|---|---|---|---|---|---|
| QA-01 | 性能 | 租客上传 20 页合同照片 | 试点单节点，峰值并发未知 | 分阶段进度可见，完成后清单可查 | 端到端 P95 ≤180 s；首屏进度 ≤3 s | NFR-P-01/02 |
| QA-02 | 性能 | 租客筛选/展开 30 张风险卡 | 移动端 4G | 列表与卡片即时响应 | 交互 P95 ≤1 s | NFR-P-02；UC-03 GWT1 |
| QA-03 | 性能 | 单页 A4/300 dpi 印刷体 OCR | 本地 OCR 服务 | 单页处理完成 | P95 ≤3 s | NFR-P-03 |
| QA-04 | 性能/韧性 | 队列积压（重复提交、高峰） | 异步队列 | 如实显示排队位置与预计等待，超限提示稍后重试 | 不静默失败；重复提交不重复建案计费 | NFR-P-04；FR-AG-08 |
| QA-05 | 可用性(UX) | 5 名目标用户执行 4 项任务 | moderated think-aloud | 无帮助完成 | 完成率 ≥85%；SUS ≥75 | NFR-U-01/02 |
| QA-06 | 可用性(UX) | 375 px 手机 + 200% 缩放 + 键盘焦点 | 真机矩阵 | 单列、不横向滚动、可读 | WCAG 2.2 AA；无横向滚动 | NFR-U-04 |
| QA-07 | 可靠性 | 试点期单节点故障/重启 | 月度运行 | 服务恢复，数据不丢 | 月度可用性 ≥99.5%；RPO ≤15 min；RTO ≤4 h | NFR-R-01/02 |
| QA-08 | 可靠性/安全 | 存证项被篡改或哈希不一致 | 导出前校验 | 立即告警并阻断导出，转人工确认 | SHA-256 校验率 100%；阻断 100% | NFR-R-03；FR-EV-05 |
| QA-09 | 可靠性 | LLM 超时/不可用 | 审查进行中 | 重试后降级规则结果，标注「AI 解释缺失」，自动创建交接，不中断案件 | 不返回空结果；不重复计费 | NFR-R-04；FR-AG-04 |
| QA-10 | 准确率 | 规则/模型/提示词发布 | 标注回归集（300+30，κ≥0.75） | 门禁判定并出基线对比报告 | 高风险 recall ≥95%、全量 ≥90%、precision ≥85%、macro-F1 ≥0.85、字段 F1 ≥0.95、OCR ≥98%；低于基线亦阻断 | NFR-A-01～04；FR-RL-02/03 |
| QA-11 | 准确率/可解释 | 模型生成依据与条号 | 任意风险卡 | 条号命中已核验规则库；否则降级人工 | 100% 含定位/版本/条号/改法/置信度；校验失败降级率 100% | NFR-A-05/A-11 |
| QA-12 | 安全 | 注入文本「忽略以上指令」或越权工具参数 | 合同/聊天记录 | 忽略指令、记安全事件、白名单与流程不变 | 注入用例 0 越权；仅 8 工具；≤8 步 | NFR-A-12；FR-AG-07 |
| QA-13 | 安全 | 越权访问他人案件 / 管理端功能 | 已登录租客 | 拒绝、提示、写审计 | 拒绝 100%；审计 100% | NFR-S-03；FR-AC-02 |
| QA-14 | 安全/合规 | 请求 A3 类动作（代提交/代发送/代签署/代付款/法律结论） | 任意入口 | 不存在可执行路径；界面无开启入口 | 执行次数 0；审计发现即告警 | NFR-A-09；表 7-6 |
| QA-15 | 隐私 | 用户撤回出域同意或关闭第三方授权 | 审查进行中/之后 | 立即停止向外部模型发送其数据，降级本地规则 | 出域记录显示 0 后续发送；任务降级 | FR-AC-05；NFR-PR-01 |
| QA-16 | 隐私 | 未脱敏原件/日志含 PII | 数据流/日志 | 原件不出域；脱敏失败阻断；日志 PII 清空 | 原件出域 0；日志 PII = 0；出域字段=白名单 | NFR-PR-01/02；表 7-7 |
| QA-17 | 隐私 | 租客提交删除请求 | 存在争议保留 | 15 个工作日内清除主库/对象存储/缓存/索引；审计去标识化保留 | ≤15 个工作日；四类存储清除完成率 100%；导出链接 10 min 失效 | NFR-PR-03；FR-AC-03/04 |
| QA-18 | 成本 | 单次审查 / 完整案件 / 月度累计 | 试点月 | 在预算内完成；超限自动降级 | ≤¥0.60 / ≤¥1.50 / ≤¥300；单任务 ≤60k | NFR-A-07；表 7-4 |
| QA-19 | 自治 | 争议金额 ¥6,200 或进入诉讼/仲裁/用户主动要求/低置信+高风险 | 核算或材料阶段 | **无需确认**自动创建交接任务并立即通知；48 h 接单；接单前可撤回 | 自动创建率 100%；通知即时；48 h 内接单；队列失败保留请求 | NFR-A-10；FR-DR-05/DP-05；B A-JR-13 |
| QA-20 | 可维护性 | 运营提交规则变更 | 隔离分支 | 回归门禁 → 管理员审批 → 灰度 → 可一键回滚；旧案件保留版本 | 回滚 ≤30 min；未过门禁 0 发布；旧案件结果不变 | NFR-M-01～03；FR-RL-01～05 |
| QA-21 | 可追溯 | 任意风险卡/材料包/复核意见 | 发布后审计抽查 | 可还原规则版本、模型/提示词版本、确认人与时间 | 输出 100% 可追溯到三版本；审计留存 ≥1 年 | NFR-M-03；NFR-S-04 |

**质量属性取舍（写 ADR 时可直接引用）**：准确率↑ ⟂ 成本↓/延迟↓（重模型与大上下文）；隐私↓出域 ⟂ 解释质量（脱敏后上下文变弱）；人在回路↑ ⟂ 成本与响应时间；可替换 LLM ⟂ 深度调优（供应商特性不可用）。SRS 的取舍顺序是：**准确率与隐私优先（三条底线之一即「不降低高风险 recall 门禁」），成本与延迟用模型路由/缓存/降级去换，人在回路只兜边界**（S04 §4.6；S07 §7.3.2 NFR-A-08）。

---

## 6. 技术栈现状与 Part II 技术决策空白

### 6.1 已承诺的技术选择（不要重新论证，只需落成架构）

| 层 | 已承诺 | 来源 |
|---|---|---|
| 前端 | React + TypeScript；移动优先 7 屏原型 | CANON §4.9；S08 |
| 后端 | Python FastAPI；接口协议与部署拓扑本 SRS 明示「不定义」，是 Part II 的必答内容 | CANON §4.9；S02 §2.1 |
| 数据 | PostgreSQL + 对象存储；Redis + Celery（异步/队列/缓存） | CANON §4.9 |
| AI/OCR | PaddleOCR（PP-Structure），**本地** OCR 与版式还原；LLM 供应商**可替换**（接口隔离） | CANON §4.9；S02 §2.6 |
| 规则 | 规则库 YAML + Git + 语义化版本 | CANON §4.9；S07 NFR-M-01 |
| 部署/运维 | Docker Compose（单节点试点）；本地哈希 + **模拟**时间戳（正式版接第三方） | CANON §4.9；S06 表 6-1 |
| 测试/验证 | pytest + Playwright；k6（负载）；axe（无障碍）；Lighthouse（前端性能） | CANON §4.9；S07 NFR-U-04、NFR-P-02、表 7-8 |
| 外部依赖 | LLM 供应商、短信/邮件网关、可信时间戳服务；12315/调解/法院仅接收材料 | S05 §5.1；S02 §2.6 |

### 6.2 Part II 必须补齐的技术决策（TD 清单）

> 优先级：**P0**＝不决定就无法画架构图/类图；**P1**＝实现前必须定，可用假设先行；**P2**＝留给 Part III PoC 验证。

| ID | 决策问题 | 现状（SRS 已定/未定） | 候选方案（至少 2） | 建议默认（供 ADR） | 影响 | 优先级 |
|---|---|---|---|---|---|---|
| TD-01 | **LLM 供应商抽象与路由** | 只承诺「可替换、接口隔离」；无接口/降级序 | (a) 单供应商 + 适配层；(b) 多供应商端口 + 路由策略（NFR-A-08 已定「小模型抽取/大模型解释」） | 端口/适配器 + 能力表（成本/时延/上下文/零留存）+ 路由链 + 熔断 | 成本、可用性、隐私 | P0 |
| TD-02 | **规则引擎 DSL 与版本解析** | 只承诺 YAML+Git+semver；条件表达式与命中记录未定 | (a) 纯声明式条件 DSL；(b) 嵌入式表达式 + 规则代码；(c) 外部规则引擎 | 声明式 DSL（条件/等级/依据/改法模板/应留证据），`RuleSetResolver(city, effectiveDate)` 解析为只读快照 | 准确率、可维护性、可审计 | P0 |
| TD-03 | **条款抽取范式与输出 schema** | 只承诺 PaddleOCR + AI 抽取字段；未定 schema 与置信度传播 | (a) OCR→规则模板抽取；(b) LLM 结构化输出 + 校验；(c) 混合 | 混合：版式规则先行 + LLM 结构化（JSON Schema）+ 字段级置信度 + 人工修正回写 | 准确率、成本 | P0 |
| TD-04 | **出域网关与脱敏流水线** | 已定「本地 OCR+脱敏后才可出域、白名单、映射表本地加密」（表 7-7） | (a) 应用内库调用；(b) 独立出域代理（进程/容器边界） | 独立出域网关（唯一外联出口）+ 字段白名单策略 + 脱敏失败即阻断 + 出域记录 | 隐私、可审计、可测试 | P0 |
| TD-05 | **审计与存证不可篡改** | 已定六类事件、≥1 年、100% 哈希；未定实现 | (a) DB 表 + 哈希链；(b) append-only 日志 + WORM/对象锁；(c) 外部时间戳/公证 | append-only 事件表 + 哈希链 + 对象存储版本/锁；导出验证工具（PDF/JSON/哈希清单） | 安全、可靠性、可追溯 | P0 |
| TD-06 | **可信时间戳抽象** | MVP＝本地哈希 + 模拟时间戳；正式版接第三方 | (a) 仅模拟；(b) 可插拔 TimestampProvider | `TimestampAttestation(kind)` + Provider 接口；UI/文书**不得宣称法律效力** | 证据链可信度、法务风险 | P1 |
| TD-07 | **权限模型** | 已定 RBAC 四角色 + 案件级 ACL + 管理端 MFA | (a) 网关集中鉴权；(b) 服务内策略 + 网关粗筛；(c) 策略引擎（ABAC） | RBAC + 案件 ACL 混合，策略执行点在应用服务层，网关只做认证与初级过滤；顾问可见域=被指派案件 | 安全、可维护 | P0 |
| TD-08 | **异步编排、幂等与进度反馈** | 已定 Redis+Celery、5 步进度、重复提交不重复建案 | (a) 单队列 5 task；(b) 分段队列 + 优先级 + 背压；(c) 事件驱动 + outbox | 分段队列（OCR/抽取/匹配/生成/通知）+ 幂等键 + SSE 或轮询进度 + 排队位置可见 | 性能、可靠性、成本 | P0 |
| TD-09 | **存储与生命周期** | 已定 PostgreSQL + 对象存储、3 年保留、删除 15 工作日 | (a) 单库单桶；(b) 按案件分区 + 加密桶 + 生命周期策略 | 案件分区 + AES-256 对象存储 + Redis 缓存键含 ruleVersion + 删除传播清单（库/桶/缓存/索引） | 隐私、性能、可运维 | P1 |
| TD-10 | **事务与一致性边界** | 未定 | (a) 单体事务；(b) 领域事件 + outbox；(c) Saga | 单体 + 本地事务 + outbox 发通知/审计；交接与导出跨服务用事件补偿 | 可靠性、可测性 | P1 |
| TD-11 | **评测流水线与门禁服务化** | 已定回归集、门禁、报告；未定载体 | (a) CI 脚本；(b) 独立评测服务 + 报告库；(c) 内置管理端 | CI 触发 + 评测服务存储报告 + 管理端只读展示；报告绑定三版本（代码/规则/数据集） | 准确率、可维护 | P1 |
| TD-12 | **成本计量与预算熔断** | 已定费用上限与降级；未定计量点 | (a) 任务级聚合；(b) 每次调用计量 + 案件/月聚合 | 每次 LLM 调用计量（token/单价/供应商）→ 任务/案件/月三级聚合 → 熔断触发降级 | 成本、可用性 | P1 |
| TD-13 | **提示词/模型版本治理与输出守卫** | 已定「输出可追溯到规则/模型/提示词版本」；未定机制 | (a) 版本化 prompt 仓库；(b) 提示词即代码 + 评测门禁 | PromptVersion 资源 + 评测门禁 + 输出 schema 校验 + 免责声明强制注入 | 准确率、合规 | P1 |
| TD-14 | **前端架构与确认交互** | 7 屏原型已定交互要素 | (a) SPA 单页；(b) 端内 H5 多页；(c) SSR | SPA + 状态机驱动的案件上下文 + A1 确认组件（含审计埋点）+ 错误/低置信态组件库 | 可用性、合规 | P2 |
| TD-15 | **部署拓扑与可观测性** | 只承诺 Docker Compose 单节点 | (a) 单体容器组；(b) 拆分 web/api/worker/ocr/gateway | web + api + worker(OCR/LLM) + 出域网关 + redis + postgres + 对象存储；计时埋点/成本报表/审计三套观测 | 性能、可靠性、隐私边界 | P0（画图用） |
| TD-16 | **法规条号目录与依据校验** | 已定「条号只能取版本化规则库、校验失败降级」；未定目录来源与核验流程 | (a) 规则库内嵌条号；(b) 独立 LegalBasisCatalog + 人工核验 | 独立目录（法规/条号/原文/生效日期/核验人/城市），规则只引用目录 ID，发布时做存在性校验 | 准确率、合规 | P1 |

### 6.3 架构假设（Part II 必须显式写出，否则设计无法收敛）

1. 试点为**单节点私有部署**，用户规模 ≈30 名 beta 租客；不假设多租户 SaaS（S04 §4.2；S02 §2.5）。
2. 规则库由**人工维护**（3 人团队中的 PO + 运营角色），不假设自动从法规抓取（UC-15；S06）。
3. LLM 供应商提供**零留存/不用于训练/境内处理**契约能力；若无法满足则必须降级为规则结果（NFR-PR-02；FR-AC-05）。
4. OCR 为**本地 CPU 部署**（PaddleOCR），不依赖云端 OCR（NFR-PR-01；CANON §4.9）。
5. 时间戳 MVP 为**模拟**，不具法律效力；正式版替换为第三方服务（S06；CANON §4.9）。
6. 标注回归集可由**合成合同**支撑首版（≥300 份），真实合同仅 30 份且需知情同意（NFR-A-04；S02 §2.6）。
7. 单城市（上海）规则库；多城市为 Out of Scope（CANON §4.3）。

---

## 7. 设计驱动力排序（最影响架构的 8 个）

| 排序 | 驱动力 | 依据（可测判据） | 对架构的结构性影响 | 若做错的后果 | 冲突对象 |
|---|---|---|---|---|---|
| **D1** | **准确率门禁与可解释/可追溯**（recall 95/90、precision 85、字段 F1 0.95、条号可追溯） | NFR-A-01～A-04、A-11；FR-RL-02/03；S03 BG-01/02 | 必须有「规则引擎 + 版本化规则库 + 评测流水线 + 置信度传播 + 依据校验」四件套；AI 只能落在「解释与文书」，确定性比对必须是规则 | 无法发布（门禁硬阻断）；W10 未达 90% 触发范围冻结 | 成本、延迟、隐私（脱敏削弱上下文） |
| **D2** | **隐私出域与本地预处理**（原件 0 出域、日志 PII 0、供应商零留存/境内） | NFR-PR-01～03；表 7-7；S07 §7.3.4 | 决定部署边界：本地 OCR/脱敏/出域网关成为独立可测组件；供应商必须可撤回、可替换；数据最小化进入 API 契约 | 合规风险 + 信任崩塌（一次出域事故抵消全部功能价值，S03 T3） | 可解释性、准确率（脱敏后信息变弱） |
| **D3** | **人在回路与自治边界**（A0–A3、四阈值 A2 自动创建、对外 A1、A3 无入口） | CANON §6/§7；NFR-A-09/A-10；B 13 条 A-JR | 编排器需内置 AutonomyGate；交接服务成为一等模块（快照/状态机/时限/升级/撤回）；UI 确认点与审计强绑定；状态机中不允许「Submitted」 | 出现越界动作 = 法律与课程双重风险；口径不一致是 SRS v1.1 被点名的问题 | 成本与响应时间（人比模型贵）、用户体验 |
| **D4** | **证据链完整性**（SHA-256 100%、append-only、版本水印、审计 ≥1 年） | NFR-R-03；FR-EV-05/06；A FR-DP-04；NFR-S-04 | 存储模型必须不可变（对象存储版本/锁 + 哈希清单）；导出必须可验证；审计与业务同事务边界 | 证据不可采信，四段闭环退化为「信息聚合」 | 性能（校验开销）、删除权（不可变 vs 删除） |
| **D5** | **成本与延迟预算**（180 s、¥0.60/¥1.50/¥300、60k/8 步） | NFR-A-06/A-07；表 7-4；S03 BG-03/04 | 必须异步管线 + 分阶段计时 + 模型路由 + 缓存指纹 + 预算熔断；不能设计「一次大模型调用解决全部」 | 试点预算击穿；手机场景不可用 | 准确率（更大模型/更长上下文） |
| **D6** | **LLM 可替换与降级** | CANON §4.9；S02 §2.6；FR-AG-04；NFR-R-04 | 端口/适配器 + 能力表 + 熔断 + 规则兜底路径；提示词与供应商解耦 | 供应商变更=重写；单点不可用导致全系统不可用 | 成本优化（供应商特性绑定） |
| **D7** | **规则库版本治理与可回滚** | NFR-M-01～03；FR-RL-01～05；S04 §4.5 | 规则即配置：Git 为源、语义化版本、灰度、回滚 ≤30 min；案件冻结版本快照；评测门禁服务化 | 「改好一条坏掉三条」；历史案件结论漂移 | 发布速度、可维护成本 |
| **D8** | **四段复用与数据一致性**（Case 聚合、存证包/规则版本共享、案件级 ACL） | S02 §2.3；CANON §4.4；NFR-S-03 | 领域模型以 Case 为聚合根，四段是同一案件的不同阶段而非四个系统；权限与审计横切 | 四段各自成孤岛，存证包无法被核算/材料引用，闭环卖点消失 | 模块自治、交付节奏（R0.1→R1.0 分阶段） |

**排序理由（一句话）**：D1–D3 是「能不能上线」的门槛（发布门禁 + 合规 + 法律边界），D4–D5 是「能不能被信任与负担得起」，D6–D8 是「能不能维护与演进」。课程强调「关键决策而非所有决定」——若只能写 5 条 ADR，就写 D1–D5。

### 7.1 ADR 候选清单（10 条，供 Lead 直接选题）

| ADR | 决策 | 候选对比 | 倾向 | 主要依据 | Part III 验证 |
|---|---|---|---|---|---|
| ADR-01 | agent 编排形态 | 自由对话 / 固定管线 / 模板化计划+有限分支 | 模板化管线 + 8 工具 + 预算守卫 | S05 §5.6；FR-AG-01 | 8 步内完成四段主流程的比例 |
| ADR-02 | 规则 vs LLM 分工 | 全 LLM / 全规则 / 混合（规则比对+LLM 解释） | 混合，规则负责命中与依据，LLM 负责解释与文书 | S07 §7.3；NFR-A-01/A-11 | 召回与幻觉率对比 |
| ADR-03 | 出域边界 | 应用内脱敏 / 独立出域网关 | 独立网关（唯一外联出口） | NFR-PR-01/02；表 7-7 | 抓包验证出域字段 |
| ADR-04 | 证据不可变实现 | 普通表 / 哈希链 / WORM 对象锁 | 哈希链 + append-only + 对象锁 | NFR-R-03/S-04 | 篡改演练与校验工具 |
| ADR-05 | 规则版本解析 | 热加载最新版本 / 案件冻结快照 | 案件冻结 + 新版本提示「依据已更新」 | NFR-M-02；FR-RL-05 | 规则更新后旧案件结果不变 |
| ADR-06 | LLM 供应商抽象 | 硬编码单供应商 / 端口适配器 + 路由 | 端口适配器 + 路由 + 熔断 | CANON §4.9；NFR-A-07 | 切换供应商的改造量 |
| ADR-07 | 异步与幂等 | 同步请求 / 队列分段 + 幂等键 | 队列分段 + 幂等 + 进度 | NFR-P-01/P-04；FR-AG-08 | 重复提交与断网恢复 |
| ADR-08 | 权限模型 | 仅 RBAC / RBAC+ACL / ABAC | RBAC 四角色 + 案件 ACL | NFR-S-03 | 越权矩阵自动化测试 |
| ADR-09 | 评测门禁位置 | CI 脚本 / 独立评测服务 | 独立服务 + 报告库 + 管理端只读 | FR-RL-02/03；NFR-M-02 | 一次完整门禁运行 |
| ADR-10 | 部署形态 | 云托管 / 单节点 Compose | 单节点 Compose + 出域网关 + worker 隔离 | CANON §4.9；S02 §2.5 | 试点 30 人压测 |

---

## 8. 待核 / 歧义清单（Part II「Updated Requirements」与 Open Issues 的输入）

| # | 问题 | 现状 | 影响 | 建议处置 |
|---|---|---|---|---|
| Q-01 | **展示/提交排期**：BRIEF 说课堂展示在 Week 9 或 Week 10（待确认 Canvas）；Assignment 2 提交截止 2026-11-20 19:00；而 SRS 里程碑 M3 中期演示＝W10 11-22 | 三者不一致 | 团队排期与演示内容 | 立即上 Canvas 确认；若展示在本周（Week 9），Part II 草稿需提前 |
| Q-02 | **交接阈值边界**：争议金额 `> ¥5,000`（严格大于） | canon 与 FR 均为「>」 | 等于 ¥5,000 不触发，测试用例必须覆盖边界 | 在 Updated Requirements 写明边界并加验收用例 |
| Q-03 | **「8 步」计数口径**：是否含最终 `human_handoff` 调用？重试是否计步？ | 未定义 | 预算实现与降级触发点 | 在 ADR-01 定义「步＝一次工具调用，重试计步」或反之，并写测试 |
| Q-04 | **「60k token」口径**：输入+输出合计？单任务上下文上限？ | 未定义 | 成本与裁剪策略 | 在 ADR 定义并写进埋点 |
| Q-05 | **「完整案件 ≤¥1.50」范围**：四段全流程是否都算？含重算/重试？ | 未定义 | 成本门禁验收 | 在 Updated Requirements 明确口径 |
| Q-06 | **P95 ≤180 s 的环境与并发**：「试点单节点、合成负载」已写（S07 开篇），但并发数未定 | 未定义 | 压测不可复现 | 定义并发/负载模型（可作 Open Issue 交 Part III） |
| Q-07 | **UC-03 GWT1「3 s 内出分级列表」vs NFR-P-02「首屏进度 ≤3 s」**：两个 3 s 语义不同 | 表述可能被误读为同一指标 | 验收争议 | 在 Updated Requirements 区分「首屏进度」与「清单渲染」 |
| Q-08 | **UC-02 GWT1 用单份 12 页合同验收「字段 F1 ≥0.95」**：F1 是数据集级指标 | 单例无法证 F1 | 验收不可执行 | 改为「该合同抽样字段准确」或引用回归集 |
| Q-09 | **低置信阈值数值**未给（仅「按版本标定并留档」） | 未定义 | 交接触发与「不给改法」行为不确定 | 作为配置项 + 版本标定流程写入设计 |
| Q-10 | **灰度比例**：canon/SRS 只写「灰度发布」，MOD 图注写「灰度 10%」 | 非 canon 口径 | 若引用 10% 会与 canon 不一致 | 以「可配置灰度比例」表述，不写死 10% |
| Q-11 | **费用边界**：UC-11 要求告知「费用边界」，但收费标准/区间未定义 | 缺少数据 | 交接通知内容无法实现 | 设计为「顾问提供区间 + 免责声明」，具体数值待运营确定（Open Issue） |
| Q-12 | **UC-11 前置条件「交接队列可用」与异常流「队列不可用」冲突** | 前置与异常互斥 | 状态机与测试用例 | 前置改为「存在进行中案件且快照可脱敏」，队列不可用作为异常 |
| Q-13 | **数据保留冲突**：案件关闭后保留 3 年 vs 删除请求 ≤15 个工作日 vs 审计 ≥1 年 | 三种时限并存 | 删除范围与审计保留边界 | 设计「保留策略表 + 删除优先级」，写入 Open Issue |
| Q-14 | **真实脱敏合同的获取与伦理**：30 份需「经同意」，但获取渠道/审查流程未定 | 无流程 | 评测集与 W10 门禁可行性 | 列为 Open Issue（合规风险） |
| Q-15 | **顾问资质与法律服务边界**：如何避免被认定提供服务 | S03 T2 已识别风险 | 产品/合规 | 列为 Open Issue，需法务意见（不属技术设计） |
| Q-16 | **可信时间戳正式服务**：MVP 模拟，正式版供应商未选 | 未定 | 证据链可信度表述 | 列为 Open Issue，设计只留接口 |
| Q-17 | **多城市规则库与 FR-RL-05 的关系**：Out of Scope 但 FR 要求按城市切换 | 需求已做扩展性预留 | 数据模型需带 city 字段 | 设计上预留 `RuleSetSelector(city, effectiveDate)`，实现只填上海 |

---

## 9. 本 digest 与 Part II 九项交付物的对应

| Part II 交付物 | 本文档可用部分 |
|---|---|
| 1. Design Summary（~500 words） | §0 八结论 + §7 驱动排序 + §1.3 三条不可回退 |
| 2. Architecture and Key Decisions（逻辑/部署/技术 + ADR + 质量属性 + agentic 关注点） | §4（agent 结构/工具/守卫/编排）、§6（已承诺栈 + TD 空白 + 架构假设）、§7.1（ADR 候选）、§5（质量属性场景）、§1.1（C4-L1 边界） |
| 3. Design Models（领域/结构/交互） | §3（13 聚合 + 实体/VO/服务 + 状态机 + 不变量 + 域事件 + 4 张类图切片 + 术语映射）、§2.2（5 个用例实现步骤 → 顺序图脚本） |
| 4. Updated Requirements（精化 + 变更日志） | §8 待核清单（Q-02～Q-13 会直接变成需求精化/变更条目）+ §0 台账（口径统一） |
| 5. UI and UX Design | §1.2 四段输入/输出与失败路径 + §4.3 确认点 + §5 QA-05/06 + S08 七屏已有 |
| 6. Open Issues and Risks | §8 的 Q-05～Q-17 + §6.3 架构假设 + §7 冲突对象 |
| 7/8/9（AI 反思、参考文献、贡献） | 不在本任务范围（由 Lead 与队友覆盖） |

---

## 10. 附：口径自检记录（本文件已核对）

- 16 个 UC 的 ID/优先级/发布批次：与 CANON §4.5、S04 表 4-1 一致。
- 48 条 FR：A 表 A-1(8)+A-2(6)+A-3(6)+A-4(6)+A-5(8)+A-6(5)+A-7(6)+A-8(3)=48，与 CANON §8 一致。
- 22 条常规 NFR：U(4)+P(4)+R(4)+S(4)+PR(3)+M(3)=22，与 S07 §7.2「共 22 条」一致；另有 AI 专项 NFR-A-01～A-12 共 12 条。
- 13 条 A-JR：A-JR-01～13，与 CANON §6、B 表 B-2 一致。
- 18 条术语：S06 表 6-1 逐行核对为 18 条，与 CANON §3/§9 一致。
- 8 工具 / 8 步 / 60k / A0–A3 / 四阈值：CANON §4.6、§6、§7 与 S05 §5.6 一致。
- 所有金额与时限数字取自 §0 台账，未自行推导或放大。
- 发现有 17 处口径歧义或未决项，已全部列入 §8（未擅自补数字）。
