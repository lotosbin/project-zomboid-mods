#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# ZBSeparateRust 构建脚本
#
#   1) 编译 Rust cdylib（zbseparaterust.dylib / .so / .dll）
#   2) 用 JDK 25 编译 Java 补丁，打包成 media/java/client/ZBSeparateRust.jar
#
# 用法：
#   ./build.sh              # 编译 + 打包
#   ./build.sh clean        # 清理
#
# 环境变量：
#   PZ_JAVA_DIR  游戏 Java 目录（含 projectzomboid.jar）
#   ZB_JAR       ZombieBuddy.jar 路径（编译期注解来源）
#   JAVAC        javac 可执行文件（必须是 >= 25）
# ---------------------------------------------------------------------------
set -euo pipefail

ITEM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MOD_VERSION="${MOD_VERSION:-42.21}"
MOD_DIR="$ITEM_DIR/Contents/mods/ZBSeparateRust"
VERSION_DIR="$MOD_DIR/$MOD_VERSION"
SRC_DIR="$VERSION_DIR/src"
RUST_DIR="$ITEM_DIR/rust"
OUT_DIR="$ITEM_DIR/build/classes"
JAR_OUT="$VERSION_DIR/media/java/client/ZBSeparateRust.jar"

PZ_JAVA_DIR="${PZ_JAVA_DIR:-$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java}"
ZB_JAR="${ZB_JAR:-$PZ_JAVA_DIR/ZombieBuddy.jar}"

if [[ "${1:-}" == "clean" ]]; then
    rm -rf "$ITEM_DIR/build" "$RUST_DIR/target"
    echo "cleaned"
    exit 0
fi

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
JAVAC="$(pick_javac)" || { echo "ERROR: 需要 JDK >= 25；可用 JAVAC=... 指定" >&2; exit 1; }
JAVA="$(dirname "$JAVAC")/java"
JAR_BIN="$(dirname "$JAVAC")/jar"

for f in "$PZ_JAVA_DIR/projectzomboid.jar" "$ZB_JAR"; do
    [[ -f "$f" ]] || { echo "ERROR: not found: $f" >&2; exit 1; }
done

echo "== Rust build =="
(cd "$RUST_DIR" && cargo build --release)
LIB_NAME="zbseparaterust"
case "$(uname -s)" in
    Darwin) LIB_EXT="dylib" ;;
    Linux)  LIB_EXT="so" ;;
    *)      LIB_EXT="dll" ;;
esac
LIB_SRC="$(cd "$RUST_DIR" && find target/release -maxdepth 1 \( -name "$LIB_NAME.$LIB_EXT" -o -name "lib$LIB_NAME.$LIB_EXT" \) | head -1)"
[[ -n "$LIB_SRC" ]] || { echo "ERROR: Rust 产物没找到（找 $LIB_NAME.$LIB_EXT 或 lib$LIB_NAME.$LIB_EXT）" >&2; exit 1; }
LIB_DEST="$VERSION_DIR/media/java/client/$LIB_NAME.$LIB_EXT"
mkdir -p "$(dirname "$LIB_DEST")"
cp "$RUST_DIR/$LIB_SRC" "$LIB_DEST"
echo "  lib   : $LIB_DEST"

echo "== Java build =="
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR" "$(dirname "$JAR_OUT")"

SOURCES=()
while IFS= read -r file; do SOURCES+=("$file"); done < <(find "$SRC_DIR" -name '*.java' | sort)
[[ ${#SOURCES[@]} -gt 0 ]] || { echo "ERROR: 没有 Java 源码" >&2; exit 1; }

"$JAVAC" --release 25 -encoding UTF-8 -nowarn \
    -cp "$PZ_JAVA_DIR/projectzomboid.jar:$ZB_JAR" \
    -d "$OUT_DIR" "${SOURCES[@]}"

rm -f "$JAR_OUT"
"$JAR_BIN" --create --file "$JAR_OUT" -C "$OUT_DIR" .
echo "  jar   : $JAR_OUT"
