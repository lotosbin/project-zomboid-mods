# -*- coding: utf-8 -*-
"""
上传闸门共用：引擎规则的复刻 + 游戏本体数据的读取。

★★ 为什么单独一个文件：★★
  ★ 纪律八：「复刻引擎」不等于「复刻了 happy path」——
  ★ ★★ 复刻规则必须**只有一份**、能被人逐条对着字节码核；
  ★ ★★ 同一个规则抄在两处、迟早有一处忘了改 ⇒ 这里集中放、闸门各处 import。

★ 权威出处（javap 逐条实锤）：
  ★ `zombie.core.znet.SteamWorkshopItem.validateModFolder`  —— 选哪些版本子目录出 Mod ID 行
  ★ `zombie.ZomboidFileSystem.getGameVersionIntFromName`   —— 版本目录名 → int
  ★ `zombie.ZomboidFileSystem.getModVersionDirName`         —— 一个模组目录选哪个版本目录
  ★ `zombie.core.math.PZMath.tryParseInt`                   —— 解析失败返回默认值（★ 包名是 core.math）
  ★ `zombie.core.Core.gameVersion` / `zombie.gameStates.ChooseGameInfo.minRequiredVersion`
"""

import glob
import os
import re
import shutil
import subprocess

# ---------------------------------------------------------------- 路径


def game_dir():
    """★ 找 Project Zomboid 的 Java 目录（★ 里面有 projectzomboid.jar 和 media/）"""
    cands = [
        os.environ.get('PZ_GAME_DIR', ''),
        os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/'
                           'ProjectZomboid/Project Zomboid.app/Contents/Java'),
        os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/'
                           'ProjectZomboid/ProjectZomboid.app/Contents/Java'),
    ]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'projectzomboid.jar')):
            return c
    return None


# ---------------------------------------------------------------- 引擎规则的复刻


def tpi(s, d=0):
    """★ 复刻 `zombie.core.math.PZMath.tryParseInt(String,int)`

    ★ 引擎的语义（字节码实锤）：空/空白 ⇒ 默认值；
      NumberFormatException ⇒ **返回默认值、不抛异常**。
    """
    if s is None or s.strip() == '':
        return d
    try:
        return int(s.strip())
    except ValueError:
        return d


def vint(name):
    """★ 复刻 `ZomboidFileSystem.getGameVersionIntFromName(String)`

    ★ 引擎的规则（字节码实锤）：
      · `split("\\.")`            ← ★★ Java 的 split **会丢掉尾部空串**
      · 长度 1  ⇒ tryParseInt(s,0) * 1000      ⇒ 纯 "42" ⇒ 42000
      · 长度 ≥2 ⇒ major*1000 + min(minor,999)
    ★ ★★ Python 的 split 不丢尾部空串 ⇒ 必须自己补这个 while。
    """
    parts = name.split('.')
    while len(parts) > 1 and parts[-1] == '':
        parts.pop()
    if len(parts) == 1:
        return tpi(parts[0], 0) * 1000
    if len(parts) >= 2:
        return tpi(parts[0], 0) * 1000 + min(tpi(parts[1], 0), 999)
    return 0


def game_version_ints(jar_dir):
    """★ 从 projectzomboid.jar 的字节码里读出两个版本界（★ 不写死 ⇒ 游戏更新后不会悄悄过期）

    ★ `Core.gameVersion`            ⇒ new GameVersion(42, 21, "") ⇒ 42021
    ★ `ChooseGameInfo.minRequiredVersion` ⇒ new GameVersion(42,  0, "") ⇒ 42000
    ★ 返回 (cur, min)
    """
    def grab(cls):
        try:
            out = subprocess.run(['javap', '-p', '-c', '-cp', 'projectzomboid.jar', cls],
                                 cwd=jar_dir, capture_output=True, text=True, timeout=60).stdout
        except Exception:
            return None
        i = out.find('static {}')
        if i < 0:
            return None
        blk = out[i:]
        m = re.search(r'GameVersion\."<init>":\(IILjava/lang/String;\)V', blk)
        if not m:
            return None
        seg = blk[:m.start()]
        pairs = re.findall(r'\b(?:bipush|sipush)\s+(\d+)|iconst_(\d+)', seg)
        vals = [int(a) if a else int(b) for a, b in pairs[-2:]]
        return vals[0] * 1000 + vals[1] if len(vals) == 2 else None

    cur = grab('zombie.core.Core')
    mn = grab('zombie.gameStates.ChooseGameInfo')
    return cur, mn


def select_version_dir(mod_dir, min_ver, cur_ver):
    """★ 复刻 `ZomboidFileSystem.getModVersionDirName(Path)` —— ★ 一个模组目录里游戏实际加载哪个版本目录

    ★ 引擎的规则（字节码实锤）：
      · 初值 result = minRequiredVersion.toString()、下界 lo = minRequiredVersion.getInt()
      · 遍历每个子目录：vi = vint(目录名)
        若 lo <= vi <= cur ⇒ **result = 目录名、lo = vi**（★ ★ 下界被抬高）
      · 返回 result

    ★ ★★ 注意：与 `validateModFolder` **同名逻辑不同**——
      · validateModFolder：**不**抬高下界、每个版本子目录独立判定（★ 那才是 Mod ID 的来源）
      · getModVersionDirName：抬高下界、只选**一个**目录（★ 那才是游戏实际加载的那个）

    ★ ★★ 因为下界每次命中都被抬高、★ 最终结果＝**区间内版本号最大的那个目录**（★ 与遍历顺序无关）
    ★ ★★ 例外：**版本号相同但目录名不同**（★ 如 42.13 与 42.13.1 都是 42013）⇒
      · 引擎每次命中都覆写 result、★ 而 lo 被抬到同一个值、★ 所以**并列的目录也会继续命中**
      ⇒ ★★ **引擎实际取的是 File.list() 顺序里最后一个**（★ ★★ 而 File.list() 的顺序**不保证**是排序后的）
      ⇒ ★★ **这意味着「并列版本号」在引擎侧是**不确定的** ⇒ 闸门必须把它当成要报告的问题、★ 不能默默挑一个

    ★ 返回 (目录名 或 None, 并列的目录名列表)
    """
    if not os.path.isdir(mod_dir):
        return None, []
    best = None
    best_v = None
    ties = []
    for v in sorted(os.listdir(mod_dir)):
        vp = os.path.join(mod_dir, v)
        if not os.path.isdir(vp):
            continue
        vi = vint(v)
        if not (min_ver <= vi <= cur_ver):
            continue
        if best_v is None or vi > best_v:
            best, best_v, ties = v, vi, [v]
        elif vi == best_v:
            ties.append(v)
            best = v          # ★ 引擎是「每次命中都覆写」⇒ 并列时取最后一个
    return best, ties


# ---------------------------------------------------------------- 游戏本体数据


def item_capacities(gdir):
    """★ 扫游戏本体 item 脚本、★ 取每个 item 的 `Capacity`（★ 有 Capacity 才是流体容器）

    ★ 引擎侧判据：`FluidContainer.getCapacity()`（javap 实锤）⇒
      ★ 规则「`-fluid` 的量 ≤ 被绑定容器的容量」
    ★ ★★ 所以「哪些锅、容量多少」必须**从本体 item 数据读**、★ 不能写死在闸门里
    """
    caps = {}
    root = os.path.join(gdir, 'media', 'scripts', 'generated', 'items')
    if not os.path.isdir(root):
        return caps
    for fn in sorted(os.listdir(root)):
        if not fn.endswith('.txt'):
            continue
        cur = None
        with open(os.path.join(root, fn), encoding='utf-8', errors='replace') as fh:
            for line in fh:
                m = re.match(r'^\s*item\s+(\S+)\s*$', line)
                if m:
                    cur = m.group(1)
                    continue
                if cur is None:
                    continue
                mc = re.match(r'^\s*Capacity\s*=\s*([0-9]*\.?[0-9]+)\s*,?\s*$', line)
                if mc:
                    caps.setdefault(cur, float(mc.group(1)))
                if re.match(r'^\s*\}\s*$', line):
                    cur = None
    return caps


# ---------------------------------------------------------------- 解释器选择（★ 环境依赖）

def python_candidates():
    """★ 候选解释器（★ 按优先级、★ 不写死单个路径）

    ★ 顺序与仓库其它域一致（★ 见 `bin2_companion_alpaca/tools/check.sh` 的 `PY="${PY:-…}"`）：
      ① 环境变量 `PY`（★ 显式指定、★ 最高优先）
      ② 环境变量 `XHS_PYTHON`（★ @小红书运营 的负测脚本认这个）
      ③ `~/.dsh/dsh-runtimes/*/dependencies/python/bin/python3`（★ 捆绑解释器、★ 本机自带 Pillow）
      ④ `which python3` 之类（★ 挨个试）
    """
    cands = []
    for var in ('PY', 'XHS_PYTHON'):
        v = os.environ.get(var)
        if v:
            cands.append(v)
    cands += sorted(glob.glob(os.path.expanduser(
        '~/.dsh/dsh-runtimes/*/dependencies/python/bin/python3')))
    for name in ('python3', 'python3.12', 'python3.11', 'python3.10'):
        w = shutil.which(name)
        if w:
            cands.append(w)
    seen, out = set(), []
    for c in cands:
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out


def python_with_modules(modules):
    """★ 找一个**能 import 指定模块**的解释器（★ 找不到就返回 None）

    ★ ★★ 为什么要有这个（★ 2026-10-24 09:1x）：
      ★ 闸门第 7 项调 `docs/xhs/check_archive_integrity.py`、★ 那条链上**有子进程要 import PIL**
      ★ ⇒ 而本机系统 `python3` **没有 Pillow** ⇒ 负测子进程全 exit 1
      ★ ⇒ 完整性检查把「缺依赖」报成「✗ 护栏负测没过」⇒ 闸门只看得懂 exit code
      ★ ⇒ ★★ **最后被报成「留档被改动过」——★ 那是【红得不是原因】**

    ★ ★★ 判据：**逐个候选实测**「能不能 import」⇒ ★ 不是看路径像不像、★ 是真的跑一次
    ★ 返回 `(解释器, 错误说明)`；★ 解释器为 None 时、★ 错误说明里写清缺什么
    """
    mods = list(modules) or []
    tried = []
    for c in python_candidates():
        if not os.path.isfile(c):
            tried.append('%s（不存在）' % c)
            continue
        try:
            r = subprocess.run([c, '-c', 'import ' + ', '.join(mods)],
                               capture_output=True, text=True)
        except Exception as e:                      # noqa: BLE001 —— 候选跑不起来也是候选的问题
            tried.append('%s（%s: %s）' % (c, type(e).__name__, e))
            continue
        if r.returncode == 0:
            return c, ''
        err = (r.stderr or '').strip().split('\n')[-1] if r.stderr.strip() else 'exit=%d' % r.returncode
        tried.append('%s（%s）' % (c, err))
    return None, ('★ 没有任何解释器能 import %s。★ 试过：%s'
                  % (', '.join(mods) or '（空）', '；'.join(tried) or '（无候选）'))
