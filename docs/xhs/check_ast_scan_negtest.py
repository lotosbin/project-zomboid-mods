#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★★ 【AST 扫描器判据本身】的负测（★ 2026-10-24 09:2x 新增）

★★ ★★ 为什么单独一个文件（★ 纪律：★ 「新写的检查脚本自己也要先被负测打一遍」）：
　　｜★★ `check_archive_integrity.py` 用 AST 判据去查生成器；★ 但如果【判据本身】是坏的
　　｜　　（★ 比如又被改回读源码文本、★ 或者只认一种写法），★ 那它会【一片绿地漏掉】
　　｜★★ ⇒ ★★ 本文件直接打【判据】、★ 不打生成器。

★★ ★★ 它守的四条（★ 每条都对应一个真实漏法、★ 都是我实测过的）：
　　｜★★ ① **三种绕过写法都能被抓到**（★ 旧正则判据全部漏）
　　｜　　· 变量间接（DIRNAME = "笔记素材-X"; join(HERE, DIRNAME)）
　　｜　　· 字符串拼接（join(HERE, "笔记素材-" + "X")）
　　｜　　· 换基底（join(dirname(__file__), "笔记素材-X")）
　　｜★★ ② **注释／docstring／字符串里写的东西不算数**
　　｜　　（★ 这正是我自己 08:54 抓到过的那类假判据）
　　｜★★ ③ **护栏判定看的是【真调用】、不是文本里有没有那个词**
　　｜★★ ④ **sys.argv[1] 判定同样看语义**（★ 变量间接也算、★ 注释不算）
　　｜★★ ⑤ **求不出来的目录名要【报出来】、不能静默跳过**（★ 静默跳过就是下一个死角）

用法：★ python3 docs/xhs/check_ast_scan_negtest.py
★ 期望：★ 全部通过、★ exit 0
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

try:
    import ast_scan
except Exception as _e:
    print('✗ ✗✗ **AST 扫描器没法 import**（★ 这不是「判据坏了」、★ 是环境/文件问题）')
    print('   ⇒ 原因：%s: %s' % (type(_e).__name__, _e))
    sys.exit(2)

_HEAD = 'import os\nHERE = os.path.dirname(os.path.abspath(__file__))\n'
_results = []


def _check(name, ok, detail=''):
    print('  %-44s %s' % (name, '✔' if ok else '✘'))
    if not ok and detail:
        print('      %s' % detail)
    _results.append(bool(ok))


def _dirs(body):
    d, _guard, _unknown = ast_scan.scan(_HEAD + body + '\n')
    return d


print('★ AST 扫描器负测（★ 判据本身能不能被证伪）：')

# ── ① 三种绕过写法（旧正则判据全部漏）────────────────────────────────
for name, body, want in [
    ('① 变量间接', 'DIRNAME = "笔记素材-假A"\nout = os.path.join(HERE, DIRNAME)', '笔记素材-假A'),
    ('① 字符串拼接', 'out = os.path.join(HERE, "笔记素材-假" + "B")', '笔记素材-假B'),
    ('① 换基底', 'out = os.path.join(os.path.dirname(__file__), "笔记素材-假C")', '笔记素材-假C'),
]:
    got = _dirs(body)
    _check(name + ' ⇒ 抓得到', want in got, '实际扫到 %s' % got)

# ── ② 注释／docstring／字符串里写的目录名不算数 ──────────────────────
_d, _g, _u = ast_scan.scan(_HEAD + '"""笔记素材-假D"""\nout = os.path.join(HERE, "文案.md")\n')
_check('② docstring 里的目录名不算数', '笔记素材-假D' not in _d, '实际扫到 %s' % _d)

# ── ③ 护栏判定看真调用 ───────────────────────────────────────────────
for name, body, want in [
    ('③ 真调用 guard_archive ⇒ 有护栏', 'mn.guard_archive(out, DEF, FILES, gen)', True),
    ('③ 注释里写 guard_archive ⇒ 没护栏', '# 会调 guard_archive(out, DEF, FILES, gen)\nout = "x"', False),
    ('③ 字符串里写 guard_archive( ⇒ 没护栏', 'note = "guard_archive("', False),
]:
    _d, guard, _u = ast_scan.scan(_HEAD + body + '\n')
    _check(name, guard == want, '实际 guard=%s' % guard)

# ── ④ sys.argv[1] 判定看语义 ────────────────────────────────────────
for name, body, want in [
    ('④ 直接取 sys.argv[1] ⇒ 违规', 'out = sys.argv[1] if len(sys.argv) > 1 else "d"', True),
    ('④ 变量间接取 sys.argv[1] ⇒ 违规', 'i = 1\nout = sys.argv[i] if len(sys.argv) > 1 else "d"', True),
    ('④ 注释里写 sys.argv[1] ⇒ 不违规', '# out = sys.argv[1] if len(sys.argv) > 1 else "d"\nout = "x"', False),
    ('④ 取 sys.argv[2] ⇒ 不违规', 'out = sys.argv[2]', False),
]:
    got = ast_scan.uses_argv1(body + '\n')
    _check(name, got == want, '实际 %s' % got)

# ── ⑤ 求不出来的要报出来、不能静默跳过 ──────────────────────────────
_d, _g, unknown = ast_scan.scan(_HEAD + 'out = os.path.join(HERE, SOME_UNKNOWN_NAME)\n')
_check('⑤ 求不出的目录名要报出来（unknown>0）', unknown > 0, '实际 unknown=%s' % unknown)

# ── ⑥ 对照：真的「文件路径」不该被当成未知目录 ───────────────────────
_d, _g, unknown = ast_scan.scan(_HEAD + 'out = os.path.join(HERE, "a.png")\n')
_check('⑥ 已知文件名不算未知', unknown == 0, '实际 unknown=%s' % unknown)

# ── ⑦ 判据本身退化时要能看出来（★ 读源码文本的老判据会被这一条抓住）──
_old_style = 'os.path.join(HERE, "笔记素材-旧")'
_d, _g, _u = ast_scan.scan(_HEAD + 'out = %s\n' % _old_style)
_check('⑦ 正常写法能扫到', '笔记素材-旧' in _d, '实际扫到 %s' % _d)

print('★ %d/%d 通过' % (sum(_results), len(_results)))
sys.exit(0 if all(_results) else 1)
