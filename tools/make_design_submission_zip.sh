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

# 2) 源文件包（Markdown、图源/PNG、幻灯片材料、canon/决策）
zip -qr "$OUT/LeaseGuard-Design-sources-v1.0.zip" \
  DESIGN/src/sections DESIGN/src/detail DESIGN/models \
  DESIGN/slides DESIGN/_shared \
  DESIGN/README.md DESIGN/DECISIONS.md DESIGN/status.md \
  tools/build_design.py tools/build_models_pack.py tools/check_design.py \
  -x "*/.*" "*.DS_Store"

# 3) 提交说明
cat > "$OUT/提交说明.txt" <<'EOF'
租安 LeaseGuard — Part II Design 提交包（2026-11-09）

必交：
1. LeaseGuard-Design-v1.0.pdf / .docx        —— 主设计文档（9 项交付物：Summary / 架构与决策 / 模型 / 需求变更 / UI/UX / 开放问题 / AI 反思 / 参考文献 / 贡献）
2. LeaseGuard-Design-Models-v1.0.pdf         —— 独立设计模型文件（11 张图 + 叙述 + 不变量 + 契约，27 页）

可复现：
3. LeaseGuard-Design-sources-v1.0.zip        —— Markdown 源、PlantUML/PNG、幻灯片材料、canon/决策与构建脚本

随附说明：
- 主文档当前 72 页；课程未设硬页数，团队正在评估是否进一步压缩（见 DESIGN/status.md）。
- UI/UX：流程、状态、A1 确认点与 375 px/WCAG 规则已定；视觉方案 v1 被团队否决并暂停，重启后回填 05 章与样张。
- 身份匿名：文档中统一使用成员1/2/3，不出现姓名与学号。
- 本材料为信息整理与风险提示，不构成法律意见；示例合同、金额与个人信息均为合成或脱敏数据。
EOF

echo "== $OUT =="
ls -lh "$OUT"
