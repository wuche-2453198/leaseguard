# Part II 交付包复现

从源包解压后的根目录运行。依赖：Python 3.12+、python-docx、Pillow、LibreOffice headless，以及 Poppler 或 PyMuPDF 中的一种 PDF 页面读取工具。Codex 环境优先使用 load_workspace_dependencies 返回的 Python 和二进制目录；普通环境自行安装这些依赖并放入 PATH。

```bash
python3 tools/check_design.py
python3 tools/build_design.py
python3 tools/build_models_pack.py
```

默认输出为 `DESIGN/deliverables/` 的主文档与模型 PDF/DOCX。构建使用随包的 PNG。模型和主文档使用独立的构建报告，检查报告由 `check_design.py --report` 生成。

按本次修订的目录重新打包时，可用以下命令保留之前的提交件。

```bash
python3 tools/check_design.py --report DESIGN/review/check-report.md
python3 tools/build_design.py --report DESIGN/review/build-report.md
python3 tools/build_models_pack.py --report DESIGN/review/models-pack-report.md
powershell -NoProfile -ExecutionPolicy Bypass -File tools/make_design_submission_zip.ps1
```

必须安装可显示简体中文的字体。macOS构建器默认使用随包`tools/design-fontconfig.conf`让headless运行时读取系统/用户字体，缓存写到本项目`.local/font-cache`；可用FONTCONFIG_FILE覆盖。PDF生成后须核对中文实际显示及字体嵌入，进程成功退出不代表字形完整。

源包包含 PlantUML 渲染器 `tools/vendor/plantuml.jar`。重新渲染模型需要 Java，并通过 `PLANTUML_JAR` 指定渲染器：

```bash
bash tools/render_puml.sh --src DESIGN/models/puml/arch --out DESIGN/models/png/arch
bash tools/render_puml.sh --src DESIGN/models/puml/domain --out DESIGN/models/png/domain
```

用浏览器打开 `DESIGN/ui/leaseline/index.html` 查看 LeaseLine 合成案例。关键路径、操作步骤和检查结果见 `DESIGN/review/leaseline-validation-2026-11-19.md`。重新截图需 Chrome，入口与视图参数见 `DESIGN/ui/README.md`。

模型文件与主文档共享图源。出域、删除、恢复、异步执行和预算边界，以及确认后执行规则，均由正文和模型共同约束。性能、隐私样例覆盖、供应商合同与恢复能力仍需取得验证证据。
