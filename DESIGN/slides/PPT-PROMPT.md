> 历史材料（2026-11-14 起）：本文件已由 [当前展示说明](PRESENTATION-v2.md) 取代，仅供追溯。旧页数、页脚、Notes、UI 来源及数字口径不再适用。

# 交给 PPT 制作 Agent 的提示词（V2 · 本机 ppt-master + Qoder 生图 + 审美拉满）

> V2 变化：① 指定调用本机 ppt-master 技能（真实路径与加载顺序）；② 允许 Qoder 内置 AI 生图用于美化（含边界）；③ 把「审美」写成可验收标准；④ 增加样张确认门与视觉审查。
> 使用方法：附上 `DESIGN/slides/` 整个目录（含 `diagrams/`、`png/`）+ `brand/logo/` + `SRS/mockups/png/`，粘贴下面任一提示词。

---

## A. 完整版（推荐）

```text
你是资深演示设计专家 + 本机工具操作员。目标：把「租安 LeaseGuard · Part II: Design」课堂展示材料，用本机 ppt-master 做成一份审美好的、可编辑的 16:9 PPT。这是课程的 6 分钟展示（全员到场、幻灯片课前上传），评的是设计决策质量与表达，不是商业路演。

【必须使用的本机能力】
1) ppt-master（本地技能）
   - 技能目录（SKILL_DIR）：/Users/huangsirsmacbookairm5/ppt-master/skills/ppt-master
   - 严格按 SKILL.md 的强制加载顺序执行：读 SKILL.md → 运行 scripts/attribution_guard.py → 读 workflows/routing.md → 选且只选一个路线。
   - 本任务路线：Generate PPTX —— ordinary Default（已有完整文字材料与样式约束；不要走 Quick；模板选择用「自由设计 + 以 PPT-SPEC 的风格锁为准」）。
   - 遵守技能的门禁与阶段，不要绕过任何 BLOCKING 门禁；要求运行 visual-review（视觉审查）阶段后再导出。
   - 项目建议命名 leasguard_part2_design_ppt169；画布 16:9（1920×1080）；页数固定。
2) Qoder 内置 AI 生图
   - 允许并鼓励用于「美化」：封面主视觉、页面/章节场域背景、纹理与母题（grain / halftone / blueprint lines）、极简图标母题。
   - 严禁用于：架构图/流程图/时序图/状态机/图表/数据可视化、UI 截图、任何含文字/数字/logo/人脸/真人的图。
   - 风格：近黑/白/灰单色或双色调，高对比、技术蓝图/编辑感；不得彩色、塑料 3D、霓虹、光晕、写实照片、AI 味插画（悬浮球/机器人）。
   - 生成图必须低对比、可被文字压住；同一页最多 1 张主视觉；同一母题跨页变化；每张记录「用途 / 页码 / 提示词 / 是否修改」。

【输入文件（均已附上）】
- SLIDE-CONTENT.md：页名单与顺序、每页屏幕文字、图规格、讲稿、时长、讲述人 —— 内容唯一来源。
- PPT-SPEC.md：16:9、色板、字号、网格、页脚、图与 AI 生图边界、导出与验收 —— 视觉唯一来源。
- FACTS-QA.md：数字白名单、A0–A3 与人工交接逐字口径、术语、Q&A、禁止内容 —— 事实唯一来源。
- CUE-CARDS.md：演示者提示卡（不用做成幻灯片）。
- diagrams/（含 png/）、brand/logo/、SRS/mockups/png/：图表与视觉资产。

先读文件并回复我：实际读到哪些、缺哪些；缺文件先问，不要猜。

【硬约束】
- 页数固定：11 页正文 + 3 页备用（备用放最后并标注「备用」）；不增删页面、不重排叙事、不改页面标题。
- 屏幕文字照抄 SLIDE-CONTENT（可换行，不可改写）；每页「讲述」段必须进入该页备注（Notes）。
- 数字、A0–A3、人工交接措辞不得改；不新增数据/结论/法律表述。
- 图：S3/S7/S8 用 diagrams/png 现成 PNG；S4/S5/S6 用原生形状重画（规格见每页「图」段）；S9 用 SRS/mockups/png/03-risk-card.png 与 07-autonomy.png；禁止自创架构图或数据图。
- 中文为主，技术名词保留英文；字体缺失时用 PingFang SC / 思源黑体替代并记录。

【审美要求（必须做到，不是"尽量"）】
1) 先立风格锁：把 PPT-SPEC 的色板/字号/页脚/图注固化成 deck 级 style lock，再开始排版；禁止套用默认模板或通用商务模板。
2) 版式随页面任务变化：封面（强构图）、对比、流程、图证、收敛页各有不同布局；禁止连续三页同构，禁止纯项目符号页。
3) 编辑感排版：标题大、正文疏；非对称构图；留白 ≥35%；细线/页码/图注成体系；一页一个判断。
4) 图是主角：S3/S7/S8 的图占版面 ≥60%，图注一行；S4/S5/S6 用原生形状画出干净流程（1.5px 线、统一圆角），不要把过宽 PNG 直接贴上去。
5) 单一强调：全 deck 只用黑/白/灰 + 一个语义红（仅阻断/A3/删除）；风险等级不靠颜色。
6) 细节：封面 logo、页脚「租安 LeaseGuard · Part II Design」、页码 x/11；中英文混排基线对齐；不得文字溢出、挤压、贴边。
7) 交付前做整篇视觉审查：100% 缩放逐页看，再按 1920×1080 投影尺寸看一遍，修掉对齐/字号/留白问题。

【执行流程（按 ppt-master 门禁走）】
1) 读完材料 → 先给 1 页「制作计划」：页名单、每页版式意图、图的使用方式、生图清单（如有）、风格锁摘要。
2) 先做封面 + S3 两页样张（封面给 2 个方向：A 抽象单色主视觉 / B 纯排印 + 几何），等我确认。
3) 确认后批量生成 11 页 + 3 页备用；每页自检：文字是否照抄、图是否可读、备注是否写入。
4) 运行 ppt-master 的 visual-review 与最终质量门；再按 PPT-SPEC 第 6 节 9 条 checklist 自检。
5) 导出 .pptx + .pdf；PDF 用于上传 Canvas，PPTX 保留可编辑。

【交付】
- .pptx + .pdf；
- 一页「制作说明」：ppt-master 路线/阶段、页数、字体替代、每张图（贴图/重绘/生图）来源、生图提示词清单、偏离清单；
- 无法满足项明确列出并给替代方案，不要静默处理。

【失败回退】
若 ppt-master 无法加载或环境不满足：明确说明原因，回退到 python-pptx 手工排版；本提示词的页数、文字、事实与审美约束不变，回退方案同样要给制作说明。
```

---

## B. 精简版（上下文有限 / 单轮生成）

```text
用本机 ppt-master（SKILL_DIR=/Users/huangsirsmacbookairm5/ppt-master/skills/ppt-master，路线 Generate PPTX —— Default；先读 SKILL.md 并运行 attribution_guard.py）制作 16:9 课程 PPT：
- 内容按 SLIDE-CONTENT.md：11 页正文 + 3 页备用，屏幕文字照抄，讲稿进备注栏。
- 视觉按 PPT-SPEC.md：单色、纸白底、页脚、图规范，并把其中的"审美要求"当硬指标。
- 数字与口径按 FACTS-QA.md：不得新增或改动；A0–A3 与人工交接措辞逐字照抄。
- 图：S3/S7/S8 用 diagrams/png；S4/S5/S6 原生形状重画；S9 用 SRS/mockups/png 的 03、07。
- 允许用 Qoder 内置 AI 生图做封面主视觉/背景/纹理/图标母题；禁止生成图表、架构图、UI、文字/人脸/logo；必须单色低对比并记录提示词。
- 审美拉满：非模板化版式、12 栏网格、留白 ≥35%、一页一个判断、图占主角、单一强调色、无溢出。
- 先出封面 + S3 两页样张等我确认，再全量；运行 visual-review；导出 pptx + pdf + 制作说明。
缺文件先问；ppt-master 不可用则回退 python-pptx 并说明。
```

---

## 附：随提示词一起提供的文件

| 必须附上 | 说明 |
|---|---|
| `DESIGN/slides/SLIDE-CONTENT.md` | 内容与讲稿唯一来源 |
| `DESIGN/slides/PPT-SPEC.md` | 视觉、审美要求与导出规则（含 §2.5 AI 生图边界） |
| `DESIGN/slides/FACTS-QA.md` | 数字与口径白名单 |
| `DESIGN/slides/CUE-CARDS.md` | 排练提示卡（制作时可不用） |
| `DESIGN/slides/diagrams/`（含 `png/`） | 图源与已渲染 PNG |
| `brand/logo/` | logo 资产 |
| `SRS/mockups/png/03-risk-card.png`、`07-autonomy.png` | S9 界面截图 |

## 附：拿到成品后 30 秒验收

1. 页数 11 + 3 备用、16:9；2. 抽查 S3/S4/S6/S10 屏幕文字与数字；3. 备注栏有讲稿；4. 红色只出现在 S6 阻断/A3 语义；5. 图无缺字/方框；6. 版式无溢出、无连续三页同构；7. 生图清单与提示词是否随制作说明交付。
