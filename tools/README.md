# 租安 LeaseGuard SRS 文档构建与图表渲染工具链

本目录（`tools/`）是 SRS / IDEA 文档的**唯一构建与渲染入口**：把 `SRS/src/**.md` 合并构建成 A4 Word/PDF，渲染 PlantUML 图与 HTML 原型，并对结构做机器自检。

> 内容与事实约定见 `SRS/_shared/brief.md`（§5 Markdown 构建约定）与 `SRS/_shared/outline.md`。本 README 只讲工具用法与排障。

---

## 1. 文件清单

| 文件 | 作用 |
|---|---|
| `md2docx.py` | **核心渲染器**：Markdown → A4 Word（.docx），支持封面、静态目录、表格、图片、引用框、横排分节、页眉页脚、PDF 字体替换、构建报告、PDF 页码索引 |
| `render_puml.sh` | 批量渲染 `SRS/models/puml/*.puml` → `SRS/models/png/*.png`（PNG，200dpi，smetana 布局，免 Graphviz） |
| `render_html.sh` | Chrome headless 给 HTML 原型截图 → PNG（默认 1600×1000，可 2x） |
| `render_svg_pdf.sh` | 多页 A4 SVG 合成 A4 PDF（Chrome `--print-to-pdf`，用于 IDEA v2 等） |
| `check_srs.py` | SRS 结构自检：11 章 / 16 用例 / 7 详规 / 图表数量 / 参考文献 / AI 反思 / 图片存在性 |
| `build_fallback.py` | Lead 维护的一键构建器：合并 → 两遍目录页码 → `md2docx.py` → LibreOffice PDF → 输出 `SRS/LeaseGuard-SRS-v2.0.docx/.pdf` |
| `test/fixtures/` | 自测样例（Markdown + 图片 + 截图证据），见 §9 |
| `vendor/plantuml.jar` | PlantUML 1.2025.4（离线可用） |

正式产物：

- `SRS/LeaseGuard-SRS-v2.0.docx`（交付 Word）
- `SRS/LeaseGuard-SRS-v2.0.pdf`（交付 PDF，页码/TOC 以此为基准）

---

## 2. 环境依赖（本机已验证）

| 依赖 | 版本 / 路径 | 用途 |
|---|---|---|
| Python | 3.13.13（`python3` = `/Users/…/miniconda3/bin/python3`） | 构建脚本 |
| python-docx | 1.2.0 | Word 生成 |
| Pillow | 12.2.0（可选） | 图片尺寸 / 截图校验（缺失时脚本自动降级） |
| LibreOffice | 26.2.3.2，`/opt/homebrew/bin/soffice` | docx → PDF |
| Poppler | `pdftotext` / `pdfinfo` / `pdftoppm` 26.06.0（`/opt/homebrew/bin/`） | 页码定位、页数、页面截图 |
| Google Chrome | 155.0.8059.82（`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`） | HTML/SVG → PNG/PDF |
| Java | OpenJDK 17.0.19（`/usr/bin/java`） | PlantUML |
| PlantUML | 1.2025.4（`tools/vendor/plantuml.jar`） | UML 渲染 |
| 中文字体 | macOS 系统字体 + `~/Library/Fonts/SourceHanSerifCN-*.otf`、`SourceHanSansCN-*.otf` | PDF 中文正文/标题 |

**LibreOffice 在 macOS 上必须带独立 HOME 运行**（否则配置目录可能不可写、启动报错）：

```bash
mkdir -p .tmp/home
HOME="$PWD/.tmp/home" /opt/homebrew/bin/soffice --headless \
  --convert-to pdf --outdir .tmp SRS/LeaseGuard-SRS-v2.0.docx
```

TOC 页码需要两遍构建：第一遍生成占位目录 → 转 PDF → `pdftotext -layout` 定位标题页码 → 回填目录 → 再转一次。这一逻辑由 `build_fallback.py` 完成。

---

## 3. Markdown 约定与扩展标记（内容作者必读）

正文约定（brief §5）之外，`md2docx.py` 识别以下**独立成行**的扩展标记：

| 标记 | 作用 |
|---|---|
| `# / ## / ### / ####` | 标题；`#` 级自动另起一页 |
| `<!-- pagebreak -->` | 强制分页（若下一块是 H1 或横排标记则自动忽略，避免空白页） |
| `<!-- coverend -->` | 封面结束（`00-cover.md` 末尾，封面页无页眉页脚） |
| `<!-- landscape -->` | **插入新节并切换 A4 横向**（29.7×21cm，左右边距 2.2cm，版心 25.3cm） |
| `<!-- portrait -->` | 切回 A4 纵向（21×29.7cm，版心 16cm） |
| `<!-- toc -->` / `<!--TOC:1\|标题\|页码-->` | 目录占位与目录行（由 `build_fallback.py` 生成，作者不要手写） |
| `> ` | 引用块 → 浅色底纹提示框（左侧蓝色强调边） |
| `表 X-Y 标题` 独立段（紧邻表格前） | 表格题注（居中、9pt 加粗灰、与表格同页） |
| `![图 X-Y 标题](路径)` | 图片 + 图题注；路径支持三种写法（见下） |

**图片路径三种写法都支持**（多根自动回退，不用改路径）：

1. 相对 `SRS/src/`：`models/png/x.png`（等价 `SRS/src/models/png/x.png`）
2. 相对 `SRS/`：`models/png/x.png`、`mockups/png/x.png`（即 `SRS/models/…`、`SRS/mockups/…`）
3. 相对项目根：`SRS/models/png/x.png`

查找顺序：`--src-root/path` → `--src-root.parent/path`（= `SRS/`）→ 项目根 → 合并后 md 所在目录 → 当前目录 → 绝对路径。全部失败才记 WARN 并在 docx 中放红字占位（构建不中断）。

**宽表格（≥8 列，或含长 ID 列）建议用横排分节**，示例：

```markdown
表 B-2 委托记录（A-JR-01 至 A-JR-12）

<!-- landscape -->

| ID | 委托动作 | … |
|---|---|---|
| A-JR-01 | … | … |

<!-- portrait -->
```

- 横排标记放在**题注之前**或**题注与表格之间**都可以：后者由构建器自动把标记前移，保证题注与表格同节。
- 横排页的表格总宽自动取 25.3cm，图片最大宽度也取当前节版心，不需要手改。
- 横向/纵向页共用连续页码与同一套页眉页脚（页眉右侧文字自动贴当前节右边界）。

---

## 4. `md2docx.py` —— Markdown → Word

```bash
python3 tools/md2docx.py SRS/build/srs.md \
  -o SRS/build/LeaseGuard-SRS-v2.0.docx \
  --src-root SRS/src \
  --pdf-out SRS/build/.pdfsrc.docx --pdf-font-map auto \
  --report-json SRS/build/md2docx-report.json \
  --title "租安 LeaseGuard SRS v2.0" \
  --author "租安 LeaseGuard 团队" \
  --subject "System Analysis and Design · Assignment 1"
```

主要参数：

| 参数 | 说明 |
|---|---|
| `-o/--output` | 交付用 .docx 路径（字体声明为宋体/黑体） |
| `--src-root` | 图片解析基准（默认 `SRS/src`） |
| `--pdf-out` | 另存一份**仅供转 PDF** 的 docx（eastAsia 字体替换为系统可用字体；不交付） |
| `--pdf-font-map auto\|none\|A=B,C=D` | PDF 字体替换映射；`auto` 自动检测思源宋体/思源黑体（或 Noto Serif SC / Hiragino Sans GB） |
| `--report-json` | 构建统计 JSON：图片缺失清单、H1–H4 标题清单、章节清单、表格数、分节信息、PDF 字体映射 |
| `--index-pdf` + `--pages-json` | **索引模式**：从已生成 PDF 定位 H1/H2 标题物理页码，输出 `chapters[].page`（不构建 docx） |
| `--strict-images` | 有图片缺失时以非零码退出（CI 用） |

**PDF 字体说明（重要）**：交付 `.docx` 严格使用「宋体 / 黑体」，Windows Word 正常。但 macOS 版 LibreOffice 没有这两款字体，直接转 PDF 会回退 Arial Unicode MS（全篇无衬线）。因此构建流程始终用
`--pdf-out .pdfsrc.docx --pdf-font-map auto` 生成一份临时 docx（宋体→思源宋体、黑体→思源黑体）再转 PDF，交付 docx 的字体声明不受影响。

排版规格（已实现）：A4；正文宋体 10.5pt / Latin Times New Roman / 1.4 倍行距 / 首行缩进 2 字符 / 两端对齐；标题黑体 + Arial 18/14/12/11pt；表格 9pt、表头底纹 `#F3F4F6`、浅灰边框、表头跨页重复；图片居中、最大宽=当前节版心、等比缩放；题注 9pt 灰；页眉左/右、页脚居中「第 X 页 / 共 Y 页」（PAGE/NUMPAGES 域）；封面「不同首页」无页眉页脚；文档 core properties 写入 title/author/subject。

**表格列宽算法（防 ID 断行）**：按内容视觉宽度分配 16cm / 25.3cm 总宽，同时计算每列「最长不可断 token」所需最小宽度——9pt 拉丁字 ≈ 0.20 cm/字符 + 0.40cm 单元格边距余量，形如 `FR-CR-01`、`A-JR-01`、`NFR-PR-01`、`US-01`、`EN-01` 的 ID 列再加 0.15cm 安全余量，并保证总宽不超版心、溢出时从长文本列回收。这样 Word 不会在连字符处把 `FR-CR-01` 断成 `FR-` / `CR-01`。

**报告 JSON 结构示例**：

```json
{
  "images_total": 22, "images_embedded": 22, "images_missing": [],
  "tables": 85,
  "headings": {"1": 18, "2": 100, "3": 13, "4": 0},
  "headings_outline": [{"level": 1, "text": "2 引言 Introduction"}],
  "chapters": [{"chapter": "2", "title": "2 引言 Introduction", "page": null}],
  "sections": [{"orientation": "landscape", "text_width_cm": 25.3, "source_line": 14}],
  "pdf_font_map": {"宋体": "思源宋体", "黑体": "思源黑体"}
}
```

页码补齐（在 PDF 构建完成后执行；`build_fallback.py` 之后可手工跑）：

```bash
python3 tools/md2docx.py .tmp/build/srs-pass2.md \
  --index-pdf SRS/LeaseGuard-SRS-v2.0.pdf \
  --pages-json .tmp/build/final-pages.json
# 输出：总页数、跳过的目录页、每个 H1 的起始物理页、未定位标题
```

---

## 5. `render_puml.sh` —— PlantUML → PNG

```bash
tools/render_puml.sh                     # 渲染全部 SRS/models/puml/*.puml
tools/render_puml.sh --only fig5         # 只渲染文件名含 fig5 的
tools/render_puml.sh --out /tmp/png      # 指定输出目录（默认 SRS/models/png）
tools/render_puml.sh --check             # 仅语法检查，不生成 PNG
```

- 等价命令：`java -jar tools/vendor/plantuml.jar -tpng -charset UTF-8 -Sdpi=200 -Playout=smetana -o <绝对出目录> <file.puml>`
- **必须用绝对输出目录**：PlantUML 的 `-o` 相对路径是相对「输入文件所在目录」解析的。
- `-Playout=smetana` 免 Graphviz（缺 `/opt/local/bin/dot` 也不会失败）；源文件写 `!pragma layout smetana` 效果相同。
- 逐文件报告 OK/FAIL 与错误行；失败退出码非 0；宽度 < 400px 时提示可能插入 docx 后偏小。
- 建议图源：`skinparam dpi 200`、`skinparam defaultFontName "PingFang SC"`、白色背景。

---

## 6. `render_html.sh` —— HTML 原型 → PNG

```bash
tools/render_html.sh SRS/mockups/html/02-risk-list.html .tmp/02-risk-list.png
tools/render_html.sh SRS/mockups/html/02-risk-list.html SRS/mockups/png/02-risk-list.png 1600 1000 2
```

- 参数：`<src.html> <out.png> [width=1600] [height=1000] [scale=1]`
- 使用 `--headless=new --disable-gpu --no-sandbox --hide-scrollbars --force-device-scale-factor=<scale> --window-size=<w>,<h> --user-data-dir=<workspace>/.tmp/chrome-随机 --virtual-time-budget=2500 --allow-file-access-from-files`
- 支持 `file://` 绝对路径与相对 CSS/图片/字体资源；临时 profile 截图后自动删除。
- 截图后校验 PNG 存在、大小 >1KB，并打印实际像素尺寸。
- 环境变量：`CHROME_BIN`、`RENDER_WAIT_MS`（默认 2500，复杂页面可加大）、`CHROME_EXTRA_ARGS`。
- 实测 7 个 mockup 全部渲染成功（1600×1000，约 0.6s/张）。

---

## 7. `render_svg_pdf.sh` —— 多页 A4 SVG → PDF

```bash
tools/render_svg_pdf.sh IDEA/v2/idea-brief-v2.pdf IDEA/v2/page1.svg IDEA/v2/page2.svg ...
```

- 每页 SVG 以 210mm×297mm `object-fit: contain` 放入独立 A4 页（`@page{size:A4;margin:0}`，`page-break-after`）。
- 用 Chrome `--print-to-pdf` + `--no-pdf-header-footer`；输出后校验 PDF 页数与 SVG 数一致。
- 自测：2 个 SVG → 2 页 A4 PDF，页面尺寸 594.96×841.92pt。

---

## 8. `check_srs.py` —— 结构自检

```bash
python3 tools/check_srs.py                 # 检查 SRS/src/sections + appendices
python3 tools/check_srs.py --tolerant      # 并行开发期：缺 ≤3 章降级为 WARN
python3 tools/check_srs.py --merged SRS/build/srs.md   # 检查合并稿
python3 tools/check_srs.py --json SRS/build/check.json # 结构化结果
```

检查项（PASS/WARN/FAIL + 非零退出码）：

1. 11 个规定章节（1 目录 … 11 AI 反思）标题齐全；
2. 用例简述 ≥16（5.3 节内 `UC-xx` 去重数）；
3. 详细用例规格 ≥5（`### 5.4.x` 条目）；
4. 活动图/业务流程图引用 ≥4（题注或文件名含 活动/流程/BPMN/activity/flow）；
5. 术语表 ≥10 行（18–24 为 PASS，10–17 为 WARN）；
6. 原型图 ≥4 张（第 8 章去重图片数）；
7. 参考文献 ≥2 条且含「注释：」（支持 `**R1. …**`、`1. …`、`- …` 三种写法）；
8. AI 反思 6 行关键词：Tool chain / Cost / Pros / Cons / Verification / Enhancement / Artifacts（或中文对应）；
9. 全部 Markdown 图片引用文件真实存在（三根回退解析）；
10. 附加 WARN：前置部件缺失、TODO/FIXME、`[待核实]` >15、puml 未渲染 png、交叉引用缺失。

退出码：`0` = 无 FAIL；`1` = 存在 FAIL；`2` = 路径/环境错误。

当前状态（2026-10-22 15:35，内容冻结前）：`PASS=13 WARN=1 FAIL=0`，唯一 WARN 是缺少 `01-revision.md`（由 Lead 决定是否补）。

---

## 9. 自测记录（可复现）

### 9.1 小样例（全功能回归）

样例与图片在 `tools/test/fixtures/`（含中文、四级标题、列表、表格、图片、引用块、分页、图/表题注、缺图容错、三种图片路径写法）。

```bash
mkdir -p .tmp/build-test/fixture-out
python3 tools/md2docx.py tools/test/fixtures/self-test.md \
  -o .tmp/build-test/fixture-out/self-test.docx \
  --src-root tools/test/fixtures/SRS/src \
  --pdf-out .tmp/build-test/fixture-out/self-test-pdfsrc.docx \
  --pdf-font-map auto \
  --report-json .tmp/build-test/fixture-out/self-test-report.json
HOME="$PWD/.tmp/home" /opt/homebrew/bin/soffice --headless --convert-to pdf \
  --outdir .tmp/build-test/fixture-out .tmp/build-test/fixture-out/self-test-pdfsrc.docx
/opt/homebrew/bin/pdfinfo .tmp/build-test/fixture-out/self-test-pdfsrc.pdf
/opt/homebrew/bin/pdftoppm -png -r 100 .tmp/build-test/fixture-out/self-test-pdfsrc.pdf \
  .tmp/build-test/fixture-out/pg
```

实测结果：**7 页 A4**；图片 3/4 已嵌入（1 张故意缺失 → red 占位 + WARN，构建继续）；表格 2；H1/H2/H3/H4=3/2/1/1；PDF 字体 = SourceHanSerifCN（正文）/ SourceHanSansCN（标题）/ Times New Roman / Arial；页眉左右、页脚「第 X 页 / 共 7 页」、封面无页眉页脚、表格表头跨页重复、题注与图片居中、引用块浅色底纹均正确。

页面截图（`read_image` 已逐页人工核对）：

| 截图 | 对应内容 |
|---|---|
| `tools/test/fixtures/screenshots/01-cover.png` | 封面（无页眉页脚、居中） |
| `tools/test/fixtures/screenshots/02-toc.png` | 目录点线 + 页码 + 页眉页脚 |
| `tools/test/fixtures/screenshots/03-body-table.png` | 正文缩进/两端对齐/行内粗体/代码/链接/列表/表格题注 |
| `tools/test/fixtures/screenshots/04-figure-table.png` | 引用块、图片 16cm 居中、图题注、表格 |
| `tools/test/fixtures/screenshots/05-missing-image-warn.png` | 缺图容错占位（构建不中断） |
| `tools/test/fixtures/screenshots/06-landscape-wide-table.png` | 横排分节 9 列表格（25.3cm 版心、页眉右对齐、页脚居中） |

### 9.2 横排分节回归

构造了「纵向页 → 横排宽表 → 回纵向」的样例（`.tmp/land-test/test.md`）：

```bash
python3 tools/md2docx.py .tmp/land-test/test.md -o .tmp/land-test/test.docx \
  --src-root SRS/src --pdf-out .tmp/land-test/test-pdfsrc.docx --pdf-font-map auto
HOME="$PWD/.tmp/home" /opt/homebrew/bin/soffice --headless --convert-to pdf \
  --outdir .tmp/land-test .tmp/land-test/test-pdfsrc.docx
/opt/homebrew/bin/pdfinfo -f 3 -l 3 .tmp/land-test/test-pdfsrc.pdf
```

结果：4 页；第 3 页 `841.89 x 595.304 pts`（A4 横向），其余纵向；横排页表格 25.3cm、ID 列不折行；页眉左 2.2cm / 右 27.5cm，页脚居中，页码连续。

### 9.3 真实 SRS 构建（内容冻结后）

```bash
python3 tools/build_fallback.py
```

实测（2026-10-22 15:30）：

- 合并 21 个文件、H1+H2 标题 133 个；**两遍构建目录页码全部定位（133/133）**；
- 图片 **22/22** 全部嵌入，无 WARN；
- 输出 **168→174 页**（加入横排分节后 174 页），A4；总耗时 **约 12 秒**（远低于 3 分钟）；
- 横排页：**58、119–121、140–143、146–148**，共 11 页；其余 163 页纵向；
- 附录起始页：A=107、B=118、C=123、D=139、E=145、F=150、G=164、H=169；目录页 7–11；
- 抽查页（已用 `read_image` 人工核对，截图见下）：附录 A `FR-CR-01` 单行不断字；附录 B `A-JR-01` 9 列横排舒展；附录 D 7 列横排；附录 E 9 列横排；正文第 5 章 9 列 Agent 表横排；页眉右侧贴边、页脚页码正确、无内容裁切。

| 截图 | 页面 |
|---|---|
| `tools/test/fixtures/screenshots/07-srs-chapter5-landscape.png` | 第 58 页（第 5 章 Agent 表，横排） |
| `tools/test/fixtures/screenshots/08-srs-appendix-A-ID-column.png` | 第 108 页（附录 A，`FR-CR-01` 不断行） |
| `tools/test/fixtures/screenshots/09-srs-appendix-B-landscape.png` | 第 119 页（附录 B，9 列横排） |
| `tools/test/fixtures/screenshots/10-srs-appendix-D-landscape.png` | 第 140 页（附录 D，7 列横排） |
| `tools/test/fixtures/screenshots/11-srs-appendix-E-landscape.png` | 第 146 页（附录 E，9 列横排） |
| `tools/test/fixtures/screenshots/12-srs-appendix-F-US.png` | 第 152 页（附录 F 用户故事，跨页表头重复） |

### 9.4 图表渲染自测

- `tools/render_puml.sh --out .tmp/puml-real`：**12/12 成功，12s**，PNG 宽 1189–2035px，中文清晰。
- `tools/render_html.sh`：**7/7 mockup 成功**（1600×1000，约 0.6s/张）。
- `tools/render_svg_pdf.sh`：2 个 SVG → 2 页 A4 PDF（594.96×841.92pt）。

---

## 10. 故障排查

| 现象 | 原因 / 解决 |
|---|---|
| `soffice` 启动报错 / 卡死 | 必须 `HOME="$PWD/.tmp/home"`；不要用含空格的 `-env:UserInstallation=file://…` 路径（URL 需转义，否则会挂起）；残留锁可删 `.tmp/home/Library/Application Support/LibreOffice/4/.lock`（确认无 soffice 进程时） |
| PDF 中文全是无衬线体 | 交付 docx 用宋体/黑体，而 macOS LibreOffice 没有这两款字体。构建时务必加 `--pdf-out … --pdf-font-map auto`；若提示未检测到思源字体，安装 `SourceHanSerifCN`/`SourceHanSansCN` 到 `~/Library/Fonts`，或改用 `--pdf-font-map 宋体=Noto Serif SC,黑体=Hiragino Sans GB` |
| 页眉右侧文字没贴右边界 | 已修复：LibreOffice 会忽略页眉中超过约半版心的自定义制表位，现改为 1×2 无框表格实现左右对齐；若自行改回制表位方案会复现 |
| 表格 ID 列被折成 `FR-` / `CR-01` | 已修复（不可断 token 最小列宽 + ID 安全余量）。若仍出现：给该表加横排分节，或缩短同类列文字 |
| 宽表太挤 / 表头逐字换行 | 用 `<!-- landscape -->` / `<!-- portrait -->` 包裹宽表（见 §3）；横排页版心 25.3cm，表格与图片自动适配 |
| PlantUML 报 `Cannot run program "…/dot"` | 缺少 Graphviz。用 `tools/render_puml.sh`（强制 `-Playout=smetana`），或源文件加 `!pragma layout smetana` |
| PlantUML 生成图片到了奇怪目录 | `-o` 相对路径是相对输入文件目录解析；脚本已转为绝对路径，手工调用时请注意 |
| Chrome 截图失败 / 空白 | 确认 `CHROME_BIN` 路径、`.tmp/` 可写；复杂页面加大 `RENDER_WAIT_MS`；查看脚本打印的 Chrome 日志尾部 |
| 图片 WARN「图片缺失」 | 检查三种路径写法（§3）与相对基准；用 `--report-json` 的 `images_missing` 定位到行号 |
| bash 脚本报 `$VAR: unbound variable` 且变量名后是中文标点 | bash 在 UTF-8 下会把紧邻 `$VAR` 的全角字符并入变量名（`set -u` 时报错）。脚本里一律写 `${VAR}` 再跟中文/全角标点 |
| 页码/TOC 不对 | TOC 页码以最终 PDF 物理页为准，需跑 `build_fallback.py` 的两遍目录；改内容后必须整体重跑，不能只转 PDF |

---

## 11. 已知限制

1. `md2docx.py` 不负责「两遍目录页码」——由 `build_fallback.py` 完成；md2docx 只负责渲染目录行与提供 `--index-pdf` 页码索引。
2. 交付 docx 的字体声明（宋体/黑体）与 PDF 实际字体（思源宋体/黑体）不同源；Word 中重新分页可能与 PDF 页码略有差异，**页码以 PDF 为准**。
3. SVG 图片不能直接嵌入 docx（python-docx 限制），请导出 PNG 引用（PlantUML 用 `render_puml.sh`）。
4. 表格单元格不支持多行 Markdown、嵌套表格、合并单元格；复杂排版请拆表或改用图片。
5. 标题最多四级（`#####` 及以下按四级处理）。
6. 横排节与纵向节之间会强制分页；若在章末切换会留下一段空白页尾，属预期。
7. 页脚页码从封面算起（封面为第 1 页但不显示页眉页脚），与 PDF 物理页一致。

---

## 12. 给其他 agent 的用法速查

- **写正文**：按 §3 约定写 Markdown；图片先渲染再引用；写完后 `python3 tools/check_srs.py --tolerant` 看结构缺口。
- **画图（PlantUML）**：源文件放 `SRS/models/puml/`，文件名建议 `fig{章}-{序}-{slug}.puml`；`tools/render_puml.sh --only fig5` 单批渲染；不要手工覆盖别人的 png。
- **原型图**：`SRS/mockups/html/*.html` → `tools/render_html.sh … 1600 1000 2`（2x 更清晰，插入 docx 会自动缩小）。
- **宽表**：9 列及以上或 ID 列较多时，在表格前后加 `<!-- landscape -->` / `<!-- portrait -->`。
- **不要手工跑最终构建**（`build_fallback.py` 会覆盖 `SRS/LeaseGuard-SRS-v2.0.*`），由 Lead 统一执行；本地预览请输出到 `.tmp/`。
