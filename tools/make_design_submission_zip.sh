#!/usr/bin/env bash
# 生成 Part II Design 提交包。用法：bash tools/make_design_submission_zip.sh [输出目录] [成品目录]
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-DESIGN/deliverables}"
D="${2:-DESIGN/deliverables}"
documents=(
  LeaseGuard-Design-v1.0.pdf LeaseGuard-Design-v1.0.docx
  LeaseGuard-Design-Models-v1.0.pdf LeaseGuard-Design-Models-v1.0.docx
)
reports=(
  DESIGN/review/build-report.md DESIGN/review/models-pack-report.md
  DESIGN/review/check-report.md DESIGN/review/leaseline-validation-2026-11-19.md
)
for name in "${documents[@]}"; do
  if [[ ! -s "$D/$name" ]]; then
    printf '缺少构建成品 %s\n' "$D/$name" >&2
    exit 1
  fi
done
for report in "${reports[@]}"; do
  if [[ ! -s "$report" ]]; then
    printf '缺少交付报告 %s\n' "$report" >&2
    exit 1
  fi
done
mkdir -p -- "$OUT"
stage="$(mktemp -d "$OUT/.design-package.XXXXXXXX")"
trap 'rm -rf -- "$stage"' EXIT

# 1) 主文档 + 设计模型文件（PDF/DOCX）
for name in "${documents[@]}"; do
  cp -- "$D/$name" "$stage/"
done

# 2) 源文件包（Markdown、图源/PNG、UI、canon/决策）
zip -qr "$stage/LeaseGuard-Design-sources-v1.0.zip" \
  DESIGN/src/sections DESIGN/src/detail/03-models.md DESIGN/models \
  DESIGN/ui "${reports[@]}" \
  tools/build_design.py tools/build_models_pack.py tools/check_design.py \
  tools/make_design_submission_zip.sh tools/make_design_submission_zip.ps1 \
  tools/md2docx.py tools/docx_to_pdf.ps1 tools/design-fontconfig.conf \
  tools/render_puml.sh tools/render_html.sh tools/vendor/plantuml.jar tools/DESIGN-REPRODUCE.md \
  -x "*/.*" "*.DS_Store"

# 3) 提交说明
cat > "$stage/提交说明.txt" <<'EOF'
租安 LeaseGuard Part II Design 提交包（2026-11-19 修订）

必交：
1. LeaseGuard-Design-v1.0.pdf / .docx        主设计文档，覆盖设计摘要、系统架构、关键决策、设计模型、需求变更、界面设计、开放问题、AI 工具反思、参考文献和团队贡献。
2. LeaseGuard-Design-Models-v1.0.pdf / .docx 独立设计模型文件，收录设计图、逐图叙述、领域不变量和契约。

可复现：
3. LeaseGuard-Design-sources-v1.0.zip        正文、模型源图、渲染图、UI 原型、构建脚本和验证记录。

随附说明：
- 设计摘要、设计模型和界面设计使用同一宗押金争议，展示补证后的重新核算、确认失效和交接状态。
- 原型入口为 DESIGN/ui/leaseline/index.html，原型走查结果保存在 DESIGN/review/leaseline-validation-2026-11-19.md。
- 构建入口为 tools/DESIGN-REPRODUCE.md。源包包含已渲染 PNG，重新渲染图须另备 PlantUML。
- 课堂 PPT 单独按课程要求提交。主文档和独立模型文件均提供 PDF 及可编辑 DOCX。
- 设计案例使用合成数据，材料用于整理信息和提示风险。
EOF

for file in "$stage"/*; do
  mv -f -- "$file" "$OUT/"
done
ls -lh -- "$OUT"
