# 三人并行开发指南

三人都从同一个 `main` 起步。先挑 A、B、C 中的一项，在自己的电脑上启动对应模式。每个模式都提供能点击的页面、真实后端和独立的本地数据库。B、C 可以反复换上游输入，A 可以单独评测条款。无需等待其他人启动服务。

## 第一次启动

本机安装 Git、[uv](https://docs.astral.sh/uv/) 和 [Node.js](https://nodejs.org/)（22.12 以上，带 npm，建议 22 或 24 的 LTS 版本）。第一次运行需要联网下载 Python 3.12 及锁定的依赖。无需 Docker、云账号、模型密钥或数据库配置。仓库内自带合成旧照，请保留 `DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg`。

```sh
git clone --branch main https://github.com/wuche-2453198/leaseguard.git
cd leaseguard/IMPLEMENTATION
uv run --locked python dev.py a
```

已有仓库时先在工作区干净的 `main` 上运行 `git pull --ff-only origin main`，再从仓库根目录 `cd IMPLEMENTATION`。把命令最后的 `a` 换成下表的模式，只需启动一项。

| 模式 | 启动命令 | 页面 | 接口文档 | 直接能做的事 |
|---|---|---|---|---|
| A 合同审查 | `uv run --locked python dev.py a` | [5171](http://127.0.0.1:5171) | [8011](http://127.0.0.1:8011/docs) | 修改押金或条款，核对原句、风险和缺失值 |
| B 存证核算 | `uv run --locked python dev.py b` | [5172](http://127.0.0.1:5172) | [8012](http://127.0.0.1:8012/docs) | 任选审查样例，核算、确认、归档、重算 |
| C 争议材料 | `uv run --locked python dev.py c` | [5173](http://127.0.0.1:5173) | [8013](http://127.0.0.1:8013/docs) | 切换四种上游状态，组装、确认并下载文本 |
| 联调 | `uv run --locked python dev.py all` | [5170](http://127.0.0.1:5170) | [8010](http://127.0.0.1:8010/docs) | 从文本新建案件，三个模块实际读写同一案 |

看到 Vite 的本地地址后用浏览器打开。前端由 Vite 热更新，修改 Python 后用 Ctrl+C 关闭并重新运行。启动脚本只监听 `127.0.0.1`，在前端依赖文件变化后执行 `npm ci`。端口被占用时先关闭本模式的旧终端。Swagger 界面的脚本需要联网，离线时可直接查阅[接口表](contracts/README.md)和 [OpenAPI 文件](contracts/openapi.json)。

**只用合成数据。** 同一模式重启后可用原链接继续处理。点“新建”或重新载入样例即可开新案，原案仍保留。若要从空库开始，关闭该模式，把 `.data/<模式>.sqlite3` 移到自己的备份位置后再启动。数据库、下载件、依赖目录和本机配置不提交。其他人的电脑没有你的本地案件，交换可复现的合成输入和操作步骤即可。

## 各自从哪里改

| 方向 | 前端与后端 | 独立测试命令 | 首轮增量和通过条件 |
|---|---|---|---|
| A | [审查页](web/src/review/) · [审查服务](leaseguard/review/) | `uv run --locked pytest tests/review -q` | 将押金歧义和条款定位分开显示。保留多个候选的原句，不能把租金当押金。独立留出句比较关键词与分句规则，保留误判。 |
| B | [核算页](web/src/ledger/) · [核算服务](leaseguard/ledger/) | `uv run --locked pytest tests/ledger -q` | 显示逐项扣减依据与上下限计算，分开暂存和确认归档。覆盖取消、重复请求和旧确认迟到，保留版本前后的快照。 |
| C | [材料页](web/src/materials/) · [材料服务](leaseguard/materials/) · [进度栏](web/src/Progress.tsx) | `uv run --locked pytest tests/materials -q` | 优化过期恢复提示，明确缺口、去向和需重做的确认。用四种状态测试恢复，核对下载文件并记录用户走查中的误解。 |

三条任务都已有起点。原[并行分工表](租安LeaseGuard第三阶段项目分工（并行开发版）.docx)里的 17 / 18 / 18 人时是搭框架前的估算。实际排期按剩余工作和第一次验证后的难点更新，测试条数不代表工作量。

- A 维护 `dev.py`、`leaseguard/app.py`、`web/src/main.tsx`、公共样式、依赖和 `contracts/review.json`。
- B 维护 `leaseguard/store.py`、`guards.py` 和 `contracts/snapshots.json`。查询现行版本和核对存证是共享能力。C 直接调用公共校验，不导入 B 的业务路由。
- C 维护 `contracts/requests.json`、进度栏和 `web/e2e/`。各自的组件样式可放在本模块内，减少多人修改同一个文件。
- `leaseguard/schema.py`、`samples.py`、`web/src/shared.ts`、生成文件和 `tests/test_flow.py` 由接口涉及的双方复核。提议人负责同一次提交更新模型、生产方、消费方、样例和断言。先兼容旧字段，再让使用方迁移。

## 如何验证一个改动

在 `IMPLEMENTATION/` 执行。日常只跑本模块测试。整体验证需要完整仓库，先停掉占用 5170–5173 和 8010–8013 的服务。

```sh
uv sync --locked
npm --prefix web ci --ignore-scripts --no-audit --no-fund
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python contracts/check.py
uv run --locked python scripts/contracts.py --check
npm --prefix web run types:check
uv run --locked pytest -q
npm --prefix web run build
npm --prefix web run e2e
```

最后一条由 Playwright 在本机 Chrome 启动四种模式，使用临时库，退出时关闭服务。也可在 `web/` 内执行 `npx playwright install chromium`，将环境变量 `LG_BROWSER` 设为 `chromium` 后再跑。浏览器测试失败时检查 `web/test-results/`。仓库的 [GitHub Actions 检查](../.github/workflows/part3.yml)也执行以上验证。

若主动修改路由或数据结构，先用下面两条命令生成新版本，再复查差异并执行完整检查。`contracts/check.py` 只比较样例，应用行为以 pytest 和浏览器测试为准。

```sh
uv run --locked python scripts/contracts.py
npm --prefix web run types
```

## 怎样联调同一宗案

1. 启动 `all`，用标准合同审查，进入押金核算。确认 v1 的返还区间为 4,200–5,000 元。
2. 点“另开同案”。在新页进入争议材料，组装 v1，逐项勾选并下载。保留新页。
3. 回到原页，核对照片后归档。先别重算。在新页再次下载，应看到依据更新的提示。服务端也要拒绝旧链接。
4. 原页重算，确认 v2。在新页重新读取案件、组装并逐项确认。下载的 v2 文件应含“入住旧照-01”，金额范围保持不变。已保存到设备的旧文件仍然存在。

## 怎样记录一次智能体辅助开发

先在自己的 `evidence/review/`、`evidence/ledger/` 或 `evidence/materials/` 下按日期新建 Markdown 记录，再把结论汇入[工作记录](records.md)。一轮只回答一个可检验的问题。写明代码版本、设计备选、输入、通过条件、智能体建议、实际采纳或修改的部分、复跑命令、失败与成功数量、人工复核、仍有的风险。未做的实验和未收到的反馈保留待填。

[首轮实测和设计变更](evidence/2026-12-19-foundation.md)给出已测边界，后续请在独立样本上继续验证。
