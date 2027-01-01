#!/usr/bin/env bash
# 把 bin2_b42 工坊包同步到 Project Zomboid 的本地目录。
#
# bin2_b42 是多子模组工坊包：一个工坊物品（id=3628652563）里有 4 个子模组。
# 同步目标：
#   ~/Zomboid/Workshop/bin2_b42/            ← 上传向导从这一整层读
#   ~/Zomboid/mods/<每个子模组目录名>/       ← 本地加载按子模组逐个来，
#                                              不是 ~/Zomboid/mods/bin2_b42
#                                              （物品根没有 mod.info，游戏不认）
#
# 目标必须是真实目录，不能是指向外置卷的软链：
# 游戏进程没有外置卷读权限，软链会让它报
#   FileNotFoundException: ... (Operation not permitted)
# 上传向导再把该 IO 异常显示成「preview.png 无法读取 / 格式错误」。
#
# 用法：
#   ./sync.sh                              # 同步 + 一致性核对
#   ./sync.sh --check                      # 只核对，不改动
#   PZ_WORKSHOP_DIR=... PZ_MODS_DIR=... ./sync.sh   # 换游戏目录

set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ITEM="$(basename "$SRC")"
MODS_ROOT="$SRC/Contents/mods"

WS="${PZ_WORKSHOP_DIR:-$HOME/Zomboid/Workshop}/$ITEM"

MODE="sync"
[ "${1:-}" = "--check" ] && MODE="check"

die() { printf '错误：%s\n' "$*" >&2; exit 1; }

# 目标是软链时直接失败，不做自动删除：先让人看清它指向哪里
check_target() {
  if [ -L "$1" ]; then
    {
      printf '错误：%s 是软链 -> %s\n' "$1" "$(readlink "$1")"
      printf '  软链会让游戏读不到文件。先删掉再重跑：rm -f "%s"\n' "$1"
    } >&2
    exit 1
  fi
}

verify() { # $1=源 $2=目标
  [ -d "$2" ] || die "目标不存在：$2"
  if diff -r "$1" "$2" >/dev/null 2>&1; then
    echo "  一致  $2"
  else
    echo "  差异  $2" >&2
    diff -r "$1" "$2" >&2 || true
    exit 1
  fi
}

sync_one() { # $1=源 $2=目标
  check_target "$2"
  mkdir -p "$2"
  rsync -a --delete "$1/" "$2/"
  verify "$1" "$2"
}

echo "物品：$ITEM"

# 1) 工坊 staging：整层同步（含根 workshop.txt / preview.png；Contents 外的
#    tools/ 会被游戏自动忽略——打包只收 Contents/）
if [ "$MODE" = "sync" ]; then
  sync_one "$SRC" "$WS"
else
  verify "$SRC" "$WS"
fi

# 2) 本地加载：每个子模组目录单独一个
for d in "$MODS_ROOT"/*/; do
  name="$(basename "$d")"
  target="${PZ_MODS_DIR:-$HOME/Zomboid/mods}/$name"
  if [ "$MODE" = "sync" ]; then
    sync_one "$d" "$target"
  else
    verify "$d" "$target"
  fi
done

# 3) 常见历史遗留：~/Zomboid/mods/bin2_b42 是指向外置卷的软链，
#    物品根没有 mod.info，游戏不认它，反而会触发 Operation not permitted
if [ -L "${PZ_MODS_DIR:-$HOME/Zomboid/mods}/$ITEM" ]; then
  {
    printf '\n提醒：%s/%s 是遗留软链 -> %s\n' \
      "${PZ_MODS_DIR:-$HOME/Zomboid/mods}" "$ITEM" "$(readlink "${PZ_MODS_DIR:-$HOME/Zomboid/mods}/$ITEM")"
    printf '  物品根没有 mod.info，游戏不会加载它；且它指向外置卷，会让 console.txt 报 Operation not permitted。\n'
    printf '  建议删除：rm -f "%s/%s"\n' "${PZ_MODS_DIR:-$HOME/Zomboid/mods}" "$ITEM"
  } >&2
fi

if [ "$MODE" = "sync" ]; then
  echo "完成：仓库改动已同步到游戏目录，可以直接进游戏上传 / 加载。"
else
  echo "完成：两边与仓库完全一致。"
fi
