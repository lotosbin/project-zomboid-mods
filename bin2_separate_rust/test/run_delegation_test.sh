#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# 离线验证 ZombieBuddy 的 method delegation 能否作用于「实例方法 + void + @SuperCall」。
#
#   ZBSeparateRust 的补丁依赖这条路径；ZombieBuddy 自带测试只覆盖了 static 方法。
#
# 用法：./test/run_delegation_test.sh
# ---------------------------------------------------------------------------
set -euo pipefail

ITEM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_DIR="$ITEM_DIR/test"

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
JAR_BIN="$(dirname "$JAVAC")/jar"

for f in "$PZ_JAVA_DIR/projectzomboid.jar" "$ZB_JAR"; do
    [[ -f "$f" ]] || { echo "ERROR: not found: $f" >&2; exit 1; }
done

OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

SOURCES=()
while IFS= read -r file; do SOURCES+=("$file"); done < <(
    find "$TEST_DIR/zbseparaterust/test" -maxdepth 1 -name '*.java' \
        ! -name 'DifferentialTest.java' | sort
)

echo "== compiling =="
"$JAVAC" --release 25 -encoding UTF-8 -nowarn \
    -cp "$PZ_JAVA_DIR/projectzomboid.jar:$ZB_JAR" \
    -d "$OUT/classes" "${SOURCES[@]}"

printf 'Premain-Class: zbseparaterust.test.TestAgent\nCan-Redefine-Classes: true\nCan-Retransform-Classes: true\n' > "$OUT/agent.mf"
"$JAR_BIN" --create --file "$OUT/testagent.jar" \
    --manifest "$OUT/agent.mf" -C "$OUT/classes" zbseparaterust/test/TestAgent.class

echo "== running =="
"$JAVA" \
    -javaagent:"$OUT/testagent.jar" \
    --add-opens java.base/java.lang=ALL-UNNAMED \
    -cp "$OUT/classes:$PZ_JAVA_DIR/projectzomboid.jar:$ZB_JAR" \
    zbseparaterust.test.RunDelegationTest
