# 租安 LeaseGuard · Part III 最终提交包

本目录对应 `leaseguard-main` 的 `main` 分支提交 `4c214bb`，用于 System Analysis and Design Assignment 3 最终提交与课堂汇报。

> **2026-12-28 更新**：最新课堂要求为 12 分钟（约 10 分钟讲解与演示 + 2 分钟问答）；对应的 PPT 分页规划、逐页讲稿、内容支撑、问答准备与演示清单已整理到 [`../Defense-2026-12-28/`](../Defense-2026-12-28/README.md)。本目录 `00–09` 为基线 `4c214bb` 的书面提交材料，其中“仅本机运行”“15 分钟排练”等表述已被后续云部署与最新要求更新，答辩以 `Defense-2026-12-28` 与最新 `DEPLOYMENT_REPORT.md` 为准。

## 内容

- `00_Submission_Checklist.md`：9 项 artifacts 状态、汇报时间与 Canvas 提交核对
- `01_Summary.md`: 项目摘要（中文版 + English summary，英文约 500 words）
- `02_Refined_Design.md`: 逻辑/部署/技术架构、Part II 以来的变更记录
- `03_Prototype_and_PoC.md`: 仓库链接、运行说明、演示范围与限制
- `04_PoC_Evaluation.md`: 4 个 PoC 问题、方法、结果与影响
- `05_Progress_to_Production.md`: 从原型走向生产的阶段与退出条件
- `06_Agentic_Development_Reflection.md`: AI 辅助开发与验证反思
- `07_Open_Issues_and_Risks.md`: 开放问题与风险
- `08_AI_Tools_Reflection.md`: 工具贡献与可靠性评估
- `09_Team_Contributions.md`: 成员贡献与主讲安排
- `diagrams/`: 架构与变更路径图（PNG 为成品图，MMD 为源文件）
- `evaluation/`: 75 条合成样例回放脚本与输入
- `demo/演示上传文件/`: 主流程与 Agent 演示用的合成输入文件
- `LeaseGuard-PartIII-Final-Package.pdf`: 01–09 合并提交 PDF（含架构图）
- 答辩 PPT `LeaseGuard-defense-final.pptx`、PPT 预览 `LeaseGuard-defense-final-preview.pdf` 与两段演示视频：随 Canvas 单独提交，**不纳入本仓库**（避免仓库体积过大）

## 说明

- 当前应用只在本机运行：`http://127.0.0.1:5173/`。没有部署地址或可分发试用账号；演示使用合成租客注册，工作人员账号由本机管理员发放。
- 两段演示视频已按 main 新版界面重新录制并整体 1.25 倍速（约 2:04 / 2:56），位于联调版工作区 `app/demo/video/out/`；不随本仓库提交，课堂汇报前与 PPT 一起上传 Canvas。
- 代码仓库：<https://github.com/wuche-2453198/leaseguard>，分支 `main`，提交 `4c214bb`。
- 本目录中的材料只用于课程汇报与学习研究，不构成法律意见。
