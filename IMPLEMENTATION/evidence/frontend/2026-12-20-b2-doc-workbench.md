# B2 文档审阅台 · 前端实现记录（2026-12-20）

> 用户确认「B2 方案」（文档审阅台 + 左栏三步骤 + 进入过渡界面 + 配图）后，在 `web/` 实现进 React 应用。
> 本文件记录落到真实前端后的取舍、改动、验证与遗留；设计过程见 [2026-12-20-ui-redesign.md](2026-12-20-ui-redesign.md) 与 [UI-DESIGN-OPTIONS.md](../../web/UI-DESIGN-OPTIONS.md)。

## 1. 用户确认后的默认取舍

样稿阶段留下的 4 个问题，在没有进一步指定时按以下默认落地：

| 问题 | 本次实现 |
|---|---|
| 入口大图 | 保留钥匙图作进入界面主图；客厅图作小贴士缩略图 |
| 过渡出现时机 | 每个浏览器会话首次打开根路径 `/` 展示一次；`?case=` 深链接与 `?advisor=1` 直接进工作区；侧栏「重播进入动画」与顶栏「返回入口页」可重放；会话标记在 `sessionStorage`（`lg-entered`） |
| 配图路线 | 接受 Pexels 素材，图片放 `web/public/media/`，页面上保留作者署名与「装饰示意图，非案件证据」；来源与许可写入 `web/public/media/CREDITS.md`。合同/押金/意见/存证仍为合成数据，图片不参与计算 |
| 案件助手位置 | 放右侧审阅栏最上方（`AgentPanel` 作为 `agent` 传入三个视图，依次为 案件助手 → 审阅意见/补充存证/材料草稿）；左栏只放流程、当前案件与底部入口 |

## 2. 实现要点

### 2.1 进入界面与过渡（`src/Entry.tsx` + `src/main.tsx`）

- 首屏：左侧钥匙实景图（`/media/entry-keys.jpg`）带渐变遮罩 + 品牌/引语卡/署名；右侧暖纸底：宋体大标题「把押金的事，说清楚。」、三步骤导读、主 CTA、小贴士卡（`/media/entry-living.jpg`）。
- 点击「进入案件工作台 →」：状态 `entry → leaving`；入口放大淡出 + 深绿幕布自下而上（约 0.55s）→ 0.56s 时挂载工作区并写 `sessionStorage` → 约 1.0s 幕布向上退场 → 1.6s 移除幕布。测试钩子：`data-testid="entry"`、`data-testid="entry-curtain"`。
- 进入界面期间不渲染工作区 DOM（避免被遮挡的按钮/文案参与测试与可访问性）；过渡期间两者并存，`leaving` 态入口带淡出类。
- 若 `?case=...` 已在 URL 中（分享链接/刷新案件页）直接进工作区，不强制看入口。

### 2.2 工作区壳（左侧栏 + 顶栏）

- 左栏 244px：品牌 → 案件流程（仅 `info.mode === "all"` 展示 01/02/03 三个步骤按钮，当前项浅绿底 + 左侧绿条，完成项显示 ✓）→ 当前案件卡（`Progress`：样例号、存证/下一步、另开同案 ↗ / 刷新案件 / 新建）→ 底部入口（人工复核工作台 / 重播进入动画 / 接口文档）。
- 顶栏：面包屑「案件 / 当前步骤」+ `合成数据 · 未对外分享` + 运行模式徽标（`前端独立开发 · 模拟接口` / `全流程联调` / `A · 独立开发` 等）+「返回入口页」。
- 单模式开发服务器（`dev.py a/b/c/agent/backend`）不展示三个流程步骤，只保留品牌、案件卡与底部入口，避免点进不存在的场景。
- 固定状态栏与错误横幅保留：`role="alert"` 错误、`重新读取案件` 链接、`旧操作已停用` 提示、`前往押金核算 →` / `前往争议材料 →` 主按钮均未改文案。

### 2.3 三页改为「文档纸 + 右侧意见栏」

| 页面 | 左（文档区） | 右（意见栏） |
|---|---|---|
| 合同审查 `review/Review.tsx` | 样例胶囊 + 宋体合同纸（**仍是可编辑 textarea** `#contract`，带 `合成合同文本` 标签与 `回到文本输入修改` 聚焦逻辑）+ 审查按钮 | 案件助手 → 审阅意见卡（规则版本、风险色条、待复核提示、触发原句、押金大数字与原句、缺押金告警/回到文本输入修改）→ 标注说明 |
| 押金核算 `ledger/Ledger.tsx` | 扣款核对卡：合同押金与原句、三行扣款表（支持度胶囊/是否扣减）、计算明细（原公式文本）、参考区间大数字 + 位置条、计算/确认/已确认按钮 | 案件助手 → 补充存证卡（合成地板旧照 `/api/v1/sample-photo`、已核对勾选、归档入住旧照、补证后旧确认已失效） |
| 争议材料 `materials/Materials.tsx` | 确认清单：区间摘要、未就绪 `blockquote` 引导、`组装材料 vN`、三项逐项核对、`确认并下载 TXT`、下载完成提示 | 案件助手 → 材料草稿（材料草稿 vN、核算版本/证据缺口/文件去向/材料通道、只读 `<pre>` 预览） |

- 合同审查没有用只读纸张取代输入框：保留"可编辑的纸"与既有 `回到文本输入` 行为；风险原句/押金原句通过右侧意见与原句框呈现（不在 textarea 里做高亮叠层）。
- 颜色与字体：`index.css` 切换为 B2「纸墨 · 松绿」token（暖纸 `#f4f1ea`、纸面 `#fffdf9`、墨 `#20211f`、松绿主色 `#2f5d50`、线 `#e4dfd3`），宋体栈用于进入标题、合同纸与引文；进入/幕布/侧栏/纸张等样式在 `@layer components` 内，Tailwind 工具类仍可覆盖。
- 人工复核工作台 `advisor/AdvisorWorkbench.tsx` 仍用 `AppHeader`，只随 token 变暖；其卡片与队列交互未改。
- 真实前端不再保留旧的 `style.css` / `agent.css`（上次 UI 2.0 已删除），入口/侧栏/纸张样式全部在 `index.css` 的组件层。

### 2.4 图片

| 用途 | 文件 | 来源 / 署名 |
|---|---|---|
| 进入主图 | `web/public/media/entry-keys.jpg` | Pexels 29871187 · Jakub Zerdzicki |
| 进入小贴士 | `web/public/media/entry-living.jpg` | Pexels 35822328 · Lydia Griva |
| 核算补充存证 | `/api/v1/sample-photo`（项目已有合成样例） | 项目内部；页面标「合成样例照片（系统自带，非真实证据）」 |

许可与候选清单见 `web/public/media/CREDITS.md`（Pexels License：免费使用、不要求署名、不得单独转售原始图）。

## 3. 测试改动

- 新增 `web/enter.ts`：`enter(page)` 等待首屏出现（若同一页面会话已进入过则直接返回），点「进入案件工作台」并等入口卸载、幕布隐藏。
- 既有 8 个前端 spec 与 3 个 e2e spec、`agent-check.ts` 在 `goto("/")` 后统一调用 `enter(page)`；深链接（`?case=...`）与顾问页（`?advisor=1`）不经过入口，保持原样。
- 新增 `frontend-tests/entry.spec.ts`：进入界面元素（标题/图片/CTA）、点击后幕布出现 class、入口卸载、幕布隐藏、侧栏三步骤与 `aria-current`、重播动画再次进入。
- 未改接口契约、后端、Agent 与 mock 数据逻辑。

## 4. 验证

| 命令 | 结果 |
|---|---|
| `npm --prefix web run build` | ✅ 通过 |
| `npm --prefix web run test:frontend` | ✅ **16 passed**（15 旧 + entry） |
| `npm --prefix web run e2e` | ✅ **6 passed**（all / a / b / c 四模式） |
| `uv run --locked python scripts/isolated.py frontend` | ✅ **16 passed**（exit 0） |
| 375px 截图（进入/审查/核算） | 溢出 0 / 0 / 0 |

真实前端截图（`evidence/frontend/screenshots/`）：

- `b3-entry.png`、`b3-transition.png`、`b3-review.png`、`b3-review-result.png`、`b3-ledger.png`、`b3-ledger-confirmed.png`、`b3-materials.png`、`b3-advisor.png`、`b3-advisor-answered.png`
- `b3-entry-375.png`、`b3-review-375.png`、`b3-ledger-375.png`

## 5. 边界与遗留

- 入口按 `sessionStorage` 每会话只出现一次；未做 `prefers-reduced-motion` 降级（`prefers-reduced-motion` 用户仍会看到约 1.6s 过渡与幕布动画）→ 后续可加；未做首帧 SSR / 懒加载占位。
- 配图为 Pexels 实景素材（装饰示意），不是合成图片；如课程严格要求"全部合成素材"，替换 `web/public/media/` 两个文件即可，布局不需要动。图片不进入任何案件数据/证据流程。
- 左栏三步骤只在 `info.mode === "all"` 时出现；单模式开发页仍是一页一场景。
- 右侧审阅栏在 1080px 以下变 330px；900px 以下整栏堆叠到文档下方（375px 已验证溢出 0）。
- 没做真正的"文档内联高亮"（textarea 内无法直接标注），高亮/原句仍在右侧意见栏；如需要可后续改为只读纸张 + 编辑切换。
