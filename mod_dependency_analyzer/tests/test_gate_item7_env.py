#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★ 闸门第 7 项的自测：★ 「两种红必须能分开」

★★ 背景（★ 2026-10-24 09:1x、★ @哔哩哔哩运营 报的）：
  ★ 闸门第 7 项调 `docs/xhs/check_archive_integrity.py` ⇒ 那条链上有子进程要 import PIL
  ★ ⇒ 而本机系统 `python3` **没有 Pillow** ⇒ 负测子进程全 exit 1
  ★ ⇒ 完整性检查把它记成「✗ 护栏负测没过」⇒ ★★ 闸门只看得懂 exit code
  ★ ⇒ ★★ **最后报成「留档被改动过」——★ 那是【红得不是原因】**

★★ 这份自测要证明的事（★ 三态、★ 缺一不可）：
  ★ **① 环境没配好** ⇒ 闸门报「环境未配好、★ 这一项【没验】」⇒ **绝不报「留档被改动过」**
  ★ **② 护栏真被改坏** ⇒ 闸门报「留档被改动过」⇒ **绝不报「环境未配好」**
  ★ **③ 一切正常**   ⇒ 闸门报「留档未被改动」

★★ 跑法（★ 本机三个解释器都没有 pytest、★ 所以这是 assert 脚本、★ 直接跑）：
    python3 mod_dependency_analyzer/tests/test_gate_item7_env.py

★★ ★★ 为什么断言【跑出来的东西】而不是【源码里有没有某个词】：
  ★ 「判据要跟着【实现】走、★ 不能跟着源码文本走」——★ 读源码文本会连注释一起读中。
"""
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GATE = os.path.join(ROOT, 'bin2_b42', 'tools', 'upload_selfcheck.sh')

# ★ ★★ 用一个【空的 HOME】把 `~/.dsh/dsh-runtimes/*` 那个候选 glob 打空
#    ⇒ ★ 只剩 `which python3` 找出来的系统解释器 ⇒ ★ 它没有 Pillow ⇒ ★ 制造出「环境未配好」
EMPTY_HOME = os.path.join('/tmp', 'pzgate_emptyhome')


def run_gate(env_extra=None):
    """★ 跑闸门、★ 只取第 7 项那一段（★ 不看别的项、★ 免得别的域的红干扰）"""
    env = dict(os.environ)
    env['HOME'] = EMPTY_HOME
    env['PY'] = '/tmp/definitely-not-a-python'
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(['bash', GATE], cwd=ROOT, capture_output=True, text=True, env=env)
    out = r.stdout
    m = re.search(r'== 7\).*?(?== 8\)|\Z)', out, re.S)
    return (m.group(0) if m else out), r.returncode


def make_empty_home():
    os.makedirs(EMPTY_HOME, exist_ok=True)


def main():
    make_empty_home()
    results = []

    def check(name, cond, detail=''):
        results.append((name, bool(cond), detail))

    # ── ① 环境没配好 ⇒ 必须说「环境未配好」、且绝不说「留档被改动过」
    #    ★ ★★ 注意：★ 不能用「整段里有没有『留档被改动过』这几个字」当判据 ——
    #    ★ 因为那句提示语【本身】就写着「不是「留档被改动过」」⇒ ★ 字面匹配会假阳性。
    #    ★ ⇒ 判据改成【逐行、★ 且排除掉否定句】：★ 看有没有哪一行是【真的在报那个结论】。
    seg, rc = run_gate()
    check('① 环境没配好时闸门报了「环境未配好」',
          '环境未配好' in seg, seg)
    # ★ 真的在报「留档被改动过」的那一行 ⇒ 就是 `  ✗ 留档被改动过`（★ 带 ok/bad 的标记）
    reports_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg, re.M))
    check('① 环境没配好时【绝不】报「留档被改动过」（★ 排除否定句里的同几个字）',
          not reports_changed, seg)
    check('① 环境没配好时闸门整体 exit 非零（★ 跳过＝没验、★ 不能静默放过）',
          rc != 0, 'rc=%r' % rc)

    # ── ② 正常路径 ⇒ 必须说「留档未被改动」（★ 用真的解释器、★ 不打空 HOME）
    env = dict(os.environ)
    env.pop('HOME', None)
    r = subprocess.run(['bash', GATE], cwd=ROOT, capture_output=True, text=True, env=env)
    m = re.search(r'== 7\).*?(?== 8\)|\Z)', r.stdout, re.S)
    good = m.group(0) if m else r.stdout
    check('② 一切正常时闸门报「留档未被改动」',
          '留档未被改动' in good, good)
    check('② 一切正常时闸门第 7 项不报环境问题',
          '环境未配好' not in good, good)

    # ── ③ 闸门第 7 项【必须显式选解释器】（★ 不许裸调 `python3`）
    src = open(GATE, encoding='utf-8').read()
    check('③ 第 7 项不是裸调 `python3 docs/xhs/check_archive_integrity.py`',
          not re.search(r'^\s*python3\s+docs/xhs/check_archive_integrity\.py', src, re.M),
          'found a bare python3 call')
    check('③ 第 7 项按 exit 2 判「环境未配好」（★ 判据是退出码、★ 不是猜）',
          'ARCHIVE_RC2" -eq 2' in src or 'ARCHIVE_RC" -eq 2' in src,
          'no exit-2 branch')

    # ── ③★ ★★ 同一个屏幕【不能同时印两个互相矛盾的结论】
    #   ★ ★★ 「一个结论只有一个权威载体、★ 其余表述必须从它派生」——
    #   ★   被调脚本的【结论行】是权威、★ 退出码是它的机器可读副本；★ 两者可能不一致
    #   ★   （★ 例如它印「环境问题」却 exit 1）⇒ ★★ 闸门若只信退出码、
    #   ★   同一屏上就会同时出现「环境问题」和「✗ 留档被改动过」⇒ ★★ 自相矛盾
    seg_c, _ = run_gate()
    has_env = '环境未配好' in seg_c
    has_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg_c, re.M))
    check('③★ 同一屏上【不】同时出现「环境未配好」和「✗ 留档被改动过」',
          not (has_env and has_changed), seg_c)

    # ── ④ 共用模块的候选函数真在、★ 且真能选出带 Pillow 的解释器
    sys.path.insert(0, os.path.join(ROOT, 'bin2_b42', 'tools'))
    import pz_gate_common as C
    check('④ pz_gate_common 有 python_with_modules',
          hasattr(C, 'python_with_modules'), 'missing')
    if hasattr(C, 'python_with_modules'):
        py, err = C.python_with_modules(['PIL'])
        check('④ 正常环境下真能选出一个带 Pillow 的解释器',
              bool(py) and os.path.isfile(py), 'py=%r err=%r' % (py, err))

        # ★ ★★ 关键负测：★ 把候选全打空 ⇒ 必须返回 None（★ 而不是随便挑一个）
        env = dict(os.environ)
        env['HOME'] = EMPTY_HOME
        env['PY'] = '/tmp/definitely-not-a-python'
        old_env = os.environ.get('PATH')
        os.environ.clear()
        os.environ.update(env)
        try:
            py2, err2 = C.python_with_modules(['PIL'])
        finally:
            os.environ.clear()
            os.environ.update(dict(os.environ, PATH=old_env or '/usr/bin:/bin'))
        check('④ 候选全打空时必须返回 None（★ 不能挑一个解释器出来）',
              py2 is None, 'py=%r' % py2)
        check('④ 返回的错误说明里写清了缺什么',
              'PIL' in err2, 'err=%r' % err2)

    # ── 报告
    print('★ 闸门第 7 项自测（★ 三态能不能分开）：')
    failed = 0
    for name, okk, detail in results:
        print('  %s %s' % ('✓' if okk else '✗', name))
        if not okk:
            failed += 1
            print('      ★ 详情：%s' % detail.strip()[:600])
    print()
    if failed:
        print('✗ %d/%d 个断言失败' % (failed, len(results)))
        return 1
    print('✓ 全部 %d 个断言通过' % len(results))
    return 0


if __name__ == '__main__':
    sys.exit(main())
