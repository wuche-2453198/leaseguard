#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# render_html.sh —— 用 Chrome headless 给 HTML 原型截图（PNG）
#
# 用法：
#   tools/render_html.sh <src.html> <out.png> [width] [height] [scale]
# 默认：width=1600 height=1000 scale=1
#
# 示例：
#   tools/render_html.sh SRS/mockups/html/01-upload.html SRS/mockups/png/01-upload.png
#   tools/render_html.sh SRS/mockups/html/02-risk-list.html SRS/mockups/png/02-risk-list.png 1600 1000 2
#
# 环境变量：
#   CHROME_BIN       Chrome 可执行文件路径（默认 macOS 标准安装位置）
#   RENDER_WAIT_MS   页面渲染等待时间（默认 2500ms，含字体/布局稳定）
#   CHROME_EXTRA_ARGS 追加给 Chrome 的参数（空格分隔，可选）
#
# 说明：
#   * 支持 file:// 绝对路径与本地相对资源（CSS/图片/字体）；
#   * 临时 user-data-dir 建在工作区 .tmp/ 下，截图后自动删除；
#   * 截图完成后会校验 PNG 是否生成、尺寸与大小是否正常。
# ---------------------------------------------------------------------------
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

CHROME_BIN="${CHROME_BIN:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
RENDER_WAIT_MS="${RENDER_WAIT_MS:-2500}"

usage() {
    sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'
    exit "${1:-1}"
}

if [[ ${1:-} == "-h" || ${1:-} == "--help" || $# -lt 2 ]]; then
    usage 0
fi

SRC="$1"
OUT="$2"
WIDTH="${3:-1600}"
HEIGHT="${4:-1000}"
SCALE="${5:-1}"

if [[ ! -f "$SRC" ]]; then
    echo "[render_html] ERROR: HTML 不存在：$SRC" >&2
    exit 2
fi
if [[ ! -x "$CHROME_BIN" ]]; then
    echo "[render_html] ERROR: 找不到 Chrome：$CHROME_BIN" >&2
    echo "              可用 CHROME_BIN=/path/to/Chrome 指定。" >&2
    exit 2
fi

# 绝对路径（保留用户给的相对路径语义，统一转成绝对路径）
SRC_ABS="$(cd "$(dirname "$SRC")" && pwd)/$(basename "$SRC")"
OUT_DIR="$(dirname "$OUT")"
mkdir -p "$OUT_DIR"
OUT_ABS="$(cd "$OUT_DIR" && pwd)/$(basename "$OUT")"

# file:// URL（自动对空格 / 中文做百分号编码）
SRC_URL="$(python3 - "$SRC_ABS" <<'PY'
import sys
from pathlib import Path
print(Path(sys.argv[1]).resolve().as_uri())
PY
)" || { echo "[render_html] ERROR: 无法生成 file:// URL" >&2; exit 2; }

PROFILE="$(mktemp -d "$ROOT/.tmp/chrome-XXXXXX")" || exit 2
LOG="$(mktemp "$ROOT/.tmp/chrome-log-XXXXXX")" || exit 2
cleanup() {
    rm -rf "$PROFILE" "$LOG"
}
trap cleanup EXIT INT TERM

echo "[render_html] $SRC"
echo "[render_html]   window=${WIDTH}x${HEIGHT} scale=${SCALE} wait=${RENDER_WAIT_MS}ms"
echo "[render_html]   URL=$SRC_URL"

# shellcheck disable=SC2086
"$CHROME_BIN" \
    --headless=new \
    --disable-gpu \
    --no-sandbox \
    --disable-dev-shm-usage \
    --hide-scrollbars \
    --no-first-run \
    --no-default-browser-check \
    --disable-extensions \
    --allow-file-access-from-files \
    --default-background-color=FFFFFFFF \
    --force-device-scale-factor="$SCALE" \
    --window-size="${WIDTH},${HEIGHT}" \
    --user-data-dir="$PROFILE" \
    --virtual-time-budget="$RENDER_WAIT_MS" \
    --screenshot="$OUT_ABS" \
    ${CHROME_EXTRA_ARGS:-} \
    "$SRC_URL" >"$LOG" 2>&1
CHROME_RC=$?

if [[ "$CHROME_RC" -ne 0 ]]; then
    echo "[render_html] ERROR: 浏览器退出失败（Chrome exit=${CHROME_RC}）；已有 PNG 不能证明本次截图成功" >&2
    tail -20 "$LOG" >&2
    exit 3
fi

if [[ ! -s "$OUT_ABS" ]]; then
    echo "[render_html] ERROR: 截图失败（Chrome exit=${CHROME_RC}）" >&2
    tail -20 "$LOG" >&2
    exit 3
fi

SIZE_BYTES="$(stat -f%z "$OUT_ABS" 2>/dev/null || stat -c%s "$OUT_ABS")"
if [[ "$SIZE_BYTES" -lt 1000 ]]; then
    echo "[render_html] ERROR: 输出 PNG 过小（${SIZE_BYTES}B），可能渲染失败" >&2
    tail -20 "$LOG" >&2
    exit 3
fi

# 输出尺寸（优先 python-docx 同一运行环境里的 PIL，退化用 macOS sips）
DIM="$(python3 - "$OUT_ABS" <<'PY' 2>/dev/null || true
import sys
try:
    from PIL import Image
    with Image.open(sys.argv[1]) as im:
        print("%dx%d" % im.size)
except Exception:
    pass
PY
)"
if [[ -z "$DIM" ]]; then
    DIM="$(sips -g pixelWidth -g pixelHeight "$OUT_ABS" 2>/dev/null | awk '/pixelWidth|pixelHeight/{printf "%s ", $2}')"
fi

echo "[render_html] OK -> $OUT_ABS  (${SIZE_BYTES}B, ${DIM:-?})"
exit 0
