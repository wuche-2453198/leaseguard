# 前端 UI 重新设计（2026-12-20 · UI 2.0「纸墨 · 薄荷」）

> 目标：在上一版 shadcn/ui 基础上升级整体视觉与信息层级，让三页工作台与人工复核工作台看起来更统一、更轻、更有“产品感”。
> 本次只改前端样式与布局，**不改契约、不改后端、不改文案语义**。

## 1. 网上参考（本次检索结论）

| 来源 | 借鉴点 |
|---|---|
| [shadcn/ui](https://ui.shadcn.com/) | 组件体系与 token 化主题；圆角卡片、细边框、中性底 + 单一强调色 |
| [Linear](https://linear.app/) | 信息密度克制、编号步骤、状态用色点/徽标而非大面积色块 |
| [Stripe Dashboard](https://stripe.com/) | 金额与状态的层级：大数字 + 小标签 + 明细折叠区；风险/异常用浅底色条 |
| [Documenso](https://github.com/documenso/documenso) | 文档流程类产品的“流程步骤 + 右侧预览”结构（开源 DocuSign 替代） |
| [AdminLTE · 10 Best SaaS Dashboard Design Examples & Trends (2026)](https://adminlte.io/blog/saas-dashboard-design-examples/) | 2026 年仪表盘趋势：低对比背景、留白、清晰的分区卡片、强调色收敛 |
| [Lexona · Legal Dashboard](https://monsterone.com/admin-templates/lexona-ai-powered-legal-farm-management-dashboard-o566752/) | 法务类后台的配色沉稳感与信息分区 |

取舍后的方向：**「纸墨 · 薄荷」**——浅绿灰纸面 + 深墨文字 + 松石绿（emerald）单一主色，保留原有“合成数据 / 不构成法律意见”的克制气质，避免前一版偏冷的海军蓝 + 默认蓝按钮的模板感。

## 2. 设计 Token（`web/src/index.css`）

| 角色 | 值 |
|---|---|
| 画布 background | `#f4f7f4`（浅绿灰纸） |
| 卡片 card | `#ffffff` |
| 墨 foreground | `#16241f` |
| 次文字 muted-foreground | `#5c6f68` |
| 主色 primary | `#1f6f5c`（悬停更深） |
| 浅底 accent | `#e4f1ea`（文字 `#145243`） |
| 线 border / input | `#dbe5df` / `#cbd9d2` |
| 风险色 | 命中：红 `red-50/200/900`；待复核：琥珀；未命中：绿 |
| 圆角 | `--radius: 0.85rem`，卡片 `rounded-2xl`，按钮 `rounded-xl` / `rounded-full` 芯片 |
| 字体 | Geist Variable + PingFang SC / Microsoft YaHei / Noto Sans SC 回退 |
| 图标 | lucide-react（统一 1.5–2px 线宽） |

## 3. 页面级改动

| 页面 | 之前 | 现在 |
|---|---|---|
| 全局壳 | 深海军蓝顶栏、旧 `style.css` 的 tab/按钮/标题样式 | 浅色毛玻璃顶栏（`AppHeader`）+ 圆角品牌标；模式徽标、顾问工作台、接口文档；页脚统一 |
| 步骤导航 | 旧 CSS 下划线 tab | **三张步骤卡**：编号/图标 + 标题 + 一句说明；完成步骤显示 ✓；当前步骤浅绿底 + 绿边 |
| 案件信息条（Progress） | 纯文字行 | 圆角信息条 + 胶囊案件号 + 状态 + 右侧「另开同案 / 刷新案件 / 新建」图标链接 |
| 审查页 | 两栏基本卡片 | 图标化卡片头；样例胶囊按钮；风险横幅（图标 + 标签 + 规则版本 + 含义）；触发原句引用条；押金大数字 + 原句；缺押金/待复核告警 |
| 核算与补证页 | 表格 + 明细 + 区间 | 更轻的扣款表（表头小写 tag、支持度胶囊、右对齐是否扣减）；计算明细块；**应退区间大数字 + 区间位置条**；补证照片与告警卡片 |
| 材料页 | 卡片 + 3 勾选 | 一致的卡片头；逐项核对提示；只读预览带工具条；版本 / 缺口 / 去向 / 通道四格信息；主按钮 `h-11` |
| 案件助手（AgentPanel） | 旧 `agent.css` + 蓝色软按钮 | 浅绿强调面板；状态行 + 右对齐操作；先选金额的卡片式单选；顾问回填与采纳/不采纳按钮 |
| 顾问工作台 | 旧 CSS 单列 | 新顶栏 + 两列响应式卡片网格（`xl:grid-cols-2`）；状态/过期/超时徽标；回填与接单按钮统一；错误提示块 |
| 旧样式文件 | `style.css`、`agent.css` 并存在 `legacy` 层 | **全部删除**，只保留 Tailwind + shadcn；`index.css` 不再有 `legacy` / `lg-reset` 层 |

## 4. 测试兼容处理

- 所有测试依赖的 role / 文案 / 元素都保留（`审查合同`、`前往押金核算 →`、`计算返还区间`、`材料草稿 v1`、`已确认核算 v1`、`blockquote`、`pre`、`data-slot="card"` 等）。
- 步骤卡说明原先写成「计算返还区间」，会与页面按钮同名造成 `getByText` strict mode 冲突 → 改为「核扣款 · 估算应退区间」。
- `frontend-tests/advisor.spec.ts` 改为按案件号（`#<short>`）定位卡片，避免并行测试共享 mock 内存队列时误点其它案件。
- 顶栏模式徽标在 `sm` 以下隐藏（仍保留唯一元素），避免 375 宽度拥挤；桌面测试仍能看到「前端独立开发 · 模拟接口」。

## 5. 验证

| 命令 | 结果 |
|---|---|
| `npm --prefix web run build` | ✅ 通过（tsc + vite） |
| `npm --prefix web run test:frontend` | ✅ **15 passed** |
| `npm --prefix web run e2e` | ✅ **6 passed** |
| `uv run --locked python scripts/isolated.py frontend` | ✅ **15 passed**（exit 0） |
| 375px 四页横向溢出 | 0 / 0 / 0 / 0（审查 / 核算 / 材料 / 顾问） |

截图（`evidence/frontend/screenshots/`）：`ui2-home.png`、`ui2-review.png`、`ui2-ledger.png`、`ui2-ledger-confirmed.png`、
`ui2-materials.png`、`ui2-advisor-queue.png`、`ui2-advisor-answered.png`、`ui2-tenant-answer.png`、`ui2-tenant-adopted.png`、
`ui2-review-375.png`、`ui2-ledger-375.png`、`ui2-materials-375.png`、`ui2-advisor-375.png`。

## 6. 边界

- 未接入真实账号/主题切换；深色 token 保留但未做切换入口；
- 只改视觉与布局，没有改变任何接口、状态机或数据口径。
