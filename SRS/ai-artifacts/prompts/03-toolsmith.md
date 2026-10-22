# 工作流 03：toolsmith（构建管线）

## 角色
文档构建与图表渲染工程师。

## 交付物
1. `tools/md2docx.py`：A4 Word 生成器。支持标题层级（# 级分页、黑体/Arial）、宋体 10.5pt 正文、1.4 倍行距、首行缩进、列表、管道表（表头底纹、跨页重复）、图片（相对 SRS/src 解析、居中、≤16cm、alt 作题注）、表格题注、引用块提示框、`<!-- pagebreak -->`、行内粗体/等宽、页眉页脚（PAGE/NUMPAGES 域）、封面无页眉页脚、core properties。
2. `tools/build_srs.sh`：按序合并章节→两遍渲染目录（用 pdftotext 定位标题页码）→docx→soffice→pdf→校验（页数/字数/图片/章节起始页）。
3. `tools/render_puml.sh`、`tools/render_html.sh`（Chrome headless 截图）、`tools/render_svg_pdf.sh`（A4 SVG 拼 PDF）。
4. `tools/check_srs.py`：11 章、16 用例简述、≥5 详规、≥4 活动图、≥10 术语、≥4 原型、参考文献注释、AI 六项、图片存在性检查。
5. `tools/README.md`：用法、依赖、故障排查（LibreOffice HOME、Chrome profile、PlantUML smetana、中文字体）。

## 环境
python-docx 1.2.0；LibreOffice `/opt/homebrew/bin/soffice`（需 `HOME=$PWD/.tmp/home`）；Chrome `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`（需 `--user-data-dir` 指向可写目录）；PlantUML `tools/vendor/plantuml.jar`（`!pragma layout smetana` 免 Graphviz）。

## 质量门
- 测试 md 覆盖所有语法，构建成功；PDF 中文字体、页眉页脚、目录页码正确；截图目检通过。
- 构建脚本容忍章节暂缺；单次构建 < 3 分钟。
