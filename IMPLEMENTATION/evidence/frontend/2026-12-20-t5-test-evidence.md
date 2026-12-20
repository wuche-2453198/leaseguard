# T5 · 测试与证据汇总（2026-12-20）

> 分支：`frontend` · 目标：`npm --prefix web run test:frontend`、`e2e` 全绿；证据含输入 / 命令 / 输出 / 截图。

## 最终验证结果（2026-12-20 本机复跑）

| 命令 | 结果 |
|---|---|
| `npm --prefix web run build` | ✅ `tsc --noEmit && vite build` 通过（约 2s） |
| `npm --prefix web run test:frontend` | ✅ **13 passed**（6.6–10.6s） |
| `npm --prefix web run e2e` | ✅ **5 passed**（a / b / c / all 四模式，约 35s） |
| `uv run --locked python scripts/isolated.py frontend` | ✅ **13 passed**，exit 0（仅复制前端层） |
| `uv run --locked ruff check .` | ✅ All checks passed |

> 环境备注：
> - 本机 `NODE_ENV=production` 时 `npm ci` 会省略 devDependencies → 运行前临时设 `NODE_ENV=development`；
> - `isolated.py` 的 Playwright 临时目录需在可写位置 → 运行前把 `TEMP/TMP` 指向 `IMPLEMENTATION/.tmp`；
> - 5170 端口曾被 «DAREU Music Plug» 占用，结束该进程后 e2e 通过（可重启该程序）。

## 用例清单（前端 13 条 + e2e 5 条）

| 文件 | 条数 | 覆盖 |
|---|---|---|
| `frontend-tests/standalone.spec.ts`（原有） | 2 | 内置样例、缺押金停止核算、两页补证冲突与恢复下载 |
| `frontend-tests/agent.spec.ts`（原有） | 1 | 押金待办 / 复核撤回 / 选金额后恢复核算（375px） |
| `frontend-tests/review.spec.ts`（T1 新增） | 2 | 缺押金保留风险原句 + 回到输入；待复核 ≠ 没有风险 |
| `frontend-tests/ledger.spec.ts`（T2 新增） | 3 | 6200/6500 两档区间与公式明细；缺值不按零；补证后旧确认失效 |
| `frontend-tests/materials.spec.ts`（T3 新增） | 3 | 版本/缺口/去向；刷新不保留旧勾选；过期停用与恢复引导 |
| `frontend-tests/crosspage-narrow.spec.ts`（T4 新增） | 2 | 案件链接可分享、刷新读最新；375 全流程无溢出、主按钮 ≥44px |
| `e2e/prototype.spec.ts`（原有） | 4 | A 实际文本计算 / B 缺押金暂停与换押金重算 / C 窄屏四状态 / 联调双页过期与新版下载 |
| `e2e/agent.spec.ts`（原有） | 1 | 联调模式 agent 待办与复核恢复 |

## 证据目录

```
IMPLEMENTATION/evidence/frontend/
├── PLAN.md                        工作规划（T1–T6）
├── UI-DESIGN-CHOICE.md            设计选型（shadcn/ui + Documenso 参考）
├── 2026-12-20-t1-review.md        T1 记录 + 结论
├── 2026-12-20-t2-ledger.md        T2 记录 + 结论
├── 2026-12-20-t3-materials.md     T3 记录 + 结论
├── 2026-12-20-t4-crosspage-narrow.md  T4 记录 + 结论
├── 2026-12-20-t5-test-evidence.md 本文件
├── SUMMARY-draft.md               #1 Summary 初稿（T6）
├── PROTOTYPE.md                   #3 原型运行说明（T6）
├── CONTRIBUTIONS-worksheet.md     #9 贡献汇总模板（T6，待本人填写）
├── AI-REFLECTION-material.md      #6/#8 AI 反思素材（T6）
└── screenshots/                   9 张 1440 / 375 截图
```

## 复跑命令（按顺序）

```sh
cd IMPLEMENTATION
export NODE_ENV=development          # Windows PowerShell: $env:NODE_ENV="development"
uv sync --locked
npm --prefix web ci --ignore-scripts --no-audit --no-fund
uv run --locked python scripts/isolated.py frontend
npm --prefix web run build
npm --prefix web run test:frontend
npm --prefix web run e2e
```

前置：独立服务前确认 5170–5174、8010–8013 端口空闲。
