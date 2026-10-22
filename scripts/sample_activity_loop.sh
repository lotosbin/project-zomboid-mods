#!/usr/bin/env bash
# 活动采样循环：按固定间隔把 ① 的在线人数追加进 docs/server-ops/activity-samples.csv
#
# 为什么要攒时间点：单点读数（比如"早上 9 点 0 人"）证明不了任何事——另一个服在那个点也是 0。
# 判断"晚上到底有没有人"只能看一串时刻。同机同刻的 A2S 与 RCON 只算仪器交叉验证，不算多一个样本。
#
# 用法：
#   scripts/sample_activity_loop.sh                # 默认 13 次 × 600 秒（20:00–22:00）
#   scripts/sample_activity_loop.sh 6 300          # 6 次 × 300 秒
#   CSV=/tmp/t.csv scripts/sample_activity_loop.sh 2 5   # 试跑，别污染真表
#   ALERT_MIN=2 scripts/sample_activity_loop.sh 11 600   # 补采轮：只有到 2 人才叫人
#
# 退出码：**0 = 正常跑完**（哪怕中间有采样失败）；**3 = 达到告警阈值（默认 1 人）主动提前结束**。
# 那个 3 是故意的：这轮跑在无人值守的后台作业里，而作业**只在结束时**叫醒人，
# 所以"有人了"必须让它当场结束、立刻有人处理（渠道要在同一刻做 A2S 交叉验证）。
# 收到 3 之后：去报名字，然后**补一轮**把剩下的点采完。
# **补采轮用 ALERT_MIN=2**：人还在线上时，要量的是"他待多久"，不是每次都被叫醒；
# 而"出现第二个人"才是要立刻叫人的事件。原始字节 hex 与告警开关无关，照样会落盘。
# 只读：底层调 scripts/pz_rcon.py，它硬编码只允许 players/help/showoptions。

set -u

TIMES="${1:-13}"
INTERVAL="${2:-600}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CSV="${CSV:-$REPO/docs/server-ops/activity-samples.csv}"
# 失败也要落盘：否则"服务器挂了"与"没人来"在表里长得一模一样（都是没有行）。
FAILLOG="${FAILLOG:-$REPO/docs/server-ops/activity-failures.log}"
PY="${PYTHON:-python3}"
ALERT_MIN="${ALERT_MIN:-1}"
# ALERT_IGNORE：这些**角色名**不算"有人"（典型用法是填主人自己的角色，如 '-bin2'）。
# 仍照原样写进 CSV 与 raw log，只影响"要不要叫醒我"这个判断。
# 为什么需要它：昨天白天抓到的那个人是**独自在线**（count=1），
# 而主人在线也是 count=1 ⇒ 阈值 1 会被主人反复触发、又不该为此漏掉陌生人。
ALERT_IGNORE="${ALERT_IGNORE:-}"

echo "[采样] 开始 $(date '+%F %T %Z')  次数=$TIMES  间隔=${INTERVAL}s  目标表=$CSV"

FAIL=0
for i in $(seq 1 "$TIMES"); do
  # 从本次开始的时刻算间隔，而不是"跑完再睡"——否则每次都漂移约 10 秒（RCON 握手 + 两次查询），
  # 13 次下来错过 20:00/20:10… 这些整点，和同事的 A2S 点（20:30 / 21:00）也对不齐。
  T0=$(date +%s)
  out=$("$PY" "$REPO/scripts/pz_rcon.py" sample --csv "$CSV" 2>&1)
  code=$?
  if [ "$code" -eq 0 ]; then
    echo "[$i/$TIMES] $out"
    # 告警阈值放在这一层判断，而不是让小 pz_rcon 一有人就退 3：
    # 「人还在、要量他待多久」和「出现第二个人」是两件事，前者不该每 10 分钟打断循环一次。
    n=$(printf '%s' "$out" | sed -n 's/.*在线 \([0-9][0-9]*\)\/.*/\1/p' | head -1)
    # 先把被忽略的角色从"人数"里扣掉，再和阈值比。名单在输出里是 ['-bin2', '-SW'] 这种引号形式。
    if [ -n "$ALERT_IGNORE" ] && [ -n "$n" ]; then
      names=$(printf '%s' "$out" | sed -n 's/.*\[\(.*\)\].*/\1/p' | head -1)
      ign_n=0
      IFS=',' read -ra ign <<< "$ALERT_IGNORE"
      for x in "${ign[@]}"; do
        case "$names" in *"'$x'"*) ign_n=$((ign_n + 1)) ;; esac
      done
      n=$((n - ign_n))
      [ "$n" -lt 0 ] && n=0
    fi
    if [ -n "$n" ] && [ "$n" -ge "$ALERT_MIN" ]; then
      echo "[$i/$TIMES] *** 在线 ${n} 人 >= 告警阈值 ${ALERT_MIN} —— 这轮提前结束，去报名字 ***"
      echo "[采样] 因『有人在线』提前结束于 $(date '+%F %T %Z')（第 $i/$TIMES 次之后）"
      echo "[采样] 剩下的点：处理完告警后要再补一轮（补采轮可设 ALERT_MIN=2）"
      exit 3
    fi
  else
    # 采样失败不中止整轮：记下来继续，缺的点就是缺的点。
    # 但**失败必须留痕**：只留在作业输出里，作业一结束就没了 ⇒ 表里既没有"0"也没有"失败"，
    # 读表的人只会看到"这段时间没有行"，而"没有行"会被误读成"没异常"。
    # 2026-10-22 那次全服失联就是这么被埋掉的（0/36 成功，磁盘上却没留下任何痕迹）。
    FAIL=$((FAIL + 1))
    printf '%s\tcode=%s\t%s\n' "$(date '+%F %T')" "$code" \
      "$(printf '%s' "$out" | tr '\n' ' ' | tr '\t' ' ' | cut -c1-240)" >> "$FAILLOG"
    echo "[$i/$TIMES] 采样失败（code=${code}）：$out" >&2
  fi
  if [ "$i" -lt "$TIMES" ]; then
    SLEEP=$((INTERVAL - ($(date +%s) - T0)))
    [ "$SLEEP" -gt 0 ] && sleep "$SLEEP"
  fi
done

echo "[采样] 结束 $(date '+%F %T %Z')  成功 $((TIMES - FAIL))/$TIMES"
exit 0
