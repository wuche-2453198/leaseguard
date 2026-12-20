# 增补 · 申请人工复核对所有样例可用（2026-12-20）

## 背景

原先前端模拟模式（`dev.py frontend` / `vite --mode mock`）只有「押金冲突」样例会创建 `AgentState`，
「案件助手」面板与「申请人工复核」按钮因此只在该样例出现；
而在 `all` 联调模式下**每个由文本审查建出的案件都有 Agent 状态**，申请/撤回人工复核本应处处可用。

## 改动

| 文件 | 内容 |
|---|---|
| `web/mock.ts` | 非 `conflict` 样例建案时同样附上最小 `AgentState`（`status: ready`、`reasonCode: fixture`、`todos: []`、`steps: []`、`remainingSteps: 6`），与 `all` 模式对齐 |
| `web/frontend-tests/handoff.spec.ts`（新增） | 标准合同 → 审查 → 「案件助手」可见 → 「申请人工复核」→ 状态「排队中 · 租客申请 · 未对外分享」→ 「撤回复核」→ 「已撤回」→ 按钮恢复为「申请人工复核」 |

不改契约、不改后端；`mock-agent.ts` 的 `request_handoff` / `withdraw_handoff` 回放本来就支持任何带 `agent` 的案件。

## 结果

| 命令 | 结果 |
|---|---|
| `npm run build` | 通过 |
| `npm run test:frontend` | **14 passed**（新增 1 条） |
| `npm run e2e` | **5 passed** |
| `uv run --locked python scripts/isolated.py frontend` | **14 passed** |
| 375px 溢出 | 0 |

截图（`screenshots/`）：`handoff-before.png`（面板出现、可申请）、`handoff-requested.png`（排队中）、
`handoff-withdrawn.png`（已撤回）、`handoff-requested-375.png`（窄屏）。

## 边界

- 后端独立模式（`a` / `b` / `c` / `backend`）的固定样例快照没有 `AgentState`，本次未改（需后端支持）；
- 顾问「接单 / 回填」仍只在后端测试里用注入事件验证，没有真实顾问工作台；
- 「未对外分享」「A3 永久禁用」等口径不变。
