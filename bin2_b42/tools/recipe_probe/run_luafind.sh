#!/usr/bin/env bash
# 复算「游戏内模组搜索框能不能搜到某个名字」。
#
# 背景(10-24):@QQ运营 指出游戏内搜索框的判定是 Lua **模式匹配**(string.find),
# 不是精确匹配 ⇒ 「搜不带魔法字符的子串」一定命中,「搜带 [] () + 的完整名」反而搜不到自己。
# 主模组线据此在名词表第九节里撤掉了自己原先那条错判据。
#
# 这个脚本跑的是**游戏自己的 Kahlua VM**(zombie.Lua.LuaManager + LuaCaller),
# 与 recipe_probe 同一条通路 —— 不用别的 Lua 解释器,因为模式匹配细节各方言有差异。
#
# 用法:
#   ./run.sh "<搜索词>" "<模组列表显示名>" ["<搜索词>" "<模组列表显示名>" ...]
# 例:
#   ./run.sh "YeseMarket" "YeseMarket[SP/MP]" \
#            "YeseMarket[SP/MP]" "YeseMarket[SP/MP]"
#
# 输出: 每组一行「命中/不中 <搜索词> <= <模组列表显示名>」+ 末行计数。
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"

JAVA_DIR="${PZ_GAME_DIR:-$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java}"
[ -d "$JAVA_DIR" ] || { echo "找不到游戏目录,请设 PZ_GAME_DIR" >&2; exit 1; }
[ -f "$JAVA_DIR/projectzomboid.jar" ] || { echo "找不到 projectzomboid.jar" >&2; exit 1; }

# 字节码版本高,必须 JDK >= 25
JAVAC=""
for c in "$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac" \
         "/Users/liubinbin/.local/share/mise/installs/java/25.0.4+101.0.LTS/bin/javac" \
         "$(command -v javac 2>/dev/null || true)"; do
  [ -x "$c" ] && { JAVAC="$c"; break; }
done
[ -n "$JAVAC" ] || { echo "找不到 javac(需要 JDK >= 25)" >&2; exit 1; }

# 用游戏自带的 JRE,保证与游戏同一运行时
JAVA=""
for c in "$JAVA_DIR/../PlugIns/jre-aarch64/Contents/Home/bin/java" \
         "$JAVA_DIR/../PlugIns/jre-x86_64/Contents/Home/bin/java" \
         "$JAVA_DIR/jre64/bin/java" "$JAVA_DIR/jre/bin/java"; do
  [ -x "$c" ] && { JAVA="$c"; break; }
done
[ -n "$JAVA" ] || { echo "找不到 java" >&2; exit 1; }

OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT
"$JAVAC" -nowarn -cp "$JAVA_DIR/projectzomboid.jar" -d "$OUT" "$HERE/LuaFindProbe.java" || exit 1

# cwd 必须是游戏的 Java 目录(引擎按相对路径解析 media/)
cd "$JAVA_DIR" || exit 1
"$JAVA" -Djava.awt.headless=true -cp "$OUT:$JAVA_DIR/projectzomboid.jar" LuaFindProbe "$@"
