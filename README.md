# 租安 LeaseGuard —— 租房合同风险审查与押金维权 agent

> 课程项目仓库 · System Analysis and Design · 2026–2027 学年第一学期
> **Part I（Requirements）已提交 SRS v2.0；Part II（Design）进行中。**
> 仓库内统一使用 **成员1 / 成员2 / 成员3**，不记录真实姓名与学号。

租安 LeaseGuard 是一个面向个人住宅租客的 agent：把「事后维权」前移为**签约前可执行的风险清单 + 全程证据链 + 退租押金核算**。MVP 覆盖合同审查、入住存证、退租核算、争议材料四段；输出信息整理与风险提示，**不提供法律意见**。

## 当前进度

| 阶段 | 状态 | 产物 |
|---|---|---|
| Idea（2026-10-12） | 完成 | `IDEA/`（含 v2 四页报告与源文件） |
| SRS v1.0/v1.1（2026-10-23） | 已提交 → 收到反馈 | 归档于 `SRS/archive/previous/` |
| SRS v2.0（2026-10-29） | 已定稿（提交件在本地 `.local/`） | `SRS/`（源文件、图、模型、评审） |
| **Design（Part II，2026-11-09 起）** | **初稿完成，收口中** | `DESIGN/`：主文档 72 页 + 设计模型文件 27 页；UI 视觉方案暂停待重启 |
| Implementation（Part III） | 未开始 | — |

## Part II 设计入口

- 阶段方案与排期：[`DESIGN/README.md`](DESIGN/README.md)
- 需要团队拍板的设计事项：[`DESIGN/DECISIONS.md`](DESIGN/DECISIONS.md)
- 产物进度：[`DESIGN/status.md`](DESIGN/status.md)
- 唯一事实底座（数字/术语/A0–A3 口径）：[`DESIGN/_shared/design-canon.md`](DESIGN/_shared/design-canon.md)
- 分工：[`DESIGN/DIVISION-OF-LABOR.md`](DESIGN/DIVISION-OF-LABOR.md)
- 展示材料（逐页文字/讲稿/视觉规格）：[`DESIGN/slides/`](DESIGN/slides/README.md)
- UI 重设计（3 方向 + 样张）：[`DESIGN/ui-redesign/`](DESIGN/ui-redesign/README.md)
- 设计正文源：[`DESIGN/src/sections/`](DESIGN/src/sections/)
- 设计图源：`DESIGN/models/`

## 目录结构

```
.
├── README.md / STATUS.md / 交付说明.md     # 项目与提交说明
├── DESIGN/                                 # Part II 设计（进行中）
│   ├── README.md / DECISIONS.md / status.md / DIVISION-OF-LABOR.md
│   ├── _shared/design-canon.md             # 设计期事实底座
│   ├── src/sections/                       # 9 项交付物源文件
│   ├── models/                             # PlantUML 源 + PNG
│   ├── ui-redesign/                        # UI 重设计调研/方向/样张
│   ├── slides/                             # 展示材料（文字+讲稿+图 PNG+提示词）
│   └── review/                             # 评审、反馈处置、调研归档
├── SRS/                                    # Part I SRS（源文件 + 模型 + 评审 + 归档）
├── IDEA/                                   # Idea 阶段材料（v1/v2 源文件）
├── tools/                                  # 构建/渲染/检查/打包脚本
├── brand/                                  # 品牌资产
├── lecture/                                # 课程讲义（本地保留，不入库）
└── .local/                                 # 本地交付件与过程产物（不入库）
```

> **不随仓库的内容**：`*.pdf` / `*.docx` / `*.zip`（含个人信息或课程材料）、`.local/`（提交件与 PPT 工程）、`projects/`（PPT 工具工作区）、`vibe_images/`、`lecture/`、`tools/vendor/`、`.tmp/`。

## GitHub 与匿名化说明

- 仓库内团队身份统一为 **成员1 / 成员2 / 成员3**：
  - 成员1：展示负责（Summary / 需求精化 / 贡献 / 幻灯片 / 提交）
  - 成员2：Agent 负责（架构 / ADR / 开放问题 / agentic）
  - 成员3：前段模型负责（UI 重设计 / 设计模型 / 参考文献统筹）
- 真实姓名与学号已从工作树与后续提交中移除；**历史提交可能仍含旧标识**——若仓库需公开，建议重写历史（`git filter-repo`）或新建仓库。
- 课程作业材料（Assignment PDF、讲义）与提交件仅本地保留，不随仓库分发。

## 如何构建 / 复现

环境：Python 3 + `python-docx`、LibreOffice（`soffice`）、poppler、Java（PlantUML）、Chrome。

```bash
# SRS：Markdown → DOCX → PDF（输出到 SRS/，本地生成，不入库）
python3 tools/build_fallback.py

# 结构自检
python3 tools/check_srs.py

# 建模文件 PDF：见 SRS/README.md 第 4 节
# 图渲染：bash tools/render_puml.sh / tools/render_html.sh

# Part II：主文档 + 设计模型文件 + 机检 + 打包
python3 tools/build_design.py        # 主文档（.local/deliverables/DESIGN/）
python3 tools/build_models_pack.py   # 设计模型文件
python3 tools/check_design.py        # 结构机检（PASS/WARN/FAIL）
bash tools/make_design_submission_zip.sh  # 提交包（.local/dist-design/）
```

## AI 工具使用披露

- **Idea 阶段**：Qwen3.8-Flash（Qoder 中调用）用于三页报告可视化。
- **SRS v1.x**：DeepSeek Harness 多智能体协作（deepseek-v4.1-flash）辅助起草、建模、原型与审校。
- **SRS v2.0**：同一工具链完成章节重写、图号重排、建模文件生成与独立一致性审计。
- **Part II Design**：多智能体并行调研/起草（架构、模型、需求变更、UI 方向、幻灯片材料）+ 机检；所有设计决策、事实核验、法律边界与最终文本由团队人工负责。详见 `DESIGN/src/sections/08-ai-reflection.md`。

## 说明

- 本项目为课程作业，仅用于教学与评审；产品输出为信息整理与风险提示，不构成法律意见。
- 法规引用来自《住房租赁条例》（国令第 812 号）与《民法典》公开文本；示例合同、金额与个人信息均为合成或脱敏数据。
