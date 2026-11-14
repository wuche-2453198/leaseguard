#!/usr/bin/env bash
# 生成 Canvas 提交包 v2.0（在 SRS 与建模文件定稿后运行）
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=".local/dist-srs"
V="v2.0"
mkdir -p "$OUT"

# 1) 主提交：SRS（规格文档）+ 建模文件（PDF）+ IDEA v2
cp "SRS/LeaseGuard-SRS-${V}.pdf" "$OUT/"
cp "SRS/LeaseGuard-SRS-${V}.docx" "$OUT/"
cp "SRS/LeaseGuard-建模文件-${V}.pdf" "$OUT/"
cp IDEA/v2/idea-brief-v2.pdf "$OUT/"

# 2) 建模文件源文件包（可复现；含 M 编号索引、PlantUML、PNG、原型 HTML/CSS）
rm -f "$OUT/LeaseGuard-建模文件源文件-${V}.zip"
zip -qr "$OUT/LeaseGuard-建模文件源文件-${V}.zip" \
  SRS/models SRS/mockups \
  -x "*/.*" "*.DS_Store" "*.docx"

# 3) 补充材料（AI 工件 + 一致性审计记录）
rm -f "$OUT/LeaseGuard-supplementary-${V}.zip"
zip -qr "$OUT/LeaseGuard-supplementary-${V}.zip" \
  SRS/supporting SRS/ai-artifacts SRS/review \
  -x "*/.*" "*.DS_Store"

# 4) 源文件与构建脚本（可选，便于复现）
rm -f "$OUT/LeaseGuard-sources-${V}.zip"
zip -qr "$OUT/LeaseGuard-sources-${V}.zip" \
  SRS/README.md SRS/src SRS/supporting SRS/models SRS/mockups SRS/_shared SRS/review \
  tools/build_fallback.py tools/md2docx.py tools/check_srs.py tools/render_puml.sh \
  tools/render_html.sh tools/make_submission_zip.sh tools/design-fontconfig.conf brand \
  -x "*/__pycache__/*" "*/.*" "*.DS_Store" "*.docx"

# 5) 提交说明
cat > "$OUT/提交说明.txt" <<'EOF'
租安 LeaseGuard — SRS v2.0 反馈后精简修订（2026-11-13）

必交：
1. LeaseGuard-SRS-v2.0.pdf / .docx          —— 规格文档（11 章 + 附录 A）
2. LeaseGuard-建模文件-v2.0.pdf             —— 建模文件（22 张图 + 索引 + 说明）
3. LeaseGuard-建模文件源文件-v2.0.zip       —— PlantUML/PNG/HTML/CSS 源文件

随附：
4. idea-brief-v2.pdf                        —— 前序 IDEA v2（4 页）
5. LeaseGuard-supplementary-v2.0.zip        —— 授权理由、AI 工件与审计记录（可选）
6. LeaseGuard-sources-v2.0.zip              —— Markdown 源、规范与构建脚本（可选）

说明：本材料为信息整理与风险提示，不构成法律意见；示例合同、金额与个人信息均为合成或脱敏数据。
引言中文与 400–800 words 的计数口径、成员实际贡献以及 AI 成本工时仍须按真实情况核对。
历史审核记录与 _shared 的旧预算不是当前结论；以本次 review 和 SRS 源稿为准。
Part II 变更日志的原始对照仍为归档的 2026-10-29 SRS；本次未改动 Design 或 PPT。
EOF

echo "== dist =="
ls -lh "$OUT"
