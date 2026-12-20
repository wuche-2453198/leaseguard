# #3 Prototype and PoC 运行说明（前端，2026-12-20）

> 对应 `docs/course-map.md#part-iii` 第 3 项：代码与设计文件、可运行方式、覆盖和排除范围。
> 仓库：`https://github.com/wuche-2453198/leaseguard`（**未部署**，仅本机运行）。

## 1. 环境与启动

需要 **Python 3.12**、[uv](https://docs.astral.sh/uv/)、**Node.js ≥ 22.12 + npm**；首次安装需联网。只用合成数据，无需模型密钥或共享数据库。

```sh
cd leaseguard/IMPLEMENTATION

uv run --locked python dev.py all        # 全流程联调 → http://127.0.0.1:5170
uv run --locked python dev.py frontend   # 前端独立（Vite 模拟接口）→ 5174
uv run --locked python dev.py backend    # 后端独立（固定审查输入）→ 8015/docs
uv run --locked python dev.py agent      # Agent 命令行（本地规则）→ 终端输出
```

前端只装 Node 也可：`npm --prefix web ci --ignore-scripts` → `npm --prefix web run frontend`。

**本机环境备注**：`NODE_ENV=production` 时 `npm ci` 会跳过 devDependencies，需临时设 `NODE_ENV=development`；Dev 端口 5170–5174 / 8010–8013 需空闲。

## 2. 检查命令

```sh
cd IMPLEMENTATION
uv sync --locked
npm --prefix web ci --ignore-scripts --no-audit --no-fund

npm --prefix web run build               # tsc --noEmit + vite build
npm --prefix web run test:frontend       # 前端 13 条 Playwright 用例
npm --prefix web run e2e                 # a/b/c/all 四模式 5 条
uv run --locked python scripts/isolated.py frontend   # 仅复制前端层的隔离检查
uv run --locked pytest -q                # 后端 + Agent 全量 Python 测试
uv run --locked ruff check .
```

## 3. 覆盖范围（本机、合成数据）

| 能力 | 状态 | 证据 |
|---|---|---|
| 合同文本审查（押金、自然损耗条款、否定句） | ✅ 本地规则 `demo-2` | `tests/review`、e2e A |
| 押金核算（整数分，上下限公式，缺押金停止） | ✅ | `tests/ledger`、e2e B、前端 `ledger.spec.ts` |
| 合成旧照归档 + 旧确认失效 | ✅ | `tests/ledger`、`materials.spec.ts` |
| 跨页旧请求拒绝（组装 / 导出 / 下载 409） | ✅ | e2e 联调、`materials.spec.ts` |
| 材料组装、逐项确认、TXT 下载 | ✅ | `tests/materials`、`materials.spec.ts` |
| 版本 / 证据缺口 / 文件去向展示 | ✅ 本次新增 | `materials.spec.ts` |
| 375 px 窄屏无横向溢出 | ✅ | `crosspage-narrow.spec.ts`、截图 |
| 深链 `?case=…&step=…` 与刷新读最新 | ✅ | `crosspage-narrow.spec.ts` |

## 4. 排除范围（未验证 / 未实现）

- 真实模型抽取、OCR、真实合同与照片；`docs/course-map` 里的 30 份授权合同 / 50 份对抗样例尚未实测。
- 异步 Worker、多进程恢复、SSE 重连、对象存储与独立审计；当前为 SQLite 同步事务。
- 账号权限、顾问工作台、通知与 48h 升级的后台定时器（仅以注入时间事件测试）。
- 生产部署、可用性 / SLA、真实用户走查（SUS / 完成率）。
- 任何「线上准确率 / 成本」结论——当前只有本地合成数据的规则结果。

## 5. 演示走查（约 3 分钟）

1. `dev.py all` 打开 5170 → 选「标准合同」→ 审查：风险卡列出标签 / 含义 / 触发原句 / 规则版本；押金 ¥6,200 与原句。
2. 前往押金核算：三笔扣款表（支持 / 部分支持 / 暂不计扣）+ 计算明细 `上限 = ¥6,200 − ¥1,200 = ¥5,000`、`下限 = ¥5,000 − ¥800 = ¥4,200`。
3. 确认 v1 → 另开同案到争议材料，组装并下载 v1；原页勾选来源确认后归档旧照 → 另一页导出被拒（409，旧按钮停用），重新读取并重算确认 v2 后可下载含「入住旧照-01」的新材料。
4. 窄屏 375 px：同一路径无横向溢出。

## 6. 截图索引（`evidence/frontend/screenshots/`）

| 文件 | 内容 |
|---|---|
| `review-missing.png` | 审查页缺押金：保留风险与原句 + 回到文本输入 |
| `review-review.png` | 审查页待复核：明确「≠ 没有风险」 |
| `review-missing-375.png` | 审查页 375px |
| `ledger-calc.png` | 核算页：扣款表 + 公式明细 + 区间 |
| `ledger-evidence.png` | 补证后：旧确认失效告警 + 重新核算 |
| `ledger-calc-375.png` | 核算页 375px |
| `materials-assembled.png` | 材料页：版本 / 缺口 / 去向 + 逐项确认 |
| `materials-stale.png` | 过期响应：停用旧按钮 + 重新读取引导 |
| `materials-assembled-375.png` | 材料页 375px |

## 7. 版本与链接

- 前端分支：`frontend`（本地提交，尚未推送到 GitHub）
- 最近提交：见 `git log --oneline -6`
- 完整交付清单：`docs/course-map.md#part-iii`；本地证据索引：`evidence/frontend/PLAN.md`
