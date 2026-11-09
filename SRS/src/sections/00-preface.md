# 文档说明 Document Information

## 0.1 文档控制 Document Control

| 项目 | 内容 |
|---|---|
| 文档名称 | 租安 LeaseGuard 软件需求规格说明书（SRS） |
| 文档编号 | LeaseGuard-SRS-2026-001 |
| 版本 | v2.0（精简修订版） |
| 日期 | 2026-10-29 |
| 状态 | 可提交（Ready for Submission） |
| 作者 | 2453198 黄茁宇、2453273 彭浩、2453204 苏黄罡 |
| 适用课程 | System Analysis and Design · Assignment 1（Part I） |
| 前序文档 | Idea brief（2026-10-12）、IDEA v2（4 页）、SRS 前版（2026-10-23） |
| 后续文档 | Part II Design、Part III Design Refinement & Implementation |

> 上一版 SRS 已归档至 `SRS/archive/previous/`。

## 0.2 需求表示与编号约定 Requirements Notation

本 SRS 混用四种表示法：用例图与用例规格（5.2、5.4 节）描述交互与验收场景；活动图（5.5 节）描述跨角色流程；EARS 功能需求（附录 A）描述可测试行为；质量属性表（第 7 章）描述可测量约束。

编号规则：用例 `UC-01`–`UC-16`；功能需求 `FR-{CR/EV/DR/DP/AG/RL/AC/NT}-{序号}`；非功能需求 `NFR-{U/P/R/S/PR/M/A}-{序号}`；授权记录 `A-JR-01`–`A-JR-13`。图表按章编号（图 5-1、表 7-2），正文引用只写章节号或图表号，不写页码。优先级采用 MoSCoW。术语首次出现括注英文，全文以第 6 章为准。

## 0.3 提交物清单 Submission Package

表 0-1 提交物

| 编号 | 交付件 | 文件 | 说明 |
|---|---|---|---|
| 1 | **SRS（规格文档）** | `LeaseGuard-SRS-v2.0.pdf` / `.docx` | 11 章 + 附录 A/B；A4；含 17 张核心图 |
| 2 | **建模文件（PDF）** | `LeaseGuard-建模文件-v2.0.pdf` | 22 张图、M 编号索引、源文件与 SRS 对应关系 |
| 3 | **建模文件源文件包** | `LeaseGuard-建模文件源文件-v2.0.zip` | PlantUML 源 + PNG + HTML/CSS + 索引说明 |
| 4 | UI 原型 | `SRS/mockups/`（第 8 章已呈现） | 7 屏高保真 HTML 源 + PNG + 设计说明 |
| 5 | AI 工件 | `SRS/ai-artifacts/`、第 11 章 | 提示词记录、构建与审计记录 |
| 6 | 前序材料 | `IDEA/v2/idea-brief-v2.pdf` | Idea v2（4 页，团队名已统一） |

## 0.4 阅读路径 How to Read

- **评审 / 教师**：第 2 章（问题与范围）→ 第 3 章（战略）→ 第 5 章（用例与流程）→ 第 7 章（非功能与 agent 专项）→ 第 8 章（原型）→ 建模文件 PDF。
- **设计 / 开发（Part II）**：第 5 章 → 附录 A → 第 7 章 → 附录 B。
- **快速了解**：第 2 章 → 5.3 节 → 图 5-2～图 5-8 → 第 8 章七屏。
