# 课程材料（本地，不入库）

> 版权归课程组。为避免把约 67 MB 的讲义带进仓库历史，`course/` 下**只有本 README 入库**，PDF 全部被 `.gitignore` 忽略。

## 目录

| 路径 | 内容 |
|---|---|
| `assignments/System Analysis & Design Assignment_1.pdf` | Part I：Ideate & Requirements Analysis（30%） |
| `assignments/System Analysis & Design Assignment_2.pdf` | Part II：Design（30%） |
| `assignments/System Analysis & Design Assignment_3.pdf` | Part III · Design Refinement and Implementation（30%，2 页） |
| `lectures/1. Course Introduction & System Design in the Agentic Era.pdf` | 课程导论、评估方式、Agentic 时代的设计 |
| `lectures/2. Project Management and Agile Approach - v2.pdf` | 项目与敏捷 |
| `lectures/3. Agile Requirements.pdf` | 敏捷需求 |
| `lectures/4. OOAD, UP and UML.pdf` | OOAD、统一过程、UML |
| `lectures/5. Moving into Design.pdf` | 架构定义、架构决策、ADR、Agile Architect |
| `lectures/A Glimpse of Bulding an Agent.pdf` | Agent 构建案例与挑战问题 |

> 文件名含空格与 `&`，在 shell 中使用时加引号；`Bulding` 是原文件名拼写，未改名以免引用失效。

## 三次作业的关键节点

**Part III** 的[英文原件](assignments/System%20Analysis%20%26%20Design%20Assignment_3.pdf)和[中文译文](assignments/System%20Analysis%20%26%20Design%20Assignment_3.zh.md)仅在本机可打开。团队共享版见[九项交付清单](../docs/course-map.md#part-iii)和[三人分工](../IMPLEMENTATION/DIVISION-OF-LABOR.md)。

第 15 或第 16 周全员到场，每组 12 分钟含问答。场次以 Canvas 为准，场前上传幻灯片和演示视频。将反馈与问答纳入最终成果，2027-01-01 19:00 前交齐。

| | Part I | Part II |
|---|---|---|
| 主题 | Idea + SRS + 建模 | 系统设计 |
| 关键日期 | Idea 2026-10-12 13:30；SRS 2026-10-23 19:00 | 展示 Week 9/10（6 分钟全员）；提交 **2026-11-20 19:00** |
| 交什么 | SRS 11 节 + 建模文件 | 九项交付物 + 课堂展示 |

## 要求 → 交付物

完整映射（含页码与文件位置）见 [`docs/course-map.md`](../docs/course-map.md)。

- Part I 交付目录：[`SRS/`](../SRS/)；Idea 材料：[`IDEA/`](../IDEA/)
- Part II 交付目录：[`DESIGN/`](../DESIGN/)；答辩 PPT 各版本：[`DESIGN/slides/versions/`](../DESIGN/slides/versions/LeaseGuard-PPT-全部版本索引.md)
- Part II 的重点包括设计决策、三视角架构、模型、需求变更、智能体设计和可验证的开放问题。
- Part III 的[项目现状、实验与排期](../IMPLEMENTATION/README.md)以现有设计和本次原型实测为起点。

## 使用约定

- 不把这里的 PDF 复制到其他目录；引用时用相对路径。
- 课程材料不参与构建，不改写原文；要求以 PDF 为准。
- 需要新增讲义时放 `lectures/`，并在上表补一行。
