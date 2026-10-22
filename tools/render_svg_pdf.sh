#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# render_svg_pdf.sh —— 把多页 A4 SVG 合成为一份 A4 PDF（Chrome --print-to-pdf）
#
# 用法：
#   tools/render_svg_pdf.sh <out.pdf> <page1.svg> [page2.svg ...]
#
# 示例：
#   tools/render_svg_pdf.sh IDEA/v2/idea-brief-v2.pdf IDEA/v2/page1.svg IDEA/v2/page2.svg ...
#
# 说明：
#   * 每页 SVG 按 210mm × 297mm 等比 contain 放入独立 A4 页，page-break-after 分页；
#   * @page { size: A4; margin: 0 }，适合 IDEA v2 的多页版面；
#   * 输出后校验 PDF 页数与输入 SVG 数一致。
#
# 环境变量：
#   CHROME_BIN   Chrome 可执行文件路径（默认 macOS 标准安装位置）
# ---------------------------------------------------------------------------
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CHROME_BIN="${CHROME_BIN:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

if [[ ${1:-} == "-h" || ${1:-} == "--help" || $# -lt 2 ]]; then
    sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'
    [[ ${1:-} == "-h" || ${1:-} == "--help" ]] && exit 0 || exit 1
fi

OUT="$1"; shift
if [[ ! -x "$CHROME_BIN" ]]; then
    echo "[render_svg_pdf] ERROR: 找不到 Chrome：$CHROME_BIN" >&2
    exit 2
fi
OUT_DIR="$(dirname "$OUT")"; mkdir -p "$OUT_DIR"
OUT_ABS="$(cd "$OUT_DIR" && pwd)/$(basename "$OUT")"

SVGS=()
for f in "$@"; do
    if [[ ! -f "$f" ]]; then
        echo "[render_svg_pdf] ERROR: SVG 不存在：$f" >&2
        exit 2
    fi
    SVGS+=("$(cd "$(dirname "$f")" && pwd)/$(basename "$f")")
done

TMP_DIR="$(mktemp -d "$ROOT/.tmp/svgpdf-XXXXXX")" || exit 2
PROFILE="$(mktemp -d "$ROOT/.tmp/chrome-XXXXXX")" || exit 2
cleanup() { rm -rf "$TMP_DIR" "$PROFILE"; }
trap cleanup EXIT INT TERM

HTML="$TMP_DIR/pages.html"
{
    echo '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
    echo '@page { size: A4; margin: 0; }'
    echo 'html,body { margin:0; padding:0; background:#fff; }'
    echo '.page { width:210mm; height:297mm; overflow:hidden; page-break-after:always;'
    echo '        display:flex; align-items:center; justify-content:center; }'
    echo '.page:last-child { page-break-after:auto; }'
    echo 'img { width:100%; height:100%; object-fit:contain; }'
    echo '</style></head><body>'
    for f in "${SVGS[@]}"; do
        uri="$(python3 - "$f" <<'PY'
import sys
from pathlib import Path
print(Path(sys.argv[1]).as_uri())
PY
)"
        echo "<div class=\"page\"><img src=\"$uri\" alt=\"\"></div>"
    done
    echo '</body></html>'
} > "$HTML"

echo "[render_svg_pdf] 输入 ${#SVGS[@]} 页 SVG"
"$CHROME_BIN" \
    --headless=new \
    --disable-gpu \
    --no-sandbox \
    --hide-scrollbars \
    --no-first-run \
    --no-default-browser-check \
    --allow-file-access-from-files \
    --run-all-compositor-stages-before-draw \
    --virtual-time-budget=3000 \
    --user-data-dir="$PROFILE" \
    --no-pdf-header-footer \
    --print-to-pdf="$OUT_ABS" \
    "file://$HTML" >"$TMP_DIR/chrome.log" 2>&1
rc=$?
if [[ ! -s "$OUT_ABS" ]]; then
    echo "[render_svg_pdf] ERROR: PDF 生成失败（Chrome exit=$rc）" >&2
    tail -20 "$TMP_DIR/chrome.log" >&2
    exit 3
fi

PAGES="$(pdfinfo "$OUT_ABS" 2>/dev/null | awk '/^Pages:/{print $2}')"
EXPECT=${#SVGS[@]}
echo "[render_svg_pdf] OK -> $OUT_ABS （${PAGES:-?} 页，期望 $EXPECT 页）"
if [[ -n "$PAGES" && "$PAGES" != "$EXPECT" ]]; then
    echo "[render_svg_pdf] WARN: PDF 页数与 SVG 数不一致，请检查 SVG 是否自带分页" >&2
    exit 4
fi
exit 0
