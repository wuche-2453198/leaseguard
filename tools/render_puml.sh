#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# render_puml.sh —— 批量渲染 SRS/models/puml/*.puml → SRS/models/png/*.png
#
# 用法：
#   tools/render_puml.sh                       # 渲染全部
#   tools/render_puml.sh --only uc-            # 只渲染文件名含 uc- 的
#   tools/render_puml.sh --out /tmp/png        # 指定输出目录
#   tools/render_puml.sh --check               # 只做语法检查，不生成 PNG
#
# 说明：
#   * 使用 `!pragma layout smetana`（等价 CLI 参数 -Playout=smetana）避免依赖 Graphviz；
#   * PNG 以 200 dpi 输出（-Sdpi=200），满足 SRS 图表 ≥200dpi 的要求；
#   * 逐个文件渲染并单独报告错误（文件名 + PlantUML 错误行），失败时退出码非 0；
#   * 中文字体走 Java AWT，当前机器实测 PingFang SC / Heiti SC 均正常。
#
# 环境变量：
#   PLANTUML_JAR  默认 tools/vendor/plantuml.jar
#   JAVA_BIN      默认 java
#   PUML_DPI      默认 200
# ---------------------------------------------------------------------------
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

JAR="${PLANTUML_JAR:-$ROOT/tools/vendor/plantuml.jar}"
JAVA_BIN="${JAVA_BIN:-java}"
DPI="${PUML_DPI:-200}"

SRC_DIR="$ROOT/SRS/models/puml"
OUT_DIR="$ROOT/SRS/models/png"
ONLY=""
CHECK_ONLY=0

usage() {
    sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'
    exit "${1:-1}"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help) usage 0 ;;
        --src) SRC_DIR="$2"; shift 2 ;;
        --out) OUT_DIR="$2"; shift 2 ;;
        --only) ONLY="$2"; shift 2 ;;
        --check) CHECK_ONLY=1; shift ;;
        --dpi) DPI="$2"; shift 2 ;;
        *) echo "[render_puml] 未知参数：$1" >&2; usage 1 ;;
    esac
done

if [[ ! -f "$JAR" ]]; then
    echo "[render_puml] ERROR: 找不到 PlantUML jar：$JAR" >&2
    echo "              可从 https://plantuml.com/download 下载后放到 tools/vendor/plantuml.jar" >&2
    exit 2
fi
if ! command -v "$JAVA_BIN" >/dev/null 2>&1; then
    echo "[render_puml] ERROR: 找不到 java，请安装 JDK 17+（当前 PATH 中无 java）" >&2
    exit 2
fi
if [[ ! -d "$SRC_DIR" ]]; then
    echo "[render_puml] ERROR: 源目录不存在：$SRC_DIR" >&2
    exit 2
fi

FILES=()
while IFS= read -r f; do
    FILES+=("$f")
done < <(find "$SRC_DIR" -maxdepth 1 -type f -name '*.puml' | sort)

if [[ ${#FILES[@]} -eq 0 ]]; then
    echo "[render_puml] WARN: $SRC_DIR 下没有 .puml 文件，跳过。"
    exit 0
fi

if [[ -n "$ONLY" ]]; then
    FILTERED=()
    for f in "${FILES[@]}"; do
        [[ "$(basename "$f")" == *"$ONLY"* ]] && FILTERED+=("$f")
    done
    FILES=("${FILTERED[@]}")
    if [[ ${#FILES[@]} -eq 0 ]]; then
        echo "[render_puml] WARN: 没有文件名匹配 --only '$ONLY' 的 .puml"
        exit 0
    fi
fi

mkdir -p "$OUT_DIR"
# PlantUML 的 -o 相对路径是相对「输入文件所在目录」解析的，必须转绝对路径
OUT_DIR="$(cd "$OUT_DIR" && pwd)"
SRC_DIR="$(cd "$SRC_DIR" && pwd)"
TMP_LOG="$(mktemp "$ROOT/.tmp/puml-XXXXXX.log")" || exit 2
trap 'rm -f "$TMP_LOG"' EXIT

echo "[render_puml] jar=$JAR"
echo "[render_puml] 源：$SRC_DIR"
if [[ $CHECK_ONLY -eq 1 ]]; then
    echo "[render_puml] 输出：语法检查模式（不生成 PNG）"
else
    echo "[render_puml] 输出：${OUT_DIR} （dpi=${DPI}）"
fi
echo

OK=0
FAIL=0
FAILED_FILES=()
START_TS=$(date +%s)

for f in "${FILES[@]}"; do
    base="$(basename "$f")"
    stem="${base%.puml}"
    out_png="$OUT_DIR/$stem.png"
    if [[ $CHECK_ONLY -eq 1 ]]; then
        ARGS=(-tpng -checkonly)
    else
        rm -f "$out_png"
        ARGS=(-tpng -Sdpi="$DPI" -Playout=smetana)
    fi
    # 未显式声明 smetana 时给个提醒（CLI 已强制 smetana，不影响渲染）
    if ! grep -q "!pragma layout smetana" "$f" 2>/dev/null; then
        echo "[render_puml] HINT: $base 未写 '!pragma layout smetana'，已由命令行参数兜底"
    fi
    if ! grep -qE "@(startuml|startmindmap|startgantt|startjson|startyaml|startsalt|startwbs|startnwdiag|startditaa|startdot)" "$f" 2>/dev/null; then
        echo "[render_puml] FAIL: $base —— 缺少 @startuml/@startmindmap 等起始标记"
        FAIL=$((FAIL + 1)); FAILED_FILES+=("$base"); continue
    fi
    "$JAVA_BIN" -Djava.awt.headless=true -jar "$JAR" \
        "${ARGS[@]}" -charset UTF-8 -o "$OUT_DIR" "$f" >"$TMP_LOG" 2>&1
    rc=$?
    if [[ $rc -ne 0 ]] || { [[ $CHECK_ONLY -eq 0 ]] && [[ ! -s "$out_png" ]]; }; then
        echo "[render_puml] FAIL: $f （exit=${rc}）"
        sed -n '1,8p' "$TMP_LOG" | sed 's/^/    /'
        FAIL=$((FAIL + 1)); FAILED_FILES+=("$base")
        continue
    fi
    if [[ $CHECK_ONLY -eq 0 ]]; then
        # 检查疑似错误图（PlantUML 语法错误时仍会输出一张错误提示 PNG）
        if grep -qiE "syntax error|error line|cannot find|some diagram description contains errors" "$TMP_LOG"; then
            echo "[render_puml] FAIL: $base —— PlantUML 报告语法错误"
            sed -n '1,8p' "$TMP_LOG" | sed 's/^/    /'
            FAIL=$((FAIL + 1)); FAILED_FILES+=("$base")
            continue
        fi
        size="$(stat -f%z "$out_png" 2>/dev/null || stat -c%s "$out_png" 2>/dev/null)"
        dim="$(python3 - "$out_png" <<'PY' 2>/dev/null || true
import sys
try:
    from PIL import Image
    with Image.open(sys.argv[1]) as im:
        print("%dx%d" % im.size)
except Exception:
    pass
PY
)"
        if [[ -n "$dim" ]]; then
            width="${dim%x*}"
            if [[ "$width" =~ ^[0-9]+$ ]] && (( width < 400 )); then
                echo "[render_puml] WARN: $base 宽度仅 ${width}px，插入 docx 后可能偏小（建议提高 dpi 或拆分图）"
            fi
        fi
        echo "[render_puml] OK: $base -> png/$stem.png （${size}B${dim:+, $dim}）"
    else
        echo "[render_puml] OK: $base 语法检查通过"
    fi
    OK=$((OK + 1))
done

END_TS=$(date +%s)
echo
echo "[render_puml] 汇总：OK=$OK FAIL=$FAIL 用时=$((END_TS - START_TS))s"
if [[ $FAIL -gt 0 ]]; then
    echo "[render_puml] 失败文件：" >&2
    printf '  - %s\n' "${FAILED_FILES[@]}" >&2
    exit 1
fi
exit 0
