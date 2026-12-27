# 租安 LeaseGuard · 首页接手与验证记录

**日期**：2026-12-27  
**接手状态**：另一个模型因额度中断，工具调用均未真正写入工作区；从 Antigravity 会话记录中恢复其生成的 `HomeView.tsx` 草稿，并补齐匹配的 `home.css`、路由与登录页衔接，完成构建和逐屏验收。

## 一、恢复到的进度

另一个模型已经完成的内容：

- `HomeView.tsx` 草稿（约 1210 行）：完整的长滚动首页，包含：
  1. Hero + 案件卷宗/合成示例案卷视觉
  2. 退租痛点对照（被动处境 vs 租安整理秩序）
  3. 四条线路工作台预览（合同审查 / 入住存证 / 押金核算 / 争议材料，可切换）
  4. 交互推演「张江一居室 · 2026 退租」（可切换两项扣款依据状态，实时改变参考返还区间）
  5. 租期场景（签约前 / 退租争议期 / 需要复核时）配图
  6. 深蓝区：模型审查前的三道控制、四层授权边界、数据导出与删除
  7. 常见疑问 FAQ（可展开）
  8. 收尾 CTA、页脚
- `home.css` 的三个中间草稿：类名与最终 HomeView 不一致，无法直接匹配。

另一个模型没有完成（因额度中断未落盘）：

- `HomeView.tsx`、`home.css` 未写入工作区。
- `App.tsx` 路由未接入。
- `AuthView.tsx` 没有返回首页入口。
- 没有构建/截图验收。

## 二、本次接手完成

### 1. 恢复并整理首页

- 新增 `app/src/views/HomeView.tsx`（恢复草稿，并修复以下问题）：
  - “入居时” → “入住时”；
  - “把具体案件受权给顾问” → “把具体案件授权给顾问”；
  - 移除内部授权编号 `A0–A3`，改为“仅建议 / 确认后执行 / 授权内自动 / 永久禁用”；
  - 标题“不强迫上云的模型审查，与清清楚楚的系统边界”改为“本地先审，模型可选；每一步都由你确认”；
  - 修复移动端点击导航后抽屉收起导致 `scrollIntoView` 过冲、标题被吸顶导航遮住的问题（等抽屉收起后再滚动）。
- 新增 `app/src/home.css`：按最终 HomeView 的 163 个 class 完整编写样式，延续现有品牌：
  - 米白纸张 `#f6f4ef`、纸白 `#fffdf8`、深海军蓝 `#14213d`、墨色、金色细线、朱砂印章；
  - 标题宋体（Noto Serif SC / Songti SC），正文系统无衬线，数字 DIN；
  - 案卷、证据册、文件纸、印章等视觉语言与登录封面、PDF 封面一致；
  - 响应式断点：1120 / 960 / 760 / 600px。

### 2. 路由与入口

`app/src/App.tsx`：

- `/`：营销首页（未登录显示“登录 / 注册建档”；已登录显示“进入工作台（姓名）”）。
- `/login`、`/register`：登录/注册页，支持浏览器前进后退和标签切换同步 URL。
- 登录成功后进入工作台；原有 `/cases/:caseId/:view`、`/:role/:view` 路由不变。
- `/workspace` 为已登录首页进入工作台的过渡入口，工作台加载后仍自动落到原案件路由。
- 退出登录后回到 `/` 首页。
- 未登录直接访问 `/cases/...` 仍显示登录页，登录后按原 URL 恢复。

`app/src/views/AuthView.tsx`：

- 新增 `initialTab`、`onTabChange`、`onBackHome` props；
- 左侧顶部增加“← 返回首页”按钮，复用首页的 `.auth-story-top` / `.auth-back-home` 样式。

`app/src/main.tsx`：

- 在 `styles.css` 之后引入 `home.css`，保证首页样式不被全局样式覆盖；`home.css` 中业务规则全部限定在 `.home-page` 与登录页返回按钮范围内。

## 三、验证

- `npm run build`：TypeScript + Vite 构建通过。
- Vite 5173：首页可正常打开。
- 视口回归：1435 / 1120 / 960 / 760 / 480 / 390px 下 `scrollWidth === innerWidth`，无横向溢出。
- 交互验证：
  - 四条线路 tab 切换（合同审查 / 入住存证 / 押金核算 / 争议材料）；
  - 交互推演两项扣款状态切换，参考返还区间实时变化；
  - “恢复默认示例状态”按钮；
  - FAQ 展开/收起；
  - 顶部导航锚点滚动（含吸顶导航留白）；
  - 390px 移动端菜单打开、点击导航后自动收起并正确滚动；
  - 首页“登录 / 注册建档”跳转 `/login`、`/register`，登录页“返回首页”回到 `/`；
  - 使用 Playwright 模拟 `/api/auth/me`、`/api/auth/login`、`/api/cases` 验证登录后进入工作台、已登录首页进入工作台的路由均正常。
- 说明：本机 PostgreSQL 与 FastAPI 进程在会话结束后已停止，本轮未重新拉起；登录/工作台路由用 mock 验证，首页本身不依赖后端。

## 四、截图

![首页首屏 1435](screenshots/01-首页首屏-1435.png)

![痛点对照 1435](screenshots/02-痛点对照-1435.png)

![四条线路 1435](screenshots/03-四条线路-1435.png)

![押金核算预览 1435](screenshots/04-押金核算预览-1435.png)

![争议材料预览 1435](screenshots/05-争议材料预览-1435.png)

![交互推演 1435](screenshots/06-交互推演-1435.png)

![租期场景 1435](screenshots/07-租期场景-1435.png)

![模型与边界 1435](screenshots/08-模型与边界-1435.png)

![常见疑问 1435](screenshots/09-常见疑问-1435.png)

![收尾 CTA 1435](screenshots/10-收尾CTA-1435.png)

![移动端首屏 390](screenshots/11-移动端首屏-390.png)

![登录页返回首页](screenshots/12-登录页返回首页.png)

![移动端导航菜单](screenshots/13-移动端导航菜单.png)

![移动端交互推演 390](screenshots/14-移动端交互推演-390.png)

## 五、当前改动文件

- `app/src/views/HomeView.tsx`（新增）
- `app/src/home.css`（新增）
- `app/src/App.tsx`（路由接入）
- `app/src/views/AuthView.tsx`（返回首页 / 初始 tab）
- `app/src/main.tsx`（引入 home.css）

本阶段完成后已纳入 PR #3（`fix/usability-round3` → `main`）；后续的实测修复与交互增强见 `../homepage-2026-12-27-fixes/` 与 `../homepage-2026-12-27-motion-nav/`。
