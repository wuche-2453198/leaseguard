# 租安 LeaseGuard · UI 原型设计规范 Design System（V2）

> 版本 2.0 · 2026-10-23 · 适用：`SRS/mockups/html/01–07*.html`、`SRS/mockups/png/01–07*.png`、SRS 第 8 章
> 本文件是第 8 章原型的实现说明；所有 token 落在 `mockups.css`，HTML 仅引用本地 CSS，离线可渲染。

## 1. 参考锁定 Reference Lock

**锁定目标：用户提供的 shadcn/ui 风格参考（「clinical blueprint on frosted paper」）。** 本次不使用 Refero MCP（当前环境未配置 `refero_*` 工具，无 CLI/MCP 入口）；用户给出的 style reference 作为唯一视觉源，不再叠加其它方向，不做「平均化」。

### 1.1 直接来自参考（不改变语义）

| 维度 | 锁定值 |
|---|---|
| 画布 / 纸面 / 侧栏 | `#f5f5f5` / `#ffffff` / `#fafafa` |
| 墨色 / 次级墨色 / 灰 | `#0a0a0a` / `#171717` / `#737373` |
| 细线 | `#e5e5e5` |
| 破坏色 | `#e7000b`（只用于删除、禁用等破坏/错误语境） |
| 字体 | Geist（替代 Inter）；字重 400/500/600 |
| 字号 | 12 / 13 / 14 / 16 / 18 / 24 / 30 / 36 / 48 |
| 行高 | 1.1 / 1.11 / 1.2 / 1.33 / 1.43 / 1.5 / 1.56 / 1.63 |
| 字距 | display −0.05em、subheading −0.025em、caption +0.05em |
| 圆角 | 交互 18px（按钮/输入/徽章）、容器 24px、嵌套 10px、小件 6px |
| 阴影 | 卡片 `0 0 0 1px rgba(23,23,23,.05), 0 1px 3px rgba(0,0,0,.1), 0 1px 2px -1px rgba(0,0,0,.1)`；按钮无阴影 |
| 间距 | 4px 基数；常用 8/12/16/20/24/48；卡片内边距 20px |
| 结构 | 侧栏 `#fafafa` 一步之差；卡片白底 + 1px hairline + 轻阴影；主按钮黑底白字；次按钮 `#f5f5f5`；Outline 透明 + hairline；输入 `#f5f5f5` 无边框、focus hairline 环；Badge 三种（solid/soft/outline）胶囊 |
| 图标 | 细线线性图标，16/20px，`currentColor` |

### 1.2 我的适配判断（非参考直接给出，需人工评审）

1. **产品化布局**：参考是组件库展示页，本产品改为「240px 侧栏（案件上下文 + 模块/流程）+ 1280px 主内容」，以承载 7 屏任务流；侧栏语义取自参考的 Sidebar Surface。
2. **中文排版**：Geist 不含中文字形，字体栈为 `Inter/Geist → -apple-system → PingFang SC`，拉丁与数字保持几何感，中文回落苹方；正文 14px、文档阅读 16px，不低于参考的 14px 下限。
3. **风险等级的单色表达**：参考明确红色只属于破坏/错误语境，因此风险等级不用彩色：高风险=实心深色 badge、中风险=浅灰 badge、低风险=outline badge；等级含义同时由文字承载，不依赖颜色。
4. **破坏色保留给真实破坏动作**：`#e7000b` 只出现在「A3 禁用」与「申请删除数据」两处，不用来装饰风险。
5. **数据密度**：参考 density=compact，但法律文书需要可读性，因此卡片内文档区用 16px/1.63，列表用 14px/1.43，统计数字用 36–48px 形成版面锚点。
6. **A0–A3 与安全边界**：作为产品特有能力，在 07 屏以等级表 + 动作授权表 + 人工交接条件呈现，不为了「好看」弱化。

## 2. Token

### 2.1 颜色

```css
--color-canvas:#f5f5f5; --color-paper:#ffffff; --color-surface-alt:#fafafa;
--color-ink:#0a0a0a; --color-ink-soft:#171717; --color-mid-gray:#737373;
--color-hairline:#e5e5e5; --color-ember:#e7000b;
```

- 60-30-10：中性层（canvas/paper/hairline）约 80%，文字层级约 15%，语义色（ember）< 1%。
- 不使用渐变、彩色阴影、第二种强调色；风险等级不使用 ember。

### 2.2 字体与字阶

| Token | 字号 / 行高 / 字距 | 用途 |
|---|---|---|
| `--text-caption` | 12 / 1.33 / +0.6px | 统计标签、表头、元信息（中文不受 uppercase 影响，保留字距节奏） |
| `--text-body` | 14 / 1.43 | 正文、按钮、列表 |
| `--text-body-lg` | 16 / 1.5 | 页面描述、卡片标题、文档正文 |
| `--text-subheading` | 18 / 1.56 | 文档小节标题 |
| `--text-heading-sm` | 24 / 1.33 / −0.6px | 二级标题 |
| `--text-heading` | 30 / 1.2 / −0.75px | 长页面标题（风险卡详情） |
| `--text-heading-lg` | 36 / 1.11 / −0.9px | 页面主标题 |
| `--text-display` | 48 / 1.1 / −2.4px | 统计数字（42%、¥3,000、48s） |

- 字重只用 400 / 500 / 600；数字一律 `font-variant-numeric: tabular-nums`。
- 文档正文（合同原文）使用 16px/1.63；不使用衬线体，保持参考的几何无衬线语气。

### 2.3 间距、圆角、阴影

- 间距：4px 基数；页面左右 40px；卡片间距 24px；卡片内边距 20px；元素间距 8px。
- 圆角：按钮/输入/徽章 18px；卡片 24px；嵌套块 10px；小图标/缩略图 6px。
- 阴影：仅卡片使用参考的叠加阴影；按钮、输入、徽章无阴影。

### 2.4 动效

- hover/press/focus 120ms；展开/切换 200ms；`ease-out`；不做位移、缩放、弹跳。
- 进度条宽度过渡 200ms；`prefers-reduced-motion: reduce` 时全部降为 0ms。

## 3. 页面骨架

```
.app
├── aside.sidebar (240px, #fafafa)
│   ├── brand（Page Shield logo + 租安 LeaseGuard / 案卷工作台）
│   ├── case-box（当前案件：编号/房源/押金/租期）
│   ├── nav（合同审查 / 入住存证 / 退租核算 / 争议材料 / 授权与边界）
│   ├── 流程步骤（done / active）
│   └── user footer
└── main (padding 40px, 内容宽 1280px)
    ├── topline（面包屑 + 状态 + 快捷动作）
    ├── pagehead（标题 36px + 描述 16px + 主/次按钮）
    └── content（统计块 + 卡片网格，gap 24px）
```

- 卡片结构：`card-hd`（20px 内边距，标题 16/500）→ `card-bd`（内容）→ `card-ft`（hairline 顶线 + 操作）。
- 统计块**不放进卡片**：12px 大写标签 + 48px/600 数字 + 14px 灰色说明，靠字阶建立层级（参考的 Stat Block）。

## 4. 组件规范

| 组件 | 规格 |
|---|---|
| 主按钮 | 黑底 `#0a0a0a`、白字 `#fafafa`、18px 圆角、高 36px、14/500、无阴影 |
| 次按钮 | `#f5f5f5` 底、墨色字；Outline：透明底 + 1px hairline；Quiet：无底无框 |
| 破坏按钮 | 仅文字 ember，无底色；hover 浅红底 |
| Badge | 22px 高、18px 圆角、12/500；Solid=`#171717`+白字；Soft=`#f5f5f5`+墨字；Outline=透明+hairline |
| 输入/搜索 | `#f5f5f5` 底、18px 圆角、高 36px、无边框；右侧 ⌘K 提示（搜索） |
| Seg 切换 | `#f5f5f5` 容器 + 4px padding + 白色 active 胶囊（14px 圆角）+ 轻阴影 |
| 表格 | 表头 12px 大写灰字、行 14px、hairline 分隔、数字右对齐等宽；合计行加粗顶线 |
| 进度条 | 6px 高、全圆角、`#f5f5f5` 轨道 + `#171717` 填充 |
| 开关 | 36×20 胶囊，开=`#171717`，滑块白色；只读说明 |
| 文档卡 | 24px 圆角卡片，内部 16px 正文；`doc-hd`/`doc-ft` 12px 元信息 |

## 5. 七屏设计说明

| 屏 | 结构 | 关键设计点 |
|---|---|---|
| 01 收件与解析 | 4 统计块 + 上传卡 + 进度卡 + 右栏数据处置/提示 | 上传与隐私在同一张卡；五步流水可解释 180s 等待 |
| 02 风险清单 | 4 统计块 + Seg 筛选 + 搜索 + 风险行 + 右栏缺失条款/口径 | 单色徽章表达高风险/中风险/低风险；行内给条款位置与置信度 |
| 03 风险卡详情 | 合同文档卡 + 右栏批注卡 | 原文高亮 + 编号批注；依据/改法/证据分段；底部元数据 |
| 04 入住存证 | 4 统计块 + 核验表 + 右栏存证包/缺口 | 6 区域 14 项；EX 编号与哈希；状态 Badge |
| 05 押金核算 | 4 统计块 + 对账表 + 右栏时效/协商步骤 | 金额 tabular；结论 Badge（支持/部分支持/不支持/证据不足）；明确「非结论」 |
| 06 争议材料 | 材料清单 + 时间线 + 文书预览三栏 | 8/9 完整度；草稿 Badge；不代提交 |
| 07 授权与边界 | A0–A3 表 + 动作授权表 + 右栏交接/数据/审计 | A3 与删除用 ember；开关只读展示 |

## 6. 质量门（Anti-AI-slop / 设计纪律自检）

- [x] 无 indigo/violet；无第二强调色；ember 仅用于禁用与删除
- [x] 未破坏参考语义：18px 交互 / 24px 容器 / hairline 卡片 / 轻阴影 / 胶囊控件
- [x] 无渐变、无彩色阴影、无 emoji、无装饰性左边条
- [x] 卡片用于容器而非装饰（每屏卡片数 3–6 张，统计块独立）
- [x] 字阶 ≤8 档；字重 ≤600；统计数字用 48px + 紧字距
- [x] 正文 14px、文档 16px；中文行长可控；表格数字等宽右对齐
- [x] 风险等级不依赖颜色：实心/浅灰/描边 + 文字
- [x] 对比度：正文 #0a0a0a on #ffffff ≈ 20:1；灰字 #737373 ≈ 4.8:1
- [x] `prefers-reduced-motion` 已实现；hover 仅背景/边框变化
- [x] 信息完整性：置信度、阈值、规则版本、证据缺口、A0–A3、免责声明均在版面上

## 7. 渲染与更新

```bash
# 单屏渲染（1600×1000，@2x）
tools/render_html.sh SRS/mockups/html/01-upload.html SRS/mockups/png/01-upload.png 1600 1000 2

# 全量重建 SRS（图片自动嵌入）
python3 tools/build_fallback.py
```

> 本组原型为 SRS 第 8 章的可视基线；金额、合同、聊天记录均为合成示例；不构成法律意见。
