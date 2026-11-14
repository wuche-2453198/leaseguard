#!/usr/bin/env bash
# 生成 Part II Design 提交包（本地 .local/dist-design，不入库）
set -euo pipefail
cd "$(dirname "$0")/.."

OUT=".local/dist-design"
D=".local/deliverables/DESIGN"
rm -rf "$OUT"; mkdir -p "$OUT"

# 1) 主文档 + 设计模型文件（PDF/DOCX）
cp "$D/LeaseGuard-Design-v1.0.pdf"        "$OUT/"
cp "$D/LeaseGuard-Design-v1.0.docx"       "$OUT/"
cp "$D/LeaseGuard-Design-Models-v1.0.pdf" "$OUT/"
cp "$D/LeaseGuard-Design-Models-v1.0.docx" "$OUT/"

# 2) 源文件包（Markdown、图源/PNG、UI、canon/决策；PPT后续重制）
zip -qr "$OUT/LeaseGuard-Design-sources-v1.0.zip" \
  DESIGN/src/sections DESIGN/src/detail/03-models.md DESIGN/models \
  DESIGN/ui DESIGN/_shared \
  DESIGN/README.md DESIGN/DECISIONS.md DESIGN/status.md \
  DESIGN/review/build-report.md DESIGN/review/models-pack-report.md \
  DESIGN/review/check-report.md DESIGN/review/design-concision-review-2026-11-13.md \
  tools/build_design.py tools/build_models_pack.py tools/check_design.py \
  tools/md2docx.py tools/design-fontconfig.conf tools/render_puml.sh tools/render_html.sh tools/DESIGN-REPRODUCE.md \
  -x "*/.*" "*.DS_Store"

# 3) 提交说明
cat > "$OUT/提交说明.txt" <<'EOF'
租安 LeaseGuard — Part II Design 提交包（2026-11-13 修订）

必交：
1. LeaseGuard-Design-v1.0.pdf / .docx        —— 主设计文档（9 项交付物：Summary / 架构与决策 / 模型 / 需求变更 / UI/UX / 开放问题 / AI 反思 / 参考文献 / 贡献）
2. LeaseGuard-Design-Models-v1.0.pdf         —— 独立设计模型文件（11 张图 + 叙述 + 不变量 + 契约，规模见随包报告）

可复现：
3. LeaseGuard-Design-sources-v1.0.zip        —— 当前正文/完整模型源、PlantUML/PNG、UI原型、canon/决策、完整构建依赖与报告

随附说明：
- 主文档规模见随包构建报告；验收依据为九项覆盖、内容正确、一致性与可读性。
- UI/UX：「LeaseLine 租途线路」已定稿——10 屏全量 + 5 张移动样张；关键界面、确认规则及可用性计划见第5章，原型见 DESIGN/ui/。
- 身份说明：主文档使用团队实名，独立模型封面沿用成员编号；课程上传前由团队核对署名与学号要求。
- 复现入口：tools/DESIGN-REPRODUCE.md；图PNG已随包，重新渲染图须另备PlantUML。
- 课堂PPT单独课前上传，主文档、模型与UI/源文件包一并提交。
- 本材料为信息整理与风险提示，不构成法律意见；示例合同、金额与个人信息均为合成或脱敏数据。
EOF

echo "== $OUT =="
ls -lh "$OUT"
