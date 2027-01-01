#!/usr/bin/env bash
# 把本模组从仓库同步到 Project Zomboid 的两个本地目录。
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
MODID="bin2_ZVirusVaccine_SuBuffPotion"

WS="${PZ_WORKSHOP_DIR:-$HOME/Zomboid/Workshop}/$ITEM"
MODS="${PZ_MODS_DIR:-$HOME/Zomboid/mods}/$MODID"
MODID_SRC="$SRC/Contents/mods/$MODID"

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

if [ "$MODE" = "sync" ]; then
  sync_one "$SRC" "$WS"
  sync_one "$MODID_SRC" "$MODS"
  echo "完成：仓库改动已同步到游戏目录，可以直接进游戏上传 / 加载。"
else
  verify "$SRC" "$WS"
  verify "$MODID_SRC" "$MODS"
  echo "完成：两边与仓库完全一致。"
fi
