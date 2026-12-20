# #9 Team Member Contributions · 前端汇总工作表（2026-12-20）

> 课程 `docs/course-map.md#part-iii` 第 9 项：**三人各填，前端汇总**。
> 纪律（`IMPLEMENTATION/AGENTS.md`）：没有实际参与记录的姓名、贡献比例和反馈**不代填**。
> 本表只填**彭浩（前端）**有提交与证据可查的部分；其余两行留空，待本人填写后由前端合并。

## 汇总表（提交前请每人核对并补全）

| 方向 | 认领人 | 设计决策及图 | 开发文件或提交 | 评估方法及结果 | 联调、复核或整体贡献 |
|---|---|---|---|---|---|
| 前端 | 彭浩 | 前端设计选型 ADR（`evidence/frontend/UI-DESIGN-CHOICE.md`）；三页布局与信息层级（`PLAN.md` §2） | 分支 `frontend`：`48a0098` 规划、`f9dfe27` 设计选型、`a36b12b` T1、`66fa379` T2、`65051f9` T3、`1fadd4c` T4、`fd22926` T5；文件 `web/src/{review,ledger,materials}/*.tsx`、`web/src/index.css`、`web/src/main.tsx` | 前端 Playwright 13 条、e2e 5 条、`isolated.py frontend` 13 条、`ruff`；375px 三页无横向溢出；9 张截图 | 参与接口契约阅读与联调（未改 `contracts/`）；前端交付物：#1 Summary 初稿、#3 原型运行说明、#9 汇总；待交叉复核 |
| 后端 | 苏黄罡 | 待本人填写 | 待本人填写 | 待本人填写 | 待本人填写 |
| Agent 编排 | 已认领（姓名待填） | 见 `agent/PLAN.md` 与 `evidence/agent/` | 待本人填写（已有 `93bae0d`、`0929dcc`、`5a0acf7`） | 见 `evidence/agent/README.md` | 待交叉复核 |

## 彭浩（前端）事实记录（可复跑）

来源：`git log --oneline main..frontend` 与本目录 `evidence/frontend/*.md`。

### 设计 / 决策

- **设计系统选型**（`UI-DESIGN-CHOICE.md`）：对比 Ant Design / Arco / Mantine / Untitled UI / Tailwind Plus / 现成后台模板 / 继续用 LeaseLine，选 **shadcn/ui（Radix + Tailwind v4，Nova 预设）+ Documenso 作页面参考**；写明理由、代价与落地步骤。
- **三页信息架构**：审查页两栏（合同文本 / 风险卡五要素）；核算页（扣款表 + 计算明细 + 区间 + 补证）；材料页（组装与逐项确认 / 版本·缺口·去向·预览）。
- **迁移隔离**：旧 `style.css` 放入 `@layer legacy`，`--muted` 更名 `--muted-ink`，新增 `lg-reset` 层；shadcn token 回填项目色板。

### 开发

| 任务 | 提交 | 主要内容 |
|---|---|---|
| T1 审查页 | `a36b12b` | 两栏卡片；风险卡五要素；押金原句；缺押金告警 + 回到文本输入；待复核告警 |
| T2 核算与补证 | `66fa379` | 扣款表（是否扣减）、上下限公式明细、地板项暂不计扣解释、补证后旧确认失效引导 |
| T3 材料与恢复 | `65051f9` | 版本 / 缺口 / 去向 / 通道信息、逐项确认下载、过期停用与重新读取引导 |
| T4 跨页与窄屏 | `1fadd4c` | 深链与刷新测试、375 全流程无溢出、长文本换行 |
| T5 测试与证据 | `fd22926` | 用例盘点、验证结果与证据索引 |

### 评估

- `frontend-tests/`：`review.spec.ts`(2)、`ledger.spec.ts`(3)、`materials.spec.ts`(3)、`crosspage-narrow.spec.ts`(2) + 原 3 条 = **13 passed**；
- `e2e/`：**5 passed**（a/b/c/all）；
- `isolated.py frontend`：**13 passed**；
- 375px 溢出 0、主按钮 ≥44px、9 张截图。

### 待办 / 未完成

- 用户实际走查（5 人 moderated）与 SUS 尚未做（需真实用户）；
- 逐项依据、月租独立字段需后端扩展 `Review` / `Claim` 后才能显示（本轮未改契约）；
- 交叉复核：请后端与 Agent 方向同事各核对一次前端改动与证据。

## 合并建议

1. 后端 / Agent 两行由本人补齐后，把三行合并成一段 200–300 字的叙述放进主报告第 9 项；
2. 提及贡献比例前，先与各自提交记录和证据目录核对（本表不预设比例）。
