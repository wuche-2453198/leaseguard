#!/bin/bash
# 把 LeaseGuard Design 展示 v3.0 PPTX 用本机 PowerPoint 导成放映 PDF。
# 用法：bash tools/export_pptx_pdf.sh
# 说明：AppleEvent 导 PDF 需要 PowerPoint 无模态框。本机实测 save as PDF 会挂起，
#       常见原因是 macOS「允许 PowerPoint 访问文件夹」授权框或激活/字体替换对话框。
#       若某阶段超时，先看桌面是否有对话框（授权框点允许），关掉后重跑本脚本；
#       仍失败则用 PowerPoint 菜单「文件 > 导出 > PDF」手动导出到同一目标路径。
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PPTX="$ROOT/.local/dist-design-slides/LeaseGuard-Design-Slides-v3.0.pptx"
PDF="$ROOT/.local/dist-design-slides/LeaseGuard-Design-Slides-v3.0.pdf"

echo "== 阶段 1：探活 PowerPoint（20s）"
if ! osascript -e 'with timeout of 20 seconds' -e 'tell application "Microsoft PowerPoint" to count presentations' -e 'end timeout' >/dev/null 2>&1; then
  echo "PowerPoint 无响应：请先手动打开 PowerPoint 并关闭所有对话框，再重跑。" >&2
  exit 1
fi

echo "== 阶段 2：打开 PPTX（60s）"
if ! osascript -e 'with timeout of 60 seconds' -e "tell application \"Microsoft PowerPoint\" to open POSIX file \"$PPTX\"" -e 'end timeout' >/dev/null 2>&1; then
  echo "打开超时：检查桌面模态框后重跑；或手动双击打开该 PPTX 再跑阶段 3。" >&2
  exit 1
fi

echo "== 阶段 3：另存 PDF（540s）"
if ! osascript -e 'with timeout of 540 seconds' -e "tell application \"Microsoft PowerPoint\" to save active presentation in POSIX file \"$PDF\" as save as PDF" -e 'end timeout' >/dev/null 2>&1; then
  echo "导 PDF 超时：检查桌面模态框后重跑；或菜单 文件 > 导出 > PDF 手动导出到：" >&2
  echo "  $PDF" >&2
  exit 1
fi

echo "== 阶段 4：关闭文档并校验"
osascript -e 'with timeout of 30 seconds' -e 'tell application "Microsoft PowerPoint" to close active presentation saving no' -e 'end timeout' >/dev/null 2>&1 || true
if [ -s "$PDF" ]; then
  echo "OK: $PDF ($(stat -f%z "$PDF") bytes)"
  echo "下一步：逐页目检 PDF（重点看多行文本是否换行/裁字），再上传 Canvas。"
else
  echo "PDF 未生成：改用菜单 文件 > 导出 > PDF。" >&2
  exit 1
fi