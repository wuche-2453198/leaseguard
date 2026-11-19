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
  DESIGN/ui DESIGN/_shared \
  DESIGN/README.md DESIGN/DECISIONS.md DESIGN/status.md docs/design-doc-map.md \
  "${reports[@]}" DESIGN/review/design-concision-review-2026-11-13.md \
  tools/build_design.py tools/build_models_pack.py tools/check_design.py \
  tools/make_design_submission_zip.sh \
  tools/md2docx.py tools/design-fontconfig.conf tools/render_puml.sh tools/render_html.sh tools/DESIGN-REPRODUCE.md \
  -x "*/.*" "*.DS_Store"

# 3) 提交说明
cat > "$stage/提交说明.txt" <<'EOF'
租安 LeaseGuard — Part II Design 提交包（2026-11-19 修订）

必交：
1. LeaseGuard-Design-v1.0.pdf / .docx        —— 主设计文档（9 项交付物：Summary / 架构与决策 / 模型 / 需求变更 / UI/UX / 开放问题 / AI 反思 / 参考文献 / 贡献）
2. LeaseGuard-Design-Models-v1.0.pdf / .docx —— 独立设计模型文件（设计图、叙述、不变量与契约）

可复现：
3. LeaseGuard-Design-sources-v1.0.zip        —— 正文、模型源图、渲染图、UI原型、构建脚本与验证记录

随附说明：
- 第 1、3、5 章通过同一押金争议解释业务架构、补证时序、状态和待办。第 6 章记录课堂反馈处置及 Part III 验证计划。
- 原型入口为 DESIGN/ui/leaseline/index.html。已执行的原型走查见 DESIGN/review/leaseline-validation-2026-11-19.md。
- 构建入口为 tools/DESIGN-REPRODUCE.md。源包含已渲染 PNG，重新渲染图须另备 PlantUML。
- 课堂 PPT 单独按课程要求提交。主文档与独立模型提供 PDF 和可编辑 DOCX。
- 设计案例使用合成数据，材料用于信息整理与风险提示。
EOF

for file in "$stage"/*; do
  mv -f -- "$file" "$OUT/"
done
ls -lh -- "$OUT"
