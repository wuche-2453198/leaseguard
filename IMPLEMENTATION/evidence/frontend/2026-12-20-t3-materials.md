# T3 · 材料与恢复页改版（2026-12-20）

> 分支：`frontend` · 目标：预览旁显示核算版本 / 证据缺口 / 文件去向；逐项核对后才可下载；过期响应停用旧按钮 + 说明原因 + 重新读取案件并提示下一步。

## 做了什么

| 项 | 内容 |
|---|---|
| 布局 | 左右两栏 Card：左 = 区间、缺口、组装 / 逐项确认 / 下载；右 = 本页信息（版本、缺口、去向、通道）+ 文本预览 |
| 预览旁信息 | `核算版本` / `证据缺口` / `文件去向（本机下载 TXT，不代为提交）` / `材料通道` 四项小卡；组装后显示「材料草稿 vN」 |
| 逐项确认 | 3 个确认项（事实与证据引用 / 金额与核算版本 / 诉求与用途），全部勾选后「确认并下载 TXT」才可用 |
| 过期响应 | 409 等错误 → 顶部错误条「核算依据已更新，请刷新案件并重新确认。」+「重新读取案件」链接；提示「旧操作已停用。下一步：点上方链接载入最新案件，再重新组装、核对并下载。」；整页控件（fieldset）禁用 |
| 刷新 | 页面重载后 packet / 勾选状态清空，需重新组装（不保留旧勾选） |
| 文案契约 | 保留 `blockquote` 的「请先重新核算 / 请先确认核算」、`组装材料 vN`、`确认并下载 TXT`、`重新读取案件`、`LeaseGuard-vN.txt` 下载名与 `pre` 正文 |

## 验证

| 命令 | 结果 |
|---|---|
| `npm run build` | 通过 |
| `npm run test:frontend` | **11 passed**（新增 `materials.spec.ts` 3） |
| `npm run e2e` | **5 passed** |
| `uv run --locked python scripts/isolated.py frontend` | **11 passed** |
| 375px 横向溢出 | `0` |

新增用例（`web/frontend-tests/materials.spec.ts`）：

1. 组装后显示「材料草稿 v1」「证据缺口」「本机下载 TXT，不代为提交」；下载按钮禁用 → 勾选 3 项后可下载；
2. 勾选后刷新 → checkbox 数归零，需重新点「组装材料 v1」；
3. 另一页归档旧照后本页导出 → `alert` 含「核算依据已更新」、下载按钮禁用、出现「旧操作已停用」；点「重新读取案件」→ 显示「存证已变化，请先重新核算。」

截图：[screenshots/materials-assembled.png](screenshots/materials-assembled.png) · [screenshots/materials-stale.png](screenshots/materials-stale.png) · [screenshots/materials-assembled-375.png](screenshots/materials-assembled-375.png)

## 遗留

- 材料页与其它两页共用 `main.tsx` 的全局 error / blocked 机制；错误条仍是旧样式（`.error`），视觉上可接受，但未换成 shadcn Alert（避免与测试的 `getByRole("alert")` 出现多重匹配）。
- 预览区 `pre` 内为合成文本，较长时在卡片内滚动（`max-h-96 overflow-auto`），打印/复制前可展开。
