# 项目阶段说明 Project Status

**当前阶段：Part II Design 初稿完成、收口中（2026-11-09）**

> 说明：Part I SRS v2.0 已定稿并提交；Part II 已出主文档 72 页 + 设计模型文件 27 页（`.local/deliverables/DESIGN/`），机检 PASS=30/WARN=3/FAIL=0；UI 视觉方案 v1 被否、暂停，待重启。
> 团队身份在仓库内统一为成员1/2/3；PDF/DOCX/ZIP 等提交件在本地 `.local/`，不随仓库。

## 已完成并复核（机器可验证）

- **结构自检**：`python3 tools/check_srs.py` → **PASS 14 / WARN 0 / FAIL 0**。
  - 11 个规定章节齐全；16 个用例简述；5 个详细用例规格；4 张活动/流程/交接图；术语 18 行；原型 7 屏；参考文献 6 条且均有注释；AI 反思 6 项关键词全命中；17 处图片引用全部命中；12 个 `.puml` 均有 PNG；无 TODO/FIXME；`[待核实]` 0 处。
- **SRS PDF 复核**（`LeaseGuard-SRS-v2.0.pdf`）：
  - 74 页，A4；页脚 p2–p74 共 73 页（封面不编号）；
  - 目录标题定位 **77/77**（两遍渲染，页码为实际页）；
  - 内嵌图 **17/17**（图 3-1、4-1、5-1～5-8、8-1～8-7）；
  - 横排宽表页 2 页（p76–p77，附录 B 授权记录）；
  - 页眉统一「租安 LeaseGuard · SRS v2.0」；全文无「请输入文本」「TODO」「[待核实]」。
- **建模文件复核**：`LeaseGuard-建模文件-v2.0.pdf` 26 页；pdfimages 检出 **22 张图**；M-01–M-22 与源文件、SRS 图号一一对应；22 张图覆盖上下文 1、用例 4、活动 7、时序 1、定位/甘特/旅程各 1、原型 7。
- **一致性审计**：`SRS/review/audit-v1-findings.md` 逐条定位上一版的 74 项不一致（严重 16 / 中 31 / 轻 27），其中「转人工」11 项严重问题已在 v2.0 按 canon §6 修复；v2.0 审计见 `SRS/review/audit-v2-report.md`。
- **口径统一**：转人工 = 系统自动创建交接任务（A2，可撤回）；顾问处理/用户采纳/对外动作 = A1；A3 永久禁用。正文、附录、模型、原型 07 屏同口径。

## 仍需团队人工确认（不阻塞提交）

1. 团队成员、学号与贡献比例（第 10 章 36%/33%/31%）按实际情况核对。
2. 团队名已统一为「租安 LeaseGuard 团队」；如课程要求的团队名不同，替换 SRS 封面与 `IDEA/v2/page1-4.svg` 后重出 PDF。
3. 按 Canvas 要求命名文件（如 `学号_姓名_LeaseGuard_SRS.pdf`）并上传 SRS + 建模文件两件套。
4. 若同时提交 IDEA v2，请确认其团队名已同步（v2.0 已修正占位）。

## 复现命令（macOS / LibreOffice）

```bash
python3 tools/build_fallback.py     # SRS：合并 → 两遍目录 → docx → PDF
python3 tools/check_srs.py          # 结构自检
# 建模文件：见 SRS/README.md 第 4 节
bash tools/make_submission_zip.sh   # 重新生成 dist/
```

> 更新人：项目组 · 更新时间：2026-10-29 · 版本：SRS v2.0
