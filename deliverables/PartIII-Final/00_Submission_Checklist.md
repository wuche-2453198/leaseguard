# LeaseGuard 课程提交检查单

基线 main 4c214bb。文件相对于本目录；PPT 为 `LeaseGuard-defense-final.pptx`，预览为 `LeaseGuard-defense-final-preview.pdf`（两者与视频均为外部提交文件，不纳入本仓库）。状态表示材料完备程度，未代表已提交 Canvas。

|编号及文件|状态|相关页或书面材料|交卷前核对|
|---|---|---|---|
|[01_Summary.md](01_Summary.md)|已完成|1–5、18|按课程要求选用英文摘要|
|[02_Refined_Design.md](02_Refined_Design.md)|已完成|7、17|附 diagrams 及 DESIGN 源文件|
|[03_Prototype_and_PoC.md](03_Prototype_and_PoC.md)|已完成|7–16|代码仓库为 main 4c214bb；当前仅本机运行，无部署地址/试用账号；演示输入在 demo/|
|[04_PoC_Evaluation.md](04_PoC_Evaluation.md)|已完成|8、16（完整评估见 04）|附 evaluation 与历史实验出处|
|[05_Progress_to_Production.md](05_Progress_to_Production.md)|已完成|18（详见 05）|确认试点优先级|
|[06_Agentic_Development_Reflection.md](06_Agentic_Development_Reflection.md)|已完成|书面材料 06|按仓库记录区分 Part II Harness 与 Part III Codex；个人工具日志不足已列为限制|
|[07_Open_Issues_and_Risks.md](07_Open_Issues_and_Risks.md)|已完成|17–18（详见 07）|答疑后更新风险|
|[08_AI_Tools_Reflection.md](08_AI_Tools_Reflection.md)|已完成|书面材料 08|已填实名职责；个人工具版本/提交号由本人课前复核|
|[09_Team_Contributions.md](09_Team_Contributions.md)|已完成|1、19 署名，分工见 09|已确认三人开发与评估职责，核对署名及问答分工|

## 问答分工

黄茁宇负责Agent、合同审查、条款抽取与规则判定，评估风险识别效果、误报漏报、规则对照实验。苏黄罡负责系统架构、后端、证据存储、押金核算与版本管理，评估数据持久化、补证重算、重复请求。彭浩负责争议材料生成、确认与导出、前端交互，评估旧版本拦截、跨页面一致性、可用性。

## 汇报前

- [ ] 三人到场：彭浩、苏黄罡、黄茁宇全部参加。先核对身份披露要求、工具使用和贡献，再确认署名。
- [ ] 上传 LeaseGuard-defense-final.pptx 和两段原片至 Canvas。PPT 已嵌入新版 1.25 倍速视频；视频源文件保留在联调版 `app/demo/video/out/`，文件为 `leaseguard-walkthrough.mp4` 和 `leaseguard-governance-walkthrough.mp4`。PPT 与视频不随本仓库提交，提交前单独核对外部文件。
- [ ] 第 13 页播放主流程（约 2 分 04 秒），第 14 页播放支撑体系（约 2 分 56 秒）。主片演示单笔押金，双押金候选核对可另用合成案例演示。仅使用合成数据。
- [ ] 15 分钟排练安排（以此为准，勿累加旧备注时长）：00:00–01:30 彭浩讲 1–6 页，01:30–05:00 苏黄罡讲 7–12 页，05:00–11:30 黄茁宇播放两段视频并串场，11:30–15:00 讲 15–19 页。问答另计。
- [ ] 若课堂限时 10 分钟汇报、2 分钟问答，第 13 页播放主片，第 14 页仅作问答备用，压缩过渡与总结。
- [ ] 最终提交前按“问题、回应、修改位置、复核人”记录现场反馈，更新九项文件及合并 PDF。反馈【待确认】。
- [ ] Canvas 最终截止 2027/01/01 19:00。上传 LeaseGuard-PartIII-Final-Package.pdf、九项源文件、图源、验证材料及可访问代码和设计文件。排除本机配置、会话、个人数据和任何私密文件。下载回查页数与链接。
- [ ] 重放规则实验时，在 main 的 app 虚拟环境执行 python 路径/evaluation/replay.py 路径/main/app。历史实验记录路径以 agent-integration 的 app/evidence/agent/ 为准。
