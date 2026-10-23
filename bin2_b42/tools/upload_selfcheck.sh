#!/usr/bin/env bash
# 上传前自检（@human 说"传"之后、上传之前跑这一条）
# 判据全在脚本里, 不靠记忆:
#   1) 版本号四处一致 (mod.info / workshop.txt 描述行 / 两份 Changelog 顶部)
#   2) 工作树干净 (docs/server-ops/ 那三个是巡检脚本持续写的日志, 不算)
#   3) 配方探针 16 条全过 (游戏自带解析器离线跑, 结尾 ALL RECIPES PARSED + exit 0)
#   4) 所有涉流体配方的 -fluid 量一致 (1.7.4 起全是 0.5)
#   5) 配方名与译名表双向无缺无多 (译名表的 $schema 键不算)
#   6) 两份 Changelog 的 1.7.4 段逐字一致 (上传后工坊显示的是上传包里那一份)
#   7) 已发布留档仍是原样 (docs/xhs/check_archive_integrity.py)
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT" || exit 1
MOD="bin2_b42/Contents/mods/bin2_extension/42.19.0"
REC="$MOD/media/scripts/recipes/bin2_Recipes.txt"
fail=0
ok(){ echo "  ✓ $1"; }
bad(){ echo "  ✗ $1"; fail=1; }

echo "== 1) 版本号 =="
v_mod=$(grep -m1 '^modversion=' "$MOD/mod.info" | cut -d= -f2)
# workshop.txt 里有**两个**版本号: 当前版(v1.7.4) 与 EOL 归档说明里的(v1.0.4)
# ⇒ 取「bin2 扩展」那一行里的第一个, 别把 EOL 那个当当前版
v_ws=$(grep -m1 'bin2 扩展' bin2_b42/workshop.txt | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1)
v_cl=$(grep -m1 -oE '版本 [0-9]+\.[0-9]+\.[0-9]+' bin2_b42/Changelog.txt | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')
v_cl2=$(grep -m1 -oE '版本 [0-9]+\.[0-9]+\.[0-9]+' "$MOD/Changelog.txt" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')
echo "  mod.info=$v_mod  workshop.txt=$v_ws  Changelog(根)=$v_cl  Changelog(上传包)=$v_cl2"
# workshop.txt 那个带 'v' 前缀, 去掉再比
v_ws_n=${v_ws#v}
if [ "$v_mod" = "$v_ws_n" ] && [ "$v_mod" = "$v_cl" ] && [ "$v_mod" = "$v_cl2" ]; then
  ok "四处一致 (mod.info / workshop.txt / Changelog×2)"
else
  bad "四处不一致: mod=$v_mod ws=$v_ws_n cl=$v_cl cl2=$v_cl2"
fi

echo "== 2) 工作树 =="
# ★ 用 git diff 比**内容**、不用 git status 看 stat 缓存：
#   git status 会把 index 的 stat-cache 过期的文件报成 M（内容其实没变）⇒ 假阳性。
#   2026-10-24 实测踩到过两次：① stat 缓存过期 ② 「下次发用」稿源的生成产物目录未被忽略。
#   docs/server-ops/ 那三个是巡检脚本持续写的日志，不算。
dirty=""
dirty="$dirty$(git diff --name-only -- . | grep -v '^docs/server-ops/')\n"
dirty="$dirty$(git diff --cached --name-only -- . | grep -v '^docs/server-ops/')\n"
dirty="$dirty$(git ls-files --others --exclude-standard -- . | grep -v '^docs/server-ops/')\n"
dirty=$(printf '%b' "$dirty" | grep -v '^$' | grep -v '^$' | sort -u)
if [ -z "$dirty" ]; then
  ok "干净（内容级：已跟踪文件与 HEAD 逐字节一致，且无未跟踪文件）"
else
  bad "有未提交改动:"; printf '%s\n' "$dirty"
fi

echo "== 3) 配方探针 =="
out=$(bash bin2_b42/tools/recipe_probe/run.sh "$REC" 2>&1); rc=$?
echo "$out" | tail -1
[ $rc -eq 0 ] && echo "$out" | grep -q 'ALL RECIPES PARSED' && ok "16 条解析全过" || bad "探针未过 (exit=$rc)"

echo "== 4) 涉流体配方的量 =="
badamt=$(grep -nE '^\s*-fluid' "$REC" | grep -vE '\-fluid 0\.5 ')
[ -z "$badamt" ] && ok "全是 0.5" || { bad "有非 0.5 的:"; echo "$badamt"; }

echo "== 5) 配方名 ↔ 译名表 =="
python3 - <<'PY'
import json,re,sys
d=json.load(open('bin2_b42/Contents/mods/bin2_extension/42.19.0/media/lua/shared/Translate/CN/Recipes.json',encoding='utf-8'))
d.pop('$schema',None)
s=open('bin2_b42/Contents/mods/bin2_extension/42.19.0/media/scripts/recipes/bin2_Recipes.txt',encoding='utf-8').read()
n=re.findall(r'craftRecipe\s+(\w+)', s)
miss=set(d)-set(n); extra=set(n)-set(d)
print(f"  配方 {len(n)} 条 / 译名 {len(d)} 条")
if miss or extra:
    print("  ✗ 译名表有配方没有:", sorted(miss)); print("  ✗ 配方有译名表没有:", sorted(extra)); sys.exit(1)
print("  ✓ 双向无缺无多")
PY
[ $? -eq 0 ] || fail=1

echo "== 6) 两份 Changelog 的 1.7.4 段逐字一致 =="
python3 - <<'PY'
def seg(p):
    s=open(p,encoding='utf-8').read(); i=s.find('版本 1.7.4'); j=s.find('版本 1.7.3')
    return s[i:j]
a=seg('bin2_b42/Changelog.txt'); b=seg('bin2_b42/Contents/mods/bin2_extension/42.19.0/Changelog.txt')
print(f"  根 {len(a)} 字符 / 上传包 {len(b)} 字符")
print("  ✓ 逐字一致" if a==b else "  ✗ 不一致")
raise SystemExit(0 if a==b else 1)
PY
[ $? -eq 0 ] || fail=1

echo "== 7) 已发布留档仍是原样 =="
python3 docs/xhs/check_archive_integrity.py 2>&1 | tail -1
python3 docs/xhs/check_archive_integrity.py >/dev/null 2>&1 && ok "留档未被改动" || bad "留档被改动过"

# ★★ 第 8 项（2026-10-24 新增）：工坊页描述的**提交串**字节数
#   ★ 上限 8000 是**字节**不是字符（Steamworks k_cchPublishedDocumentDescriptionMax：
#     "The maximum size in bytes that a Workshop item description can be"）⇒ 汉字 3 字节/字。
#     ★★ 别按字符算余量：2026-10-19 橙子社区经济模组就是按字符看着够、实收 8015 字节被回 EResult 8。
#   ★ 提交串 = description + "\n\nWorkshop ID: <id>" + 每个模组一行 "\nMod ID: <id>"
#     （Mod ID 行来自 validateContents()）
#   ★★ ★ Mod ID 行数 ≠ 模组目录数！★ 引擎的 validateModFolder 会遍历每个模组目录下的
#     **每个版本子目录**，凡是版本号落在 [minRequiredVersion, 当前游戏版本] 区间内的
#     就读它的 mod.info 取 id=、并**累加**（contains 去重）⇒ ★★ 一个模组目录可以出多行。
#     ★ 引擎实测（42.21）：本物品 4 个模组目录 ⇒ **7 行 Mod ID** ⇒ 提交串 6848 字节。
#   ★ 量法坑：description= 是多行字段，**必须 read()+split('\n') 后剥前缀**；
#     用 open() 文本模式迭代会让每行自带行尾 \n、再用 \n 拼一遍 ⇒ 多算「行数」个字节。
echo "== 8) 工坊页描述提交串字节数 =="
python3 - <<'PY'
import os,sys
lines=open('bin2_b42/workshop.txt',encoding='utf-8').read().split('\n')
desc='\n'.join(l[len('description='):] for l in lines if l.startswith('description='))

# ★★ 复刻 SteamWorkshopItem.validateModFolder 的选版本规则（★ javap 实锤）
#   版本目录名 -> int：42.19.0 -> 42019（★ getGameVersionIntFromName：major*1000+minor）
#   区间 = [ChooseGameInfo.getMinRequiredVersion(), Core.getGameVersion()] = [42000, 42021]
MIN_VER, CUR_VER = 42000, 42021
def vint(name):
    if name == 'common': return 0
    p = name.split('.')
    try: a = int(p[0]); b = int(p[1]) if len(p) > 1 else 0
    except ValueError: return 0
    return a * 1000 + b

ids = []
for mod in sorted(os.listdir('bin2_b42/Contents/mods')):
    mp = 'bin2_b42/Contents/mods/' + mod
    if not os.path.isdir(mp): continue
    for v in sorted(os.listdir(mp)):
        vp = mp + '/' + v
        if not os.path.isdir(vp): continue
        vi = vint(v)
        if vi != 0 and not (MIN_VER <= vi <= CUR_VER): continue   # ★ 版本不在区间就跳过
        mi = vp + '/mod.info'
        if not os.path.isfile(mi): continue
        for ln in open(mi, encoding='utf-8'):
            if ln.startswith('id='):
                mid = ln.strip()[3:]
                if mid and mid not in ids: ids.append(mid)   # ★ contains 去重
                break

wid = '\n\nWorkshop ID: ' + lines[1].split('=', 1)[1].strip()
submit = desc + wid + ''.join('\nMod ID: ' + i for i in ids)
sb = len(submit.encode('utf-8'))
print(f"  description={len(desc.encode())} 字节 / {len(desc)} 字符 / {len([l for l in lines if l.startswith('description=')])} 行")
print(f"  Mod ID 行={len(ids)} 条（★ ≠ 模组目录数）：" + "、".join(ids))
print(f"  提交串={sb} 字节 / 上限 8000 ⇒ 余 {8000-sb} 字节")
if sb > 8000:
    print("  ✗ 超过 Steam 上限 8000 字节 ⇒ 提交会被回 EResult 8 Invalid Parameter"); sys.exit(1)
print(f"  ✓ 未超上限 8000 字节（余 {8000-sb} 字节）")
print("  ★ 追加一行更新记录约 120 字节 ⇒ 余量必须够再塞一行")
PY
[ $? -eq 0 ] || fail=1

echo
[ $fail -eq 0 ] && echo "★ 上传包自检全部通过" || echo "★ 上传包自检有失败项"
exit $fail
