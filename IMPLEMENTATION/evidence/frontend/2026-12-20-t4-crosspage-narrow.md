# T4 · 跨页与窄屏（2026-12-20）

> 分支：`frontend` · 目标：保留案件链接、刷新读取最新状态；桌面与 375px 检查长原句 / 金额 / 下载；按钮状态以服务端结果为准。

## 做了什么

| 项 | 说明 |
|---|---|
| 案件链接与刷新 | 审查建案后 URL 自动写成 `?case=<id>&step=a|b|c`；刷新 / 另开同案都从 `/cases/{id}` 读最新快照（`history.replaceState` 已有，本次补测试固定行为） |
| 刷新后状态 | 页面不缓存计算结果，组件本地状态（packet / 勾选）在刷新后清空，必须重新组装（T3 已测） |
| 按钮状态 | 全部由服务端快照推导：`nextAction` 决定「组装 / 确认 / 重算」；`reconVersion / confirmedVersion` 决定按钮形态；`blocked` 时整页控件禁用（T1–T3） |
| 长文本 | 原句 / 押金引用 / 材料预览加 `break-words`（pre 为 `whitespace-pre-wrap break-words`），375px 不横向溢出 |
| 主按钮尺寸 | 各页主操作按钮 `h-11`（44px） |
| 测试 | 新增 `frontend-tests/crosspage-narrow.spec.ts` 2 条 |

## 验证

| 命令 | 结果 |
|---|---|
| `npm run test:frontend` | **13 passed**（含 T4 新增 2 条） |
| 375px 三页溢出 | 0 / 0 / 0（Review / Ledger / Materials） |
| 主按钮高度 | ≥ 44px（`确认并下载 TXT` 实测 44px） |

新增用例：

1. **案件链接可分享**：审查建案 → URL 带 `step=a` → 核算确认 v1 → URL 带 `step=b`；刷新后仍显示 `已确认核算 v1`；另开同案到同一 URL，读到同一案件与同一状态；
2. **375 窄屏全流程**：审查 → 核算 → 材料逐步走完，每步 `scrollWidth - innerWidth = 0`，下载按钮高度 ≥ 44px。
