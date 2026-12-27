# 租安 LeaseGuard · 导航选中态、Hero 动效与注册页修复 · 文件说明

- **阅读入口**：[租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md](./租安-LeaseGuard-导航选中态、Hero动效与注册页修复记录.md)
- **上一轮实测修复**：[../homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md](../homepage-2026-12-27-fixes/租安-LeaseGuard-宣传首页实测问题修复记录.md)
- **截图与演示**：`screenshots/`（26 张截图 + 约 14 秒交互演示 MP4/GIF：桌面/移动 Hero 与交互、导航选中态与滚动过渡中、注册页前后与滚动、Safari 实机）
- **验收脚本**：`verify_homepage_interactions.py`（本轮新增，77 项）
- **验收日志**：`logs/`（交互 77 项、公开首页 99 项、路由/CTA 38 项）
- **可复用旧脚本**：`../homepage-2026-12-27-fixes/verify_homepage_public.py`、`../homepage-2026-12-27-fixes/verify_homepage_routing.py`

## 本轮做了什么

| 用户反馈 | 修复 |
|---|---|
| 顶部导航栏加“滑到对应部分就选中”的状态 | 新增滚动驱动纸签指示器：**滚动期间逐帧连续插值、停稳后 200ms 吸附**（按用户二次反馈从 420ms 离散过渡改为跟手连续滑动）；交接带内宽度同步插值；桌面 5 项高亮、移动端抽屉金色标线；`aria-current="location"`；支持键盘、断点还原与减弱动效 |
| 首页最顶部介绍更精美的动画与可交互 UI | 入场编排（标题/文案/案卷/印章/金额/去向条分时）；“押金”朱砂 + 金色下划线；案卷线路悬停预览；扣款卡悬停高亮押金去向条；3D 倾斜 + 跟随聚光 + 文件夹视差；CTA/卖点微交互；全程尊重 `prefers-reduced-motion` |
| 注册页勾选协议后左侧一起下移 | 根因是 `.auth-story` 随 Grid 行高拉伸、`margin:auto` 把标题/封面下推；新增 `.auth-story-inner` 内层 sticky 固定在视口，外层背景仍铺满整列；760/878/390 与 Safari 实机验证左栏位置不变 |

## 验收结果

- `npm run build`：通过（`index-C8_Fz_vy.css` 151.73 kB、`index-9v1Dz5HX.js` 469.12 kB）
- 本轮交互/注册页验收：**77 PASS / 0 FAIL**
- 公开首页回归：**99 PASS / 0 FAIL**
- 路由与 CTA 回归：**38 PASS / 0 FAIL**
- Safari 27.3.1（macOS 27.3.1 Dark）实机：首页 Hero、点击导航与滚轮连续滚动后的导航选中态、注册页 sticky 均正常
- 1435px 首屏高度保持 662px；8 个宽度无横向溢出（页面总高变化见修复记录）

## 重新运行验收

前置：Vite 在 `http://127.0.0.1:5173/` 运行；脚本用 Playwright mock 登录，不写数据库；需要本机 Chrome（脚本路径 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`）。

```sh
# 在仓库根目录执行
python reports/homepage-2026-12-27-motion-nav/verify_homepage_interactions.py
python reports/homepage-2026-12-27-fixes/verify_homepage_public.py
python reports/homepage-2026-12-27-fixes/verify_homepage_routing.py
```

- 本目录脚本会写入 `verify-output/`（截图与验证产物）；`screenshots/` 为本轮归档成品。
- 修改后若运行公开/路由脚本，会在上一轮报告目录写入 `verify-output/`，不影响归档截图。

## 说明

- 本轮改动已纳入 PR #3（`fix/usability-round3` → `main`）；涉及 `HomeView.tsx`、`home.css`、`AuthView.tsx`、`styles.css` 与新增报告目录。
- 触屏不启用 3D 倾斜与聚光；`prefers-reduced-motion` 下所有动画/过渡压缩为即时状态，内容直接可见。
- 注册页只需要验证勾选协议后的布局稳定；未提交注册、未创建账号。
- 验证用 Safari 已退出；Vite / FastAPI / PostgreSQL 仍在运行。
