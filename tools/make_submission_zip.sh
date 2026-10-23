#!/usr/bin/env bash
# 生成 Canvas 提交包（在主提交件定稿后运行）
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="dist"
rm -rf "$OUT"; mkdir -p "$OUT"

# 1) 主提交：SRS + 审核报告 + IDEA v2
V="v1.1"
cp "SRS/LeaseGuard-SRS-${V}.pdf" "$OUT/"
cp "SRS/LeaseGuard-SRS-${V}.docx" "$OUT/"
[ -f SRS/LeaseGuard-SRS-方案与审核报告.pdf ] && cp SRS/LeaseGuard-SRS-方案与审核报告.pdf "$OUT/"
[ -f SRS/LeaseGuard-SRS-方案与审核报告.docx ] && cp SRS/LeaseGuard-SRS-方案与审核报告.docx "$OUT/"
cp IDEA/v2/idea-brief-v2.pdf "$OUT/"

# 2) 建模与原型（源 + 导出 + 索引）
zip -qr "$OUT/LeaseGuard-modelling-and-mockups.zip" \
  SRS/models SRS/mockups \
  -x "*/.*" "*.DS_Store"

# 3) 补充材料（AI 工件 + 评审材料）
zip -qr "$OUT/LeaseGuard-supplementary.zip" \
  SRS/ai-artifacts SRS/review \
  -x "*/.*" "*.DS_Store"

# 4) 源文件与构建脚本（可选，便于复现）
zip -qr "$OUT/LeaseGuard-sources.zip" \
  SRS/src SRS/_shared tools brand \
  -x "tools/vendor/*" "tools/__pycache__/*" "*/.*" "*.DS_Store"

echo "== dist =="
ls -lh "$OUT"
