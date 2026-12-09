#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# 差分回放测试：Java 原生公式 vs Rust 实现。
#
#   不启动游戏。用固定种子的伪随机输入跑几十万组，
#   要求两侧的接触类型与推移坐标完全一致（逐位）。
#
# 用法：./test/run_differential_test.sh
# ---------------------------------------------------------------------------
set -euo pipefail

ITEM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MOD_VERSION="${MOD_VERSION:-42.21}"
SRC_DIR="$ITEM_DIR/Contents/mods/ZBSeparateRust/$MOD_VERSION/src"
TEST_DIR="$ITEM_DIR/test"
RUST_DIR="$ITEM_DIR/rust"

PZ_JAVA_DIR="${PZ_JAVA_DIR:-$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java}"
ZB_JAR="${ZB_JAR:-$PZ_JAVA_DIR/ZombieBuddy.jar}"

pick_javac() {
    local candidates=() c ver
    [[ -n "${JAVAC:-}" ]] && candidates+=("$JAVAC")
    candidates+=("$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac")
    [[ -n "${JAVA_HOME:-}" ]] && candidates+=("$JAVA_HOME/bin/javac")
    candidates+=("$(command -v javac 2>/dev/null || true)")
    for c in "${candidates[@]}"; do
        [[ -n "$c" && -x "$c" ]] || continue
        ver="$("$c" -version 2>&1 | sed -E 's/^[^0-9]*([0-9]+).*/\1/' | head -1)"
        if [[ -n "$ver" && "$ver" -ge 25 ]]; then printf '%s\n' "$c"; return 0; fi
    done
    return 1
}
JAVAC="$(pick_javac)" || { echo "ERROR: 需要 JDK >= 25" >&2; exit 1; }
JAVA="$(dirname "$JAVAC")/java"

LIB_NAME="zbseparaterust"
case "$(uname -s)" in
    Darwin) LIB_EXT="dylib" ;;
    Linux)  LIB_EXT="so" ;;
    *)      LIB_EXT="dll" ;;
esac
LIB="$(cd "$RUST_DIR" && find target/release -maxdepth 1 \( -name "$LIB_NAME.$LIB_EXT" -o -name "lib$LIB_NAME.$LIB_EXT" \) | head -1)"
if [[ -z "$LIB" ]]; then
    echo "== building rust lib =="
    (cd "$RUST_DIR" && cargo build --release)
    LIB="$(cd "$RUST_DIR" && find target/release -maxdepth 1 \( -name "$LIB_NAME.$LIB_EXT" -o -name "lib$LIB_NAME.$LIB_EXT" \) | head -1)"
fi
[[ -n "$LIB" ]] || { echo "ERROR: Rust 产物没找到，先跑 build.sh" >&2; exit 1; }
LIB="$RUST_DIR/$LIB"

OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

# RustBridge 按"自己所在目录"找库：测试里 class 目录是 $OUT/classes，
# 其父目录就是 $OUT，所以把库放到 $OUT。
# （cargo 产出的是 libzbseparaterust.dylib，而加载器要的是无前缀的 zbseparaterust.dylib。）
LIBDIR="$OUT"
cp "$LIB" "$LIBDIR/$LIB_NAME.$LIB_EXT"

SOURCES=()
while IFS= read -r file; do SOURCES+=("$file"); done < <(find "$SRC_DIR" "$TEST_DIR" -name '*.java' | sort)

echo "== compiling test =="
"$JAVAC" --release 25 -encoding UTF-8 -nowarn \
    -cp "$PZ_JAVA_DIR/projectzomboid.jar:$ZB_JAR" \
    -d "$OUT/classes" "${SOURCES[@]}"

echo "== running differential test =="
# FFM 的受限方法需要 --enable-native-access
"$JAVA" --enable-native-access=ALL-UNNAMED \
    -Djava.library.path="$LIBDIR" \
    -cp "$OUT/classes" \
    zbseparaterust.test.DifferentialTest
