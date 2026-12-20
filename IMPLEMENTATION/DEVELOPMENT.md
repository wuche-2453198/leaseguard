# 三人并行开发指南

先看[当前分工](DIVISION-OF-LABOR.md)。进入仓库的 `IMPLEMENTATION/` 后，选择自己负责的方向。三人可以用同一份代码同时开发。`a/b/c` 仅作为旧版业务场景开关保留，不对应成员。

## 第五轮 · 物件选择与补证

在本分支进入 `IMPLEMENTATION/`，运行 `uv run --locked python dev.py all`，打开 [本机工作台](http://127.0.0.1:5170)。选择“换锁与水管维修”，审查合同，点击“入户门 · 换锁”。回答“能提供”，展开费用明细，勾选来源后归档。观察追问是否只剩维修凭证。再次展开已归档的材料并模拟人工核对。两项都核对后，水管缺口仍应保留。补证后重新核算并手动确认。

[物件接口与三方复测](contracts/ITEMS.md) · [同案对照实验](evidence/agent/items.md) · [第四轮离线回放](evidence/agent/dispute-replay.html)。默认不调模型。选择“同名窗户”可检查两个房间的答案是否隔离。无清单的自定义合同只做合同审查，暂不计算退款。

## Agent 联调入口

先看[操作顺序、字段与错误码](contracts/AGENT.md)。用同一份[押金冲突输入](contracts/agent-fixture.json)和[申请、撤回、选金额三个请求](contracts/agent-actions.json)并行开发。前端和后端独立模式只复现交互所需的状态，策略以联调和 Agent 测试为准。

默认开发和测试不需要 API 密钥。启用[同济模型](contracts/AGENT.md#可选的诉求排序)可识别材料缺口、选择只读工具并按回答继续追问。运行 `LG_PLANNER=provider uv run --locked python dev.py all`，选择“押金冲突”，在“填写优先诉求”中输入“入住时地板已划伤，想先核对当时的照片。”点击审查后依次答“暂时没有”和“能提供”。金额仍需租客自行核对。详见[第三轮实测](evidence/agent/guidance.md)。

**复跑公开案例改写实验。** 在完整仓库的 `IMPLEMENTATION/` 中执行 `uv run --locked python -m scripts.dispute_poc --replay`。无需模型密钥，使用临时数据库。也可直接打开[离线逐案对照](evidence/agent/dispute-replay.html)。此命令显式使用第四轮的演示数据。第五轮的新接口使用独立物件清单。详见[方法与限制](evidence/agent/disputes.md)。

## 第一次启动

```sh
git clone --branch agent https://github.com/wuche-2453198/leaseguard.git
cd leaseguard/IMPLEMENTATION
```

已有仓库时在干净的 agent 上先执行 `git pull --ff-only origin agent`。统一入口使用 [uv](https://docs.astral.sh/uv/) 安装 Python 3.12 和锁定依赖。前端和联调另需 Node.js 22.12 以上版本及 npm。首次安装需联网，无需 Docker、模型密钥或共享数据库。只用合成数据。

| 方向 | 在 IMPLEMENTATION 执行 | 独立开发范围 |
|---|---|---|
| 前端 | `uv run --locked python dev.py frontend` | [5174](http://127.0.0.1:5174) 使用 Vite 内存模拟接口，可从审查做到下载，无需后端和 Agent 源码 |
| 后端 | `uv run --locked python dev.py backend` | [8015/docs](http://127.0.0.1:8015/docs) 固定审查输入，使用真实存储、核算、归档和下载，无需 Node 或 Agent |
| Agent 编排 | `uv run --locked python dev.py agent` | 终端打印本地审查结果与执行步骤后退出，无需浏览器、API 或数据库 |
| 三方联调 | `uv run --locked python dev.py all` | [5170](http://127.0.0.1:5170) 调用 [8010](http://127.0.0.1:8010/docs) 和本地编排器，禁用前端模拟与固定审查替代 |

**前端也可以只装 Node.js。** 在 `IMPLEMENTATION/` 依次运行 `npm --prefix web ci --ignore-scripts` 和 `npm --prefix web run frontend`。四个入口相互独立，完整仓库中的合成照位于 `DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg`。服务仅监听本机，Ctrl+C 停止。前端修改自动更新，修改 Python 后重新启动。

## 各自第一步

### 前端

维护 `web/src/` 下所有页面、请求和跨页进度，维护 `web/mock.ts`、`web/frontend-tests/` 与 `web/e2e/`。先选“缺少押金”检查按钮，再选“变更押金”做双页过期恢复。模拟服务接受六份原有内置文本和四组物件清单，选“押金冲突”可测试用户待办和复核，重启后清空案件。文件和页面明确标注模拟。自定义文本和真实业务验证用 `all`。

独立检查运行 `npm --prefix web run build` 和 `npm --prefix web run test:frontend`。测试自行启动服务，请先释放 5174。Playwright 默认使用本机 Chrome。也可在 `web/` 运行 `npx playwright install chromium` 并将环境变量 `LG_BROWSER` 设为 `chromium`。

### 后端

维护 `leaseguard/`、`tests/`、`dev.py`、HTTP 契约及数据库。先从 `GET /api/v1/info` 复制 `examples.base` 的完整文本，将其作为 `POST /api/v1/reviews` 的 `text`。后端生成案件号，返回 `source=fixture`。未匹配的文本返回 422。按[接口表](contracts/README.md)计算、确认、组装、导出和下载。需要改押金时使用 `examples.changed`。

独立检查运行 `uv run --locked pytest tests/backend tests/ledger tests/materials -q`。`tests/review` 与 `tests/test_flow.py` 覆盖真实跨层调用，留给完整仓库。后端开发库和联调库分别为 `.data/backend.sqlite3` 与 `.data/all.sqlite3`。重置时先停服务，备份并移走目标库。旧版 a、b、c 仍各用自己的库。

### Agent 编排

维护 `agent/` 和[共享编排类型](contracts/orchestration.py)。默认使用本地规则，每次任务最多 8 次工具调用，保留最后 1 次用于交接。步骤记录和待办随快照保存。旧版固定流程加 `--baseline` 运行，默认预算 2 次。

```sh
uv run --locked python -m agent --sample conflict --goal "先核对入住照片" --answer missing --answer available
uv run --locked python -m agent.guidance_poc
uv run --locked python -m agent --sample conflict --baseline
uv run --locked python -m agent --sample conflict --choose opt-2
uv run --locked python -m agent --sample changed --dispute-fen 500001
uv run --locked python -m agent.poc
uv run --locked python -m agent --text "押金为6500元。乙方无需赔偿自然损耗。"
uv run --locked python -m agent --sample base --budget 1
uv run --locked pytest agent/tests -q
```

先复现预算不足，再用替代工具测试超时或错误引用。只用合成文本。可选外部模型只能选择核对方案，不能直接写案件、核算或授权下载。

## 两条接口边界

1. 前端只通过 `/api/v1` 调用后端。后端维护 `leaseguard/schema.py` 和路由声明，改动后运行 `uv run --locked python scripts/contracts.py` 和 `npm --prefix web run types`。提交生成的 OpenAPI 与 TypeScript 声明，前端同步更新模拟响应和测试。
2. 全流程通过 `agent.workflow.start` 和 `advance` 取得 `Decision`，案件号必须原样返回。后端独立模式使用 `leaseguard/review/bridge.py` 的固定响应。旧场景 a 保留 `review_text`。共享字段变更先加兼容字段和对照样例，双方完成回归后再移除旧字段。

## 整体验证

关闭占用 5170–5174、8010–8013 的进程。在完整仓库按以下顺序运行。

```sh
uv sync --locked
npm --prefix web ci --ignore-scripts --no-audit --no-fund
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python contracts/check.py
uv run --locked python scripts/contracts.py --check
npm --prefix web run types:check
uv run --locked python scripts/isolated.py
uv run --locked pytest -q
npm --prefix web run build
npm --prefix web run e2e
```

[隔离检查](scripts/isolated.py)在临时目录只复制一个方向及其公共输入，不复制另外两层源码。命令末尾可加 `frontend`、`backend` 或 `agent` 只验证一层。临时环境复用已装 Python 依赖，前端从锁文件重新安装。完整联调包含 3 组旧业务回归和 1 组真实双页操作。CI 见 [GitHub Actions](../.github/workflows/part3.yml)。

### 人工复跑

使用标准合同，首版确认 4,200–5,000 元。在第二页组装并下载 v1。原页归档入住旧照，暂不重算。第二页重新导出和访问旧链接都应被拒。原页重算并确认 v2，第二页刷新案件，再次组装、核对和下载。新版区间不变，文件应包含“入住旧照-01”。已经保存在设备上的文件无法撤回。

三人分别在 `evidence/frontend/`、`evidence/backend/`、`evidence/agent/` 留下输入、设计取舍、智能体建议、人工修改、失败样例和复测命令，结论汇入[工作记录](records.md)。
