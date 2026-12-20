# #6 / #8 AI 辅助开发反思素材（前端，2026-12-20）

> 用途：为 `docs/course-map.md#part-iii` 第 6 项（Agentic Development Reflection）与第 8 项（AI Tools Reflection）提供**前端视角的事实素材**。
> 说明：以下只记录实际发生的交互与可复核的产物；成员独立复核状态已注明。

## 1. 用了什么、怎么用

| 项 | 内容 |
|---|---|
| 工具 | AI 编码助手（本会话：DeepSeek Harness / deepseek-flash 模型） |
| 参与环节 | 读仓库与契约 → 写工作规划 → 设计系统选型 → 引入 shadcn/ui → 重写三页 → 写 Playwright 用例 → 截图目检 → 证据与提交 |
| 没让 AI 做 | 未改 `contracts/`、未改 `leaseguard/` 与 `agent/`、未改需求口径与数字、未代填他人贡献 |

## 2. 产生了什么

| 产物 | 位置 |
|---|---|
| 工作规划（T1–T6） | `evidence/frontend/PLAN.md` |
| 设计选型 ADR（含备选与理由） | `evidence/frontend/UI-DESIGN-CHOICE.md` |
| 三页改版与设计系统 | `web/src/{review,ledger,materials}/*.tsx`、`web/src/index.css`、`web/vite.config.ts`、`web/components.json`、`web/src/components/ui/*` |
| 新增用例 10 条（总 13） | `web/frontend-tests/{review,ledger,materials,crosspage-narrow}.spec.ts` |
| 任务证据 6 份 + 截图 9 张 | `evidence/frontend/2026-12-20-t*.md`、`screenshots/` |

## 3. 实际出错与修正（可用于「批判性评估」）

| # | 现象 | 怎么发现 | 怎么改 | 能否复测 |
|---|---|---|---|---|
| 1 | 页面大量文字变近白、不可读 | 截图目检 | 旧 `style.css` 的 `--muted` 与 shadcn `--muted` 同名冲突 → 旧变量更名 `--muted-ink` | 截图复查、13 条用例 |
| 2 | 旧全局 `button` 规则把 shadcn 按钮/复选框染成蓝色实底 | 截图目检 | 新增 `lg-reset` 层中和 `button/textarea/input/checkbox` 的旧规则 | 截图复查 |
| 3 | 测试报 strict mode violation：同一文案被按钮与说明重复 | 跑 `test:frontend` 失败 | 改说明文案，不重复按钮名为完整子串 | 13 passed |
| 4 | `npm ci` 只装了 5 个包，缺 devDependencies | 检查 `npm ls` 与 `NODE_ENV` | 本机 `NODE_ENV=production`，临时设 `NODE_ENV=development` 重装 | 安装 78 包 |
| 5 | `isolated.py frontend` 报 Playwright `EPERM mkdir` | 运行隔离脚本 | 把 `TEMP/TMP` 指到可写的 `IMPLEMENTATION/.tmp` | 13 passed |
| 6 | e2e 启动失败：端口 5170 被占用 | Playwright webServer 报错 | 查出是 «DAREU Music Plug» 占用，结束该进程后通过 | 5 passed |
| 7 | 新写的 materials 用例超时 | 调试脚本打印 | 点「组装材料」后没等 checkbox 出现就 `all()`，补 `toHaveCount(3)` 等待 | 13 passed |
| 8 | 375px 下长原句可能溢出 | 走查 | 原句 / 预览加 `break-words`（pre 用 `whitespace-pre-wrap`） | 溢出 0（三页） |

## 4. 对工具的评价（#8 视角）

**有用的地方**
- 大量样板代码（shadcn 组件、Tailwind 配置、测试骨架）与仓库检索，明显缩短「读契约 → 改页面 → 写测试」的循环；
- 能先给候选与取舍（设计选型 ADR），再由人工拍板；
- 出错时能顺着测试失败与截图定位（如变量冲突、strict mode）。

**局限与风险**
- 环境假设不可靠：`NODE_ENV=production`、临时目录权限、端口占用，AI 需要实际跑命令才知道；
- 视觉问题（文字颜色、按钮形态）**必须靠截图目检**，自动化断言不覆盖；
- 容易在说明文案里重复关键按钮文字，触发 Playwright strict mode；写测试时要按 role/text 约束；
- 不会主动知道「不能改契约 / 不能代填贡献」，需要人（`AGENTS.md`、分工表）持续约束；
- 未接入真实模型与真实用户，任何「更好用 / 更准确」的判断都还没有证据支撑。

## 5. 人工复核状态

- 自动化：`test:frontend` 13、`e2e` 5、`isolated.py frontend` 13、`ruff` 全部通过；
- **成员独立复核：未完成**（需后端、Agent 方向同事各复核一次，尤其是文案、状态推导与截图）；
- 课堂问答与反馈处置：待补充。
