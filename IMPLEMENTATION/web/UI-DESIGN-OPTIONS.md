# 前端 UI 设计方案候选（2026-12-20）

> 背景：上一轮 UI 2.0「纸墨 · 薄荷」主要换了色板和卡片圆角，用户希望看到**结构/范式上不同**的优质界面方向，再选定一个来实现。
> 本文给出 4 套来自公开产品/设计系统的方向，每套都有静态样稿（审查页，1440×900）。样稿 HTML 在
> [`evidence/frontend/ui-options/`](../evidence/frontend/ui-options/)，截图在
> [`evidence/frontend/screenshots/options/`](../evidence/frontend/screenshots/options/)。
> **样稿只是方向示意，尚未接入现有页面/测试。**

## 一览对比

| | A · Linear 暗色指挥台 | B · 文档审阅台 | C · Geist 极简黑白 | D · 温暖消费级卡片 |
|---|---|---|---|---|
| 参考产品 | Linear | Documenso · Stripe | Vercel Geist · shadcn | Airbnb · Avail |
| 结构骨架 | 左侧固定侧栏 + 主区双栏 | 合同纸 + 右侧批注面板 | 超大白底 + 细线分区 | 圆角大纲 + 卡片网格 |
| 视觉气质 | 专业、冷静、工具感 | 法律/文档、可信、阅读感 | 干净、克制、设计感 | 亲和、温暖、导览感 |
| 桌面信息密度 | 高 | 中 | 低-中 | 中 |
| 移动端友好度 | 中（侧栏要收） | 中（文档+面板堆叠） | 高 | 最高 |
| 改造成本 | 高（侧栏+暗色 token+全组件） | 高（三页合并成工作区+正文高亮） | 中（排版/间距/线条，不动数据） | 高（新卡片体系+图片+全组件） |
| 测试兼容性 | 中（文案不变，导航结构变） | 低-中（三页合并需重排） | 高（只用现有 DOM 文本） | 中 |
| 最大风险 | 暗色对租房用户偏冷；评审偏浅色 | 需要从 `review.clauseRef` 回找正文范围高亮 | 像 landing page，产品感弱 | 法律场景可能显得过轻快 |

## 方案 A · Linear 暗色指挥台（高密度 / 键盘优先）

- 参考：[Linear 新 UI 发布说明](https://linear.app/changelog/2024-03-20-new-linear-ui)、[Linear 设计规范条目](https://github.com/feimacode/open-design-agent-kit/blob/f99b3caeb91b7410d54610f3a2e41744adfccff7/packages/content/assets/open-design/design-systems/linear-ios/DESIGN.md)
- 骨架：236px 固定侧栏（流程 01/02/03 + 当前案件 + 人工复核/新建）→ 顶栏（面包屑、状态胶囊、⌘K 提示）→ 双栏内容卡（合同文本 / 审查结果）→ 底部键盘提示。
- 视觉：深炭 `#0f1115`、面板 `#15171d`、1px 描边 `#24262e`、唯一强调色蓝紫 `#7c8cff`、小圆角 8–10px、13px 基准、风险红点+低饱和红块、等宽版本号。
- 交互差异：导航常驻侧栏；案件信息在侧栏；主区信息密度最高；键盘优先（样稿是静态示意，⌘K 未实现）。
- 优点：最像专业效率工具，演示冲击力强，高密度。
- 缺点：暗色与"租房/合同审查"的亲和感相冲突；评审/打印偏好浅色；改造面最大。
- 适合：想强调"专业工具 / 效率"、评审偏技术向。

![方案 A 样稿](../evidence/frontend/screenshots/options/option-a-linear.png)

## 方案 B · 文档审阅台（Doc-centric）

- 参考：[Documenso（开源文档签署）](https://documenso.com/blog/introducing-advanced-signing-fields)、[Documenso GitHub](https://github.com/documenso/documenso)、[Stripe Apps 样式指南](https://docs.stripe.com/stripe-apps/style?locale=fr-FR)
- 骨架：顶部细导航（品牌 + 步骤 tabs）；主体左 70% 是「合同纸」（宋体正文、页码、风险条款 `mark` 高亮、页脚合成声明），右侧 390px 粘性「审阅意见」面板（风险注释条、触发原句、押金大数字、原句、下一步 CTA、样例胶囊）；把审查/核算/材料做成同一工作区里的面板切换。
- 视觉：暖纸 `#f4f1ea`、象牙纸面 `#fffdf8`、墨 `#20211f`、深松绿主色 `#2f5d50`、极少强调色，风险用左侧色条 + 浅红块，正文衬线、控件无衬线。
- 交互差异：以文档为主角，意见像批注一样挂在右侧；"确认并进入押金核算"推进；阅读感最强。
- 优点：与业务最贴合（看合同→批注→核算）；评审一眼能懂"这是合同审查"；视觉气质与法律场景最匹配。
- 缺点：需要把三页合并成共享工作区（路由、状态、测试都要动）；正文高亮需要把 `clauseRef` 回定位到文本范围（文本与定位失败时要降级为不高亮）；窄屏下文档+面板会很长。
- 适合：想强化"合同审查"这个核心价值，偏产品业务向。

![方案 B 样稿](../evidence/frontend/screenshots/options/option-b-doc.png)

## 方案 C · Geist 极简黑白（大留白 / 编辑感）

- 参考：[Vercel Geist](https://vercel.com/geist/introduction)、[shadcn/ui](https://ui.shadcn.com/)、[Creative Tim hairline KPI](https://www.creative-tim.com/ui/block/kpi-agency-minimal)
- 骨架：顶部仅文字导航（审查 / 核算 / 材料）；超大标题 44px + 说明 + 细线；双栏（左合同输入，右结果，右栏顶部 1px 黑线）；底部三格说明栏 + 页脚；无阴影/渐变/色块背景。
- 视觉：纯白 `#fff`、近黑 `#0a0a0a`、线 `#e5e5e5`，蓝色只用于风险三角；大数字 46px tabular；等宽编号。
- 交互差异：阅读顺序更像文档站；按钮 44px；减少卡片、用线条与留白分区。
- 优点：最干净耐看、资产最少、改动集中在排版；不依赖新数据。
- 缺点：应用感偏弱、页面更长、风险提示不如色块醒目；可能被觉得像 landing page。
- 适合：想走"高级极简 / 设计感"、不想大改交互。

![方案 C 样稿](../evidence/frontend/screenshots/options/option-c-geist.png)

## 方案 D · 温暖消费级卡片（Airbnb / 贝壳风格）

- 参考：[Airbnb 设计规范条目](https://github.com/devin-axis/ipollowork/blob/2ed540bb2eb6f69c26ef960f3aaa4e2badcc217b/apps/app/src/react-app/domains/session/design/design-systems/design-systems/airbnb/DESIGN.md)、[Avail 房东 App 评测](https://landlordmethod.com/blog/avail-review/)、[TurboTenant 评测](https://www.credaily.com/reviews/turbotenant-review/)
- 骨架：顶部胶囊 tabs；大号友好标题（"先看看这份合同"）；横向圆角步骤条；两列 26px 大圆角卡片（输入 / 结果），圆角方形图标；风险为浅红圆角条；押金卡旁带圆角证据缩略图；下方「下一步」「需要人帮忙？」两张推荐卡。
- 视觉：暖米 `#fffaf3`、白卡、墨 `#2b2118`、赤陶 `#c75b3a` 主色、森林绿 `#2f7a5b` 辅助、浅粉风险 `#fbeae5`，柔阴影、大圆角。
- 交互差异：更导览式（步骤条、推荐卡、帮助入口），移动优先，门槛最低。
- 优点：租房用户最亲和、移动端最好、非技术评审易接受。
- 缺点：暖橙+大圆角对法律风险场景可能偏"轻快"；专业感弱于 B/C；需要更多图片素材（现有只有一张合成地板照，且必须保持"合成"标识）。
- 适合：想走"消费级 / 亲民"路线或重视易用性和移动端。

![方案 D 样稿](../evidence/frontend/screenshots/options/option-d-warm.png)

## 如果让我推荐

- **首选 B（文档审阅台）**：它是唯一一个从"结构"上回答"我们为什么做这个产品"的方向——合同在左、审阅意见在右，评审和用户都能一眼看懂；同时气质与法律场景匹配，不是简单换色。代价是三页合并与正文高亮，工作量最大。
- **次选 A（Linear 暗色）**：视觉冲击最强、最有"专业工具"感，但暗色与租房场景略冲突，且工作量同样大。
- **C** 是低成本、干净耐看的折中；**D** 最适合移动端和"亲民"叙事。

选定后按对应方向重做四页（审查 / 核算 / 材料 / 顾问工作台）与案件助手，并保持现有测试文案与交互契约不变，重新跑 `build`、`test:frontend`、`e2e`、`isolated.py frontend` 与 375px 溢出检查。

---

## B2 深化（2026-12-20 · 在 B 基础上调整，待审核）

按「**B 的基础上，把上面三个移到左栏，再在网上寻找可以放进前端界面的图片，再加一个网页进入过渡界面**」做的样稿：

- 样稿 HTML：[`evidence/frontend/ui-options/b2-entry.html`](../evidence/frontend/ui-options/b2-entry.html)（自包含 CSS/JS，图片在 `ui-options/assets/`）
- 截图（`evidence/frontend/screenshots/options/`）：`b2-entry.png`、`b2-transition.png`、`b2-workspace.png`、`b2-ledger.png`、`b2-materials.png`、`b2-entry-375.png`、`b2-workspace-375.png`

### 相对 B 改了什么

| 点 | B 原样稿 | B2 |
|---|---|---|
| 三步骤位置 | 顶部 tabs | **左侧固定栏**：01 合同审查 / 02 押金核算 / 03 争议材料（当前项浅绿底 + 左侧绿条，下面挂当前案件与进度） |
| 进入体验 | 无 | **首屏进入界面**：左图（手握钥匙）右文（宋体大标题「把押金的事，说清楚。」）+ 三步骤 + 主 CTA + 小贴士卡；点「进入案件工作台 →」后约 1.6s 过渡：入口放大淡出 → 深绿幕布自下而上覆盖（品牌标 + 进度线 +「正在进入案件工作台…」）→ 向上退场露出工作区；工作区可「返回入口页」「重播进入动画」 |
| 配图 | 无 | 入口主图（Pexels 钥匙图）、小贴士/提示图（Pexels 木地板客厅图）、核算页补充存证（项目自带合成地板照）；均标注「装饰示意图，非案件证据」/「合成样例照片」 |
| 工作区 | 合同纸 + 右侧审阅面板 | 延续 B 的合同纸（风险条款高亮）+ 右侧审阅面板；侧栏三步骤切换，审查/核算/材料都在同一工作区（样稿中已做三视图切换）；核算页含扣款表、区间条与补充存证 |

### 图片来源与许可

- 主图：Pexels photo 29871187（Jakub Zerdzicki）— [页面](https://www.pexels.com/zh-cn/photo/29871187/)；许可 [Pexels License](https://www.pexels.com/license/)（免费使用，不要求署名，不得单独转售原图）。
- 小贴士图：Pexels photo 35822328（Lydia Griva）— [页面](https://www.pexels.com/photo/elegant-living-room-with-natural-light-and-cozy-decor-35822328/)。
- 存证图：项目自带合成样例 `DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg`。
- 全部图片来源、候选清单与落地注意见 [`evidence/frontend/ui-options/assets/CREDITS.md`](../evidence/frontend/ui-options/assets/CREDITS.md)。
- 这些图片**只存在 `evidence/`**，尚未进 `web/` 构建；合同/押金/意见仍是合成文本，图片不参与任何计算或证据输入。

### 待你确认的点

1. 三步骤已验证可放左栏；是否要保留「返回入口页 / 重播进入动画」入口（正式实现可只在 `sessionStorage` 首次出现进入界面）？
2. 入口大图用钥匙图（偏「拿钥匙」）还是客厅木地板图（偏「房子/地板证据」）？
3. 配图采用 Pexels 素材（需加署名/许可文件）还是换成项目自绘插画/纯合成图？
4. 审查页右侧的「合同审查」面板与左栏进度、Agent 案件助手之间的主次关系（正式实现时案件助手放在哪：右侧面板上方 / 左栏下方 / 顶部横条）？

![B2 入口页](../evidence/frontend/screenshots/options/b2-entry.png)

![B2 过渡帧](../evidence/frontend/screenshots/options/b2-transition.png)

![B2 工作区 · 审查](../evidence/frontend/screenshots/options/b2-workspace.png)

![B2 工作区 · 核算](../evidence/frontend/screenshots/options/b2-ledger.png)

### B2 已实现（2026-12-20）

用户确认后已按 B2 落到真实前端（`web/`）：

- 进入界面 + 幕布过渡：每会话首次打开 `/` 出现（`sessionStorage: lg-entered`）；`?case=` 与 `?advisor=1` 直接进工作区；「重播进入动画」「返回入口页」可重放。
- 三步骤移入左侧固定栏（仅 `mode === "all"` 显示步骤；`a/b/c` 单模式保留品牌/案件卡/底部入口）。
- 合同审查 / 押金核算 / 争议材料改为「左侧文档纸 + 右侧意见栏」；案件助手放在右栏最上方（`AgentPanel` 作为 `agent` 传入三视图）。
- 配图进 `web/public/media/`（钥匙主图、客厅小贴士，Pexels 来源与署名见 `CREDITS.md`）；存证仍用项目合成样例。
- 测试：新增 `web/enter.ts`（统一通过进入界面）与 `frontend-tests/entry.spec.ts`；结果 **16 前端 / 6 e2e / isolated frontend 16**，构建通过。
- 记录见 [`evidence/frontend/2026-12-20-b2-doc-workbench.md`](../evidence/frontend/2026-12-20-b2-doc-workbench.md)，真实前端截图：`screenshots/b3-*.png`。
