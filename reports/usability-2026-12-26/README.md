# 租安 LeaseGuard 实测问题报告 · 文件说明

- **阅读入口（仓库内）**：[租安-LeaseGuard-实测问题报告.md](./租安-LeaseGuard-实测问题报告.md)
- **HTML 单文件版**：与 Markdown + 截图重复，已归档到本机 `.local/archive/report-html-2026-12-27/`，不再入库；需要时可按下方脚本重新生成
- **原始截图**：`screenshots/`（51 张，编号 01–50，含 03c / 03d / 09b）
- **测试素材**：`fixtures/inputs/`（合成合同文本、2 份 PDF、多押金合同、6 张占位照片）
- **导出产物**：`fixtures/exports/`（修订函 PDF、存证包 PDF、12315 材料 PDF、个人数据 JSON）

## 报告结构

1. 实际走通的路线与肯定项
2. 最该先修的 5 件事（H-01 ~ H-05）
3. 问题总览表（24 项：高 5 / 中 14 / 低 5）
4. 高优先级详情
5. 中优先级详情（M-01 ~ M-14）
6. 低优先级详情（L-01 ~ L-05）
7. 测试范围与未测事项
8. 测试数据与证据文件、留下的测试痕迹
9. 关键截图速览（8 张内嵌图）

## 测试环境与数据

- 被测版本：`agent-integration` @ `4077a20`
- 浏览器：macOS 27.2.1 · Safari 27.2 · 1435×878 pt 窗口
- 新注册租客账号：`13912345678`「林试用」（测试口令不在报告中记录）
- 全部合同、身份、房屋、照片均为合成数据，不含真实个人信息。
- 本地服务仍在运行：Vite 5173、API 8000、Worker、PostgreSQL（Unix socket `/private/tmp/lg-acceptance-20261221`，端口 55331）。

## 重新生成 HTML

```sh
python3 .local/usability-run/build_report_html.py
```

该脚本读取 Markdown 源文件，把关键截图以 data URI 内嵌，生成单文件 HTML。
