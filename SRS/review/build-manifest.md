# 构建与评审清单 Build Manifest（给 reviewer）

> **当前阶段：人工审查与优化（未定稿、未提交 Canvas）。** 本清单中的页数、md5、检查结果均为候选稿的技术记录，不代表可提交状态。

- **构建时间**：2026-10-23 15:40（Asia/Shanghai）· UI V2（锁定 shadcn/ui monochrome 参考）重建 · PDF md5 `4c94817290b336bc70cf4303bdb0673e`
- **构建脚本**：`tools/build_fallback.py`（Lead 兜底构建器；两遍 TOC → `tools/md2docx.py` → LibreOffice 26.2 PDF）
- **产物**：
  - `SRS/LeaseGuard-SRS-v1.0.docx`（A4，宋体/黑体声明）
  - `SRS/LeaseGuard-SRS-v1.0.pdf`（174 页，595.3×841.9pt；含 11 页横排宽表；22 张图全部嵌入，字体已嵌入 SourceHanSerif/Sans + Times/Arial）
- **源**：`SRS/src/sections/00-cover.md`…`11-ai-reflection.md` + `src/appendices/A–H`；`SRS/models/`（14 图源/导出）；`SRS/mockups/`（7 屏）
- **结构**：封面 p1；文档说明 p2–6；目录 p7–11；第 2 章 p13；第 3 章 p18；第 4 章 p28；第 5 章 p34；第 6 章 p64；第 7 章 p69；第 8 章 p86；第 9 章 p95；第 10 章 p98；第 11 章 p101；附录 A p107；附录 B p118；附录 C p123；附录 D p139；附录 E p145；附录 F p150；附录 G p164；附录 H p169
- **横排页**：p58（表 5-4）、p119–121（表 B-2）、p140–143（表 D-2）、p146–148（表 E-2）
- **已知情况（请复核时纳入判断）**：
  1. 团队名仍为占位「请输入文本」（封面 + IDEA v2 页眉）——用户决定提交前自行替换，不属写作缺陷。
  2. 字数口径：第 2 章正文 1,500 汉字（≈750 英文词，不含表格），已按 2 汉字≈1 word 声明（0.3 节）；参考文献注释 83–114 汉字（≈42–57 词）。
  3. 第 5 章约 10,700 汉字（含表格），超内部 outline 3,500–5,000，但作业硬性项（16 简述 + 7 详规 + 6 活动图）下限已约 6,000；Lead 决定保留不压缩。
  4. 附录 A 的 ID 列断行与宽表拥挤已修复：ID 列按不可断 token 保证最小宽度；表 5-4、B-2、D-2、E-2 改为横排页，题注与表格同页。
  5. `[待核实]` 仅 2 处且为正文行文用法（非占位标签），0 处在评分核心段。
  6. 图 G-1 为 7 阶段宽图，缩放到 16cm 后小字约 5–6pt；细节由表 G-4（正文 9pt）承载。
- **IDEA v2**：`IDEA/v2/idea-brief-v2.pdf`（2026-10-22 15:45，4 页 A4 595.5×842.25pt，矢量可检索，md5 `bccf37b4…`；第 1–3 页三处法律口径已按 BR-12/16/19 修订，第 4 页含 v2 说明）；备选 Chrome 版在 `IDEA/v2/backup/`（不提交）。
- **请 reviewer 重点看**：P0 合规（11 章、Section5 五条、Section7 五类+AI 四专项、AI Tools 六行、feedback 吸收）；数字/ID/术语一致性；法条与文献；22 图与实际引用；docx/PDF 可提交性；NFR/FR/UC 映射。
