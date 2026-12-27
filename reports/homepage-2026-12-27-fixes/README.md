# 租安 LeaseGuard 宣传首页实测问题修复 · 文件说明

- **阅读入口**：[租安-LeaseGuard-宣传首页实测问题修复记录.md](./租安-LeaseGuard-宣传首页实测问题修复记录.md)
- **对应实测报告**：[../homepage-2026-12-27-user-test/租安-LeaseGuard-宣传首页实测报告.md](../homepage-2026-12-27-user-test/租安-LeaseGuard-宣传首页实测报告.md)
- **截图**：`screenshots/`（24 张：修复后桌面/移动整页、交互状态、真实工作台、Safari 实机、反例对照）
- **验收脚本**：`verify_homepage_public.py`（99 项）、`verify_homepage_routing.py`（38 项）
- **验收日志**：`logs/`

## 修复了什么

| 编号 | 修复 |
|---|---|
| HP-01 | 示例合同改为 `sampleCase` 单一数据源：第五条是合同审查的高风险条款，第六条是押金核算/争议材料/推演/Hero 共用的依据，四个标签不再打架 |
| HP-02 | 新增真实“案件列表”页 `/cases`；`查看案件列表` → `/cases`，`进入授权与数据` → `/cases/:caseId/authority`（管理员 `/admin/authority`）；主/次 CTA 落点分离 |
| HP-03 | 删除/改写首页防御性免责与“合成示例 / 非真实案件”，页脚改为版权行；法律边界保留在登录/注册页协议中 |
| HP-04 | meta 与 CSS 改为 `color-scheme: light only`；Safari 27.3.1 实机在 macOS Dark 下首页/登录页均保持浅色 |
| HP-05 | 标题 `text-wrap: balance; word-break: keep-all; overflow-wrap: anywhere` + 关键短语 `.home-nowrap`；1435/1024/768/390/360px 无拆词、无溢出 |
| HP-06 | 压缩页面与术语：1435px 6337→5614px、1024px 8975→5151px（−42.6%）、390px 10588→9119px；边界区改为 3 条正向承诺 + 折叠技术细节 |
| HP-07 | 推演解释随状态生成；未计入 ¥0 时隐藏解释句；自然损耗/缺乏依据分别表述 |
| HP-08 | `index.html` 静态补齐 title/description/OG/Twitter/canonical；新增 1200×630 `app/public/og-cover.png` |

## 验收结果

- `npm run build`：通过
- 公开首页自动验收：**99 PASS / 0 FAIL**
- 路由与 CTA 自动验收：**38 PASS / 0 FAIL**
- 真实后端只读回归：真实登录 `13912345678`「林试用」→ `/cases`（4 个案件）→ 案件总览 → 返回列表 → `/cases/:id/authority`；0 pageerror、0 console error
- Safari 实机（macOS 27.3.1 Dark · Safari 27.3.1）：首页与登录页保持浅色设计

## 重新运行验收

前置：在仓库根目录启动 Vite（`http://127.0.0.1:5173/`）；路由脚本使用 Playwright mock，不依赖后端；公开脚本用 mock 模拟未登录（真实后端存在时会使用真实 `/api/auth/me` 之外的 mock）。

```sh
# 在仓库根目录执行
python reports/homepage-2026-12-27-fixes/verify_homepage_public.py
python reports/homepage-2026-12-27-fixes/verify_homepage_routing.py
```

- 依赖：Python Playwright、本机 Chrome（脚本内路径为 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`）。
- 脚本会在 `verify-output/` 下写入最新截图与 `after-metrics.json`；`screenshots/` 是本轮归档的成品截图。
- 路由脚本的 mock 数据是合成案件，不会接触真实数据库；真实后端只读回归详见修复记录第三节。

## 重要说明

- **占位域名**：仓库暂无正式域名，`canonical`、`og:url`、`og:image`、`twitter:image` 统一使用 `https://leaseguard.example/`，上线前替换为正式域名（`app/index.html` 中有注释）。
- **Safari 关键点**：必须使用 `light only`（不是 `light`）；`light` 在 Safari 27.3.1 的 Adaptive Dark Mode 下仍会被自动反色，反例截图见 `screenshots/20a-…`。
- **范围**：工作台“授权与数据”页原有详细边界（含“永久禁用”）与登录页封面的技术表述未改动；本轮只修宣传首页及入口/路由。
- 已纳入 PR #3（`fix/usability-round3` → `main`）；`reports/homepage-2026-12-27-user-test/` 为实测报告原文，其 README 阅读入口已更新为 Markdown（HTML 单文件版归档本地，不入库）。
