# 03  原型复现与演示范围

## 使用正确的入口

仓库 https://github.com/wuche-2453198/leaseguard ，分支 main，核对提交 4c214bb。以下针对 app/。根目录 README 中的 IMPLEMENTATION 和 5170 是另一套开发入口。

当前仅本机运行：http://127.0.0.1:5173/；没有部署地址或可分发试用账号，演示使用合成租客自行注册。工作人员由本机管理员发放，凭据不随材料分发。

## Windows 首次运行

按 app/README.md 准备 Node.js 22.12 以上、Python 3.12 和 PostgreSQL 16 便携版。把数据库程序置于 %LOCALAPPDATA%\LeaseGuard\pgsql-16。路径含中文时，改用 C:\LeaseGuard\pgsql-16，并在各终端设置 LEASE_GUARD_HOME 为 C:\LeaseGuard。先备份已有数据库与文件，演示使用隔离环境。

```powershell
git clone --branch main https://github.com/wuche-2453198/leaseguard.git
cd leaseguard/app
npm ci
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm run db:init
npm run start:all
```

db:init 仅首次使用。后续直接 start:all，脚本启动数据库、迁移、API、Worker 和前端。另开终端在 app 执行 npm test，检查首页及 /api/health。应看到 status=ok 和 database=postgresql。任务长期等待时查看 Worker，连通性检查不覆盖它。用 npm run build 检查构建。Ctrl+C 后另执行 npm run db:stop。

## 演示脚本

演示输入文件已随本提交包放在 `demo/演示上传文件/`，无需从其他分支获取。主流程合同押金 3,500 元，核对三条提示，按区域归档五个必拍区域和选拍阳台。添加墙面清洁费 800 元，关联第四条和客厅照片，核对 2,700 至 3,500 元区间，确认后进入人民调解，逐项确认并导出水印 PDF。

支撑篇展示请求复核、案件授权、顾问接单与意见、租客采纳、数据导出及取消删除，再演示草稿、回归、灰度、发布与回滚。不要在共享环境执行发布。

两段视频已按 main 新版界面重新录制，并整体处理为 1.25 倍速；文件位于联调版工作区的 `app/demo/video/out/`，没有随 main 仓库提交，汇报前需单独上传 Canvas。视频仍只使用合成数据；新版首页与可选模型风险审查以 main 为准。

原型不代发材料、不承诺退款、不验证真实身份或拍摄时间。已归档的演示输入与系统标记 simulation 的记录有别，后者不能支持扣款。
