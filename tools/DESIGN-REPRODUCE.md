# Part II 交付包复现

从源包解压后的根目录运行。依赖：Python 3.12+、python-docx、Pillow、LibreOffice headless、Poppler（pdfinfo/pdftotext）。Codex环境优先使用load_workspace_dependencies返回的Python和二进制目录；普通环境自行安装这些依赖并放入PATH。

```bash
python3 tools/check_design.py
python3 tools/build_design.py
python3 tools/build_models_pack.py
```

输出为`.local/deliverables/DESIGN/`的主文档与模型PDF/DOCX；报告在`DESIGN/review/`。构建使用随包的PNG，不要求重新渲染PlantUML或启动UI。

必须安装可显示简体中文的字体。macOS构建器默认使用随包`tools/design-fontconfig.conf`让headless运行时读取系统/用户字体，缓存写到本项目`.local/font-cache`；可用FONTCONFIG_FILE覆盖。PDF生成后须核对中文实际显示及字体嵌入，进程成功退出不代表字形完整。

重新渲染模型需Java与PlantUML jar（不随源包分发），通过PLANTUML_JAR指定：

```bash
bash tools/render_puml.sh --src DESIGN/models/puml/arch --out DESIGN/models/png/arch
bash tools/render_puml.sh --src DESIGN/models/puml/domain --out DESIGN/models/png/domain
```

UI原型入口为`DESIGN/ui/leaseline/index.html`，浏览器打开即可；仅处理合成示例，不依赖真实服务。重新截图另需Chrome；命令见`tools/render_html.sh --help`。默认截图为清单页，其他视图使用原型README中的深链。

模型文件与主文档共享图源。§1.7是出域、删除、恢复、异步执行及预算的有效契约，A1确认规则见§5.3。性能、隐私样例覆盖、供应商合同与恢复能力均须按Part III验证计划取得证据。
