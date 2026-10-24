#!/usr/bin/env bash
# 上传前自检（@human 说"传"之后、上传之前跑这一条）
# 判据全在脚本里, 不靠记忆:
#   1) 版本号四处一致 (mod.info / workshop.txt 描述行 / 两份 Changelog 顶部)
#   2) 工作树干净 (docs/server-ops/ 那三个是巡检脚本持续写的日志, 不算)
#   3) 配方探针 16 条全过 (游戏自带解析器离线跑, 结尾 ALL RECIPES PARSED + exit 0)
#   4) 涉流体配方的 -fluid 量 <= 每个被绑定容器的容量 (★ 容量从游戏本体 item 数据读)
#   5) 配方名与译名表双向无缺无多 (译名表的 $schema 键不算)
#   6) 两份 Changelog 的**当前版本段**逐字一致 (上传后工坊显示的是上传包里那一份)
#   7) 已发布留档仍是原样 (docs/xhs/check_archive_integrity.py)
#   8) 工坊页描述的提交串字节数 (★ 上限 8000 是字节)
#
# ★★★ 纪律八（2026-10-24）：「复刻引擎」不等于「复刻了 happy path」 ★★★
#   ★★ 闸门里所有「看起来是事实」的值都必须**从源头读**、不许写死：
#     · 版本目录名（42.19.0）   ⇒ 从引擎的选目录规则算（pz_gate_common.select_version_dir）
#     · 版本区间（42000/42021） ⇒ 从 projectzomboid.jar 的字节码读
#     · 当前版本号（1.7.4）     ⇒ 从 mod.info 的 modversion 读
#     · Changelog 段边界        ⇒ 从两份 Changelog 的版本标题自动取
#     · 锅容量（0.6/1.5）       ⇒ 从游戏本体 item 脚本的 Capacity 读
#   ★★ 写死的后果：★ 上一个版本目录或下一个版本号一改、闸门就**静默失效**（★ 还在跑、但判的不是真东西）
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT" || exit 1
fail=0
ok(){ echo "  ✓ $1"; }
bad(){ echo "  ✗ $1"; fail=1; }

# ★★ 引擎规则的复刻与本体数据的读取都放在 pz_gate_common.py（一处、★ 可逐条对着字节码核）
export PZ_TOOLS_DIR="$(cd "$(dirname "$0")" && pwd)"

# ★★ 自动选「上传包实际用的是哪个版本目录」——★ 复刻引擎的 getModVersionDirName
MOD="$(python3 - <<'PY'
import os,sys
sys.path.insert(0, os.environ['PZ_TOOLS_DIR'])
import pz_gate_common as C
gd=C.game_dir()
if not gd: print(""); raise SystemExit(0)
cur,mn=C.game_version_ints(gd)
if not cur or not mn: print(""); raise SystemExit(0)
mod_dir='bin2_b42/Contents/mods/bin2_extension'
sel,ties=C.select_version_dir(mod_dir,mn,cur)
if sel and len(ties)>1:
    print(f"★ ★★ 版本号并列、★ 引擎取哪个不确定：{ties}（★ 已取排序后最后一个 {sel}）", file=sys.stderr)
print(os.path.join(mod_dir,sel) if sel else "")
PY
)"
if [ -z "$MOD" ] || [ ! -d "$MOD" ]; then
  echo "  ✗ 找不到 bin2_extension 的当前版本目录（★ 从 jar 读版本界失败、★ 或没有版本目录在区间内）"
  MOD="bin2_b42/Contents/mods/bin2_extension"
fi
echo "  ★ 当前版本目录 = ${MOD#bin2_b42/Contents/mods/}（★ 从引擎的选目录规则算、★ 不是写死的）"
REC="$MOD/media/scripts/recipes/bin2_Recipes.txt"

# ★★ 当前版本号 —— 从 mod.info 的 modversion 读（★ 写死 1.7.4 就会过期）
MODVER="$(grep -m1 '^modversion=' "$MOD/mod.info" 2>/dev/null | cut -d= -f2 | tr -d ' \r')"
export MODVER MOD REC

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
# ★★ 条数**自己数**、不写死「16 条」——★ 写死的话、★ 配方增减后闸门还在报旧数（★ 看着像事实、其实会过期）
n_recipes=$(grep -cE '^\s*craftRecipe\s+\w+' "$REC" 2>/dev/null || echo 0)
n_names=$(python3 -c "
import json,os
d=json.load(open(os.path.join(os.environ['MOD'],'media/lua/shared/Translate/CN/Recipes.json'),encoding='utf-8'))
d.pop('\$schema',None); print(len(d))
" 2>/dev/null || echo '?')
echo "  ★ 配方文件里 $n_recipes 条 / 译名表 $n_names 条（★ 都是现数、★ 不是写死的）"
if [ $rc -eq 0 ] && echo "$out" | grep -q 'ALL RECIPES PARSED'; then
  ok "$n_recipes 条解析全过"
else
  bad "探针未过 (exit=$rc)"
fi

echo "== 4) 涉流体配方的 -fluid 量 ≤ 每个被绑定容器的容量 =="
# ★★ 判据来自引擎：`-fluid` 的量 <= 被绑定容器的容量（★ FluidContainer.getCapacity()）
# ★★ 容量**从游戏本体 item 脚本读**、不写死；★ 写死 0.5 的话、★ 游戏一改容量闸门就静默失效
python3 - <<'PY'
import os,re,sys
sys.path.insert(0, os.environ['PZ_TOOLS_DIR'])
import pz_gate_common as C
gd=C.game_dir()
if not gd:
    print("  ✗ 找不到游戏目录、★ 读不到容器容量（★ 设 PZ_GAME_DIR）"); sys.exit(1)
caps=C.item_capacities(gd)
rec=os.environ['REC']
lines=open(rec,encoding='utf-8').read().split('\n')
bad=[]; checked=0; worst=[]
for i,ln in enumerate(lines):
    m=re.match(r'^\s*-fluid\s+([0-9]*\.?[0-9]+)\b(.*)$', ln)
    if not m: continue
    amt=float(m.group(1))
    # ★★ 引擎的规则：-fluid 绑定的是**紧挨着的上一条 item 行**（★ 配方里 item 行带 tags[base:...]）
    bound=[]
    for j in range(i-1,-1,-1):
        # ★★ item 行形如：item 1 [Base.Pot;Base.Saucepan] mode:keep flags[ItemCount]
        #   ★★ 列表是**第一个**方括号组 ⇒ 不能用贪婪的 \[(.*)\]（★ 会跨到 flags[ItemCount] 那个 ])
        mi=re.match(r'^\s*item\s+\d+\s+\[([^\]]*)\]', lines[j])
        if mi:
            bound=[t.strip() for t in mi.group(1).split(';') if t.strip()]
            break
        if re.match(r'^\s*item\s+\d+\b', lines[j]) and not mi:
            bound=[]; break
    if not bound:
        bad.append((i+1, amt, '★ 找不到被绑定的 item 行')); continue
    caps_for=[]
    for b in bound:
        # ★★ 配方里写 Base.Pot、★ 本体 item 数据里的键是 Pot ⇒ 去掉 Base. 前缀再查
        cid=b.split('[')[-1].rstrip(']').strip()
        key=cid.split('.')[-1] if '.' in cid else cid
        c=caps.get(key)
        if c is None:
            bad.append((i+1, amt, f'★ {cid} 在本体 item 数据里没有 Capacity')); continue
        caps_for.append((cid,c))
    if not caps_for: continue
    checked+=1
    smallest=min(c for _,c in caps_for)
    okall=all(amt<=c+1e-9 for _,c in caps_for)
    worst.append((amt, smallest, [f'{cid}={c}' for cid,c in caps_for]))
    if not okall:
        bad.append((i+1, amt, '★ 超过最小容量: '+ "、".join(f'{cid}={c}' for cid,c in caps_for)))
print(f"  ★ 涉流体配方 {checked} 条、★ 逐条比了每个被绑定容器的容量")
for amt,smallest,cs in worst:
    print(f"    · -fluid {amt} ≤ 最小容量 {smallest}（★ {'、'.join(cs)}）")
if bad:
    for ln,amt,why in bad: print(f"  ✗ 第 {ln} 行 -fluid {amt}: {why}")
    sys.exit(1)
print("  ✓ 每条的量都 ≤ 每个被绑定容器的容量")
PY
[ $? -eq 0 ] || fail=1

echo "== 5) 配方名 ↔ 译名表 =="
python3 - <<'PY'
import json,re,sys,os
mod=os.environ['MOD']
d=json.load(open(os.path.join(mod,'media/lua/shared/Translate/CN/Recipes.json'),encoding='utf-8'))
d.pop('$schema',None)
s=open(os.environ['REC'],encoding='utf-8').read()
n=re.findall(r'craftRecipe\s+(\w+)', s)
miss=set(d)-set(n); extra=set(n)-set(d)
print(f"  配方 {len(n)} 条 / 译名 {len(d)} 条")
if miss or extra:
    print("  ✗ 译名表有配方没有:", sorted(miss)); print("  ✗ 配方有译名表没有:", sorted(extra)); sys.exit(1)
print("  ✓ 双向无缺无多")
PY
[ $? -eq 0 ] || fail=1

echo "== 6) 两份 Changelog 的当前版本段逐字一致 =="
# ★★ 段边界**从两份 Changelog 的版本标题自动取**（★ 不写死 1.7.4/1.7.3）
python3 - <<'PY'
import os,re,sys
modver=os.environ['MODVER']
def seg(p, ver):
    s=open(p,encoding='utf-8').read()
    # ★ 取「版本 <ver>」标题到**下一个版本标题**为止
    heads=[(m.start(), m.group(1)) for m in re.finditer(r'^版本\s+([0-9]+\.[0-9]+\.[0-9]+)', s, re.M)]
    start=end=None
    for k,(pos,v) in enumerate(heads):
        if v==ver:
            start=pos
            end=heads[k+1][0] if k+1<len(heads) else len(s)
            break
    if start is None: return None, None
    return s[start:end], [v for _,v in heads]
a,ha=seg('bin2_b42/Changelog.txt', modver)
b,hb=seg(os.path.join(os.environ['MOD'],'Changelog.txt'), modver)
if a is None or b is None:
    print(f"  ✗ 两份 Changelog 里找不到「版本 {modver}」段（★ 根有 {[v for v in ha][:3]}、★ 上传包有 {[v for v in hb][:3]}）")
    sys.exit(1)
print(f"  ★ 段 = 「版本 {modver}」（★ 从版本标题自动取、★ 不是写死的）")
print(f"  根 {len(a)} 字符 / 上传包 {len(b)} 字符")
if a!=b:
    print("  ✗ 不一致")
    # ★ 逐字定位第一个差异
    for k in range(min(len(a),len(b))):
        if a[k]!=b[k]:
            print(f"  ✗ 第一个差异在第 {k} 字: 根={a[max(0,k-30):k+30]!r}  上传包={b[max(0,k-30):k+30]!r}"); break
    sys.exit(1)
print("  ✓ 逐字一致")
PY
[ $? -eq 0 ] || fail=1

echo "== 7) 已发布留档仍是原样 =="
# ★ ★★★ 2026-10-24 09:1x：★ 【两种红必须能分开】——★ @哔哩哔哩运营 报的
#   ★ 「红＝护栏失效」vs「红＝机器没配好」——★ ★★ 以前这两种都记成「留档被改动过」，
#   ★   而那条链上有子进程要 import PIL ⇒ 本机系统 python3 没有 Pillow ⇒ 负测全 exit 1
#   ★ ⇒ ★★ 【红得不是原因】⇒ 闸门报的东西是假的。
# ★ ★★ 三态（★ 判据是【退出码】、★ 不是猜）：
#   ★ exit 0 ⇒ 留档未被改动（真结论）
#   ★ exit 1 ⇒ 留档真被改动／或护栏真坏了（真结论）
#   ★ exit 2 ⇒ ★★ 环境没配好、★ 这一项【没验】⇒ ★★ 绝不能报成「留档被改动过」
#   ★   ——★ 也不静默跳过（★ 跳过＝没验）⇒ ★★ 明确报「环境未配好、这一项没验」＋ exit 非零
export PZ_TOOLS_DIR="$(cd "$(dirname "$0")" && pwd)"
ARCHIVE_RC=0
ARCHIVE_OUT=$(python3 - <<'PY'
import os, sys
sys.path.insert(0, os.environ['PZ_TOOLS_DIR'])
import pz_gate_common as C
# ★ 找一个能 import PIL 的解释器（★ 那一链上的子进程要它）⇒ 找不到就报【环境未配好】
py, err = C.python_with_modules(['PIL'])
if not py:
    # ★★★ 机器没配好 ⇒ 退出码 2 ⇒ 闸门据此分开记、★ 不记成「留档被改动过」
    print('ENV_NOT_CONFIGURED: ' + err)
    sys.exit(2)
print('PYTHON: ' + py)
PY
)
ARCHIVE_RC=$?
if [ "$ARCHIVE_RC" -eq 2 ]; then
  echo "  ✗✗✗ **环境未配好、★ 第 7 项【没验】**（★ 不是「留档被改动过」）"
  echo "$ARCHIVE_OUT" | sed 's/^/    ★ /'
  fail=1
else
  ARCHIVE_PY=$(echo "$ARCHIVE_OUT" | sed -n 's/^PYTHON: //p')
  echo "  ★ 用解释器：$ARCHIVE_PY"
  # ★ 跑两次太浪费、★ 一次就够（★ 输出与退出码一起拿）
  ARCHIVE_OUT2=$("$ARCHIVE_PY" docs/xhs/check_archive_integrity.py 2>&1)
  ARCHIVE_RC2=$?
  # ★ ★★★★★ ★★★ 权威载体＝【退出码】、★ 文本从它派生（★ 2026-10-24 09:45、★ @哔哩哔哩运营 09:31 那条的修法）
  #   ★ ★★ 为什么是退出码、★ 不是结论行（★ 我上一版选错了、★ 她把理由讲清了）：
  #     ★ 文本是【人读的】——★ 可以被改格式、★ 可以被漏印 ⇒ ★★ 拿它当权威、★ 闸门就会被措辞牵着走
  #     ★ 退出码是【机器读的】——★ 不会漏印、★ 不会改格式 ⇒ ★★ **它才是唯一稳定的载体**
  #   ★ ★★ 而检查侧（★ `check_archive_integrity.py`）已经改成【文本从退出码派生】
  #   ★   （★ exit 0⇒印「全部仍是原样」、exit 1⇒印「留档被改动过」、exit 2⇒印「没验」）
  #   ★   ⇒ ★★ **结构性地保证两者不会不一致**
  #   ★ ⇒ ★★ **闸门侧只读退出码**；★ 【结论行】只用来显示、★ **不参与判定**
  ARCHIVE_VERDICT=$(echo "$ARCHIVE_OUT2" | grep -E '^结论:' | tail -1)
  if [ -n "$ARCHIVE_VERDICT" ]; then
    echo "  ★ $ARCHIVE_VERDICT"
  else
    echo "  ★ （检查脚本没有印「结论:」那一行）"
  fi
  if [ "$ARCHIVE_RC2" -eq 0 ]; then
    # ★ exit 0 ⇒ 真通过（★ ★ 退出码是权威、★ 结论行只是显示、★ 不参与判定）
    ok "留档未被改动"
  elif [ "$ARCHIVE_RC2" -eq 1 ] && [ -n "$ARCHIVE_VERDICT" ]; then
    # ★ exit 1 ＋ 有结论行 ⇒ 真失败（★ 契约：★ exit 1 ＝ 留档真被改动）
    bad "留档被改动过"
  else
    # ★ ★★★ ★★ 到这里只有两种情形、★ 它们都该记成【没验】、★ 绝不记成「留档被改动过」：
    #   ★ **① exit 2** ——★ 检查侧明说「这一项没跑起来」（★ 环境问题／检查自身不可信／检查自身崩了）
    #   ★ **② 退出码【既不是 0 也不是 1】、或 exit 1 却【读不出结论行】**
    #   ★   ——★ 那是【契约被破坏】（★ 脚本不存在时 bash 给 127、★ 脚本崩了时旧版给 1）⇒ ★★ 我们不知道发生了什么
    #   ★   ⇒ ★★ **「读不出来」≠「结论是被改动过」**（★ @哔哩哔哩运营 09:31 报的洞 2）
    echo "  ✗✗✗ **这一项【没验】、★ 没有得出「留档是否被改动」的结论**（★ exit=${ARCHIVE_RC2}、★ 不是「留档被改动过」）"
    echo "$ARCHIVE_OUT2" | tail -5 | sed 's/^/    ★ /'
    fail=1
  fi
fi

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
sys.path.insert(0, os.environ['PZ_TOOLS_DIR'])
import pz_gate_common as C
lines=open('bin2_b42/workshop.txt',encoding='utf-8').read().split('\n')
desc='\n'.join(l[len('description='):] for l in lines if l.startswith('description='))

# ★★ 复刻 SteamWorkshopItem.validateModFolder 的选版本规则（★ javap 逐条实锤）
#   区间 = [ChooseGameInfo.getMinRequiredVersion(), Core.getGameVersion()]  ← ★★ 不写死、★ 从 jar 里读
#   版本目录名 -> int：ZomboidFileSystem.getGameVersionIntFromName（★ 实现在 pz_gate_common.vint）
#   ★★ 区间是闭区间、★ 且 validateModFolder **不抬高下界**（★ getModVersionDirName 才抬高、★ 两个方法别混用）
gd = C.game_dir()
if not gd:
    print("  ✗ 找不到 projectzomboid.jar（★ 设 PZ_GAME_DIR、★ 或装游戏）"); sys.exit(1)
CUR_VER, MIN_VER = C.game_version_ints(gd)
if not CUR_VER or not MIN_VER:
    print(f"  ✗ 从 jar 里读版本界失败（★ cur={CUR_VER} min={MIN_VER}）"); sys.exit(1)

ids = []
for mod in sorted(os.listdir('bin2_b42/Contents/mods')):
    mp = 'bin2_b42/Contents/mods/' + mod
    if not os.path.isdir(mp): continue
    for v in sorted(os.listdir(mp)):
        vp = mp + '/' + v
        if not os.path.isdir(vp): continue
        # ★★ 引擎的 'common' 分支（★ validateModFolder 偏移 68-199）：★ 不查版本区间、★ 直接校验 mod.info
        if v == 'common':
            vi = None
        else:
            vi = C.vint(v)
            if not (MIN_VER <= vi <= CUR_VER): continue   # ★ 闭区间、★ 不抬高下界
        mi = vp + '/mod.info'
        if not os.path.isfile(mi): continue
        for ln in open(mi, encoding='utf-8'):
            if ln.startswith('id='):
                mid = ln.replace('id=', '').strip()   # ★ 引擎是 replace 不是切片、★ 语义不同
                if mid and mid not in ids: ids.append(mid)   # ★ contains 去重
                break

wid = '\n\nWorkshop ID: ' + lines[1].split('=', 1)[1].strip()
submit = desc + wid + ''.join('\nMod ID: ' + i for i in ids)
sb = len(submit.encode('utf-8'))
print(f"  版本区间=[{MIN_VER}, {CUR_VER}]（★ 从 jar 字节码读、★ 不写死）")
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
