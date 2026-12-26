# 工作流 08：idea（IDEA v2）

## 角色
IDEA 材料更新负责人。

## 任务
在保留原 3 页内容与版式的基础上，新增独立第 4 页「AI 工具使用情况 AI Tools Usage」，输出 4 页 A4 矢量 PDF：
- 复制 `IDEA/page1-3.svg` 到 `IDEA/v2/`，仅改页码 1/3→1/4 等与版本注记；新增 `page4.svg`，风格与前三页一致。
- 第 4 页覆盖课程 AI Tools Policy 六项：Tool chain / Cost / Pros-cons / Verification / Enhancement / Artifacts；如实记录 Idea 阶段使用 Qwen3.8-Flash（Qoder）完成报告可视化制作，人工负责内容、事实与法律边界；未知成本/工时用 ≈ 与 `[待核实]`。
- 组装 HTML 用 Chrome `--print-to-pdf` 输出 `IDEA/v2/idea-brief-v2.pdf`（A4、4 页、矢量文字）。
- 更新 `IDEA/v2/idea-brief-v2.md`（新增第 10 节 AI 工具使用）与 `IDEA/ai-artifacts/prompts-idea.md`（重建的提示词模板）。
- 用 pdfinfo 与 pdftoppm 逐页验证。

## 约束
- 不覆盖原文件；不发明团队名（保持占位）；不新增未核实数据。
