#!/usr/bin/env bash
# 程序化把 ~/Zomboid/Workshop/<item> 提交为工坊更新（绕过游戏内向导与原生确认框）。
#
#   ./run.sh "" ~/Zomboid/Workshop/MyMod          # 真实提交
#   ./run.sh "" ~/Zomboid/Workshop/MyMod --dry    # 只跑前七步校验链路，不提交
#   ./run.sh /path/to/ProjectZomboid ~/Zomboid/Workshop/MyMod
#
# 前置：
#   * Steam 客户端已登录；游戏没在跑也没关系；
#   * 物品的 workshop.txt 里已有有效 id=（本工具只做更新，不新建物品；首次上传仍走游戏内向导）；
#   * staging 必须是真实目录（rsync 同步），外置卷软链会 Operation not permitted —— 见 workshop_create.sop.md §8。
#
# 成功判据：Steam 客户端日志出现 `Upload finished for workshop item <id> : OK`（本工具自动盯），
# 日志路径可用 PZ_WORKSHOP_LOG 覆盖。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${1:-${PZ_GAME_DIR:-$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid}}"
WS_DIR="${2:-${PZ_WS_FOLDER:-}}"
DRY="${3:-}"

# ---- 统一成含 projectzomboid.jar 的目录 --------------------------------------
JAVA_DIR=""
for rel in "" "Contents/Java" "Project Zomboid.app/Contents/Java" "ProjectZomboid"; do
  cand="$GAME_DIR${rel:+/$rel}"
  if [ -f "$cand/projectzomboid.jar" ]; then JAVA_DIR="$cand"; break; fi
done
[ -n "$JAVA_DIR" ] || { echo "找不到 projectzomboid.jar，请把游戏目录作为第一个参数传入" >&2; exit 1; }

# ---- staging 目录必须显式指定：真实提交不能“自动挑最新的” --------------------
[ -n "$WS_DIR" ] || { echo "请把 staging 目录作为第二个参数传入，如 ~/Zomboid/Workshop/<item>" >&2; exit 1; }
[ -f "$WS_DIR/workshop.txt" ] || { echo "$WS_DIR 下没有 workshop.txt" >&2; exit 1; }

# ---- 选 javac（要 ≥ 游戏字节码版本；B42.21 是 Java 25）与 java ----------------
JAVAC=""
for c in "$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac" \
         "$(command -v javac 2>/dev/null || true)"; do
  [ -n "$c" ] && [ -x "$c" ] && { JAVAC="$c"; break; }
done
[ -n "$JAVAC" ] || { echo "找不到 javac（需要 JDK ≥ 游戏版本）" >&2; exit 1; }

JAVA=""
for c in "$JAVA_DIR/../PlugIns/jre-aarch64/Contents/Home/bin/java" \
         "$JAVA_DIR/../PlugIns/jre-x86_64/Contents/Home/bin/java" \
         "$JAVA_DIR/jre64/bin/java" "$JAVA_DIR/jre/bin/java" \
         "$(command -v java 2>/dev/null || true)"; do
  [ -n "$c" ] && [ -x "$c" ] && { JAVA="$c"; break; }
done
[ -n "$JAVA" ] || { echo "找不到 java" >&2; exit 1; }

OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

echo "== game dir : $JAVA_DIR"
echo "== workshop : $WS_DIR"
echo "== mode     : ${DRY:-(真实提交)}"
echo "== javac    : $JAVAC"
echo "== java     : $JAVA"
echo

"$JAVAC" -nowarn -cp "$JAVA_DIR/projectzomboid.jar" -d "$OUT" "$HERE/WorkshopPublish.java"

# 必须 cwd 到游戏目录：steam_appid.txt 是相对路径读取的
cd "$JAVA_DIR"
PZ_JAVA_DIR="$JAVA_DIR" \
  "$JAVA" -Djava.library.path="$JAVA_DIR" -Dzomboid.steam=1 -Djava.awt.headless=true \
          --enable-native-access=ALL-UNNAMED \
          -cp "$JAVA_DIR/projectzomboid.jar:$OUT" WorkshopPublish "$WS_DIR" $DRY
