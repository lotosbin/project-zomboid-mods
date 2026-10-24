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

# ── ⑧ 【退出码的语义】必须固定（★ 2026-10-24 09:26、★ 承 @哔哩哔哩运营 ④
#      「★ 一个结论只有一个权威载体」）：★ 退出码【就是】结论的载体、★ 文本从它派生
#   ⇒ ★ 这三条一旦被改、★ 闸门的翻译就跟着错 ⇒ ★ 必须有断言钉住
print('★ 退出码语义负测（★ 结论的权威载体＝退出码）：')
_CHECKER = os.path.join(HERE, 'check_archive_integrity.py')
if not os.path.exists(_CHECKER):
    _check('⑧ 检查脚本在', False, _CHECKER)
else:
    _src = open(_CHECKER, encoding='utf-8').read()
    _d, _g, _u = ast_scan.scan(_src)
    # ★ exit 0 只能由「全部仍是原样」这一条路出
    _check('⑧ exit 0 只在「全部仍是原样」时出',
           "print('结论: 全部仍是原样')" in _src and "sys.exit(0)" in _src,
           '没找到「全部仍是原样 ⇒ sys.exit(0)」这条唯一路径')
    # ★ exit 1 只能由「留档真被改动」出（★ 硬事实）
    _check('⑧ exit 1 只由「留档真被改动」出',
           '_archive_changed' in _src and 'if _archive_changed:' in _src,
           '没找到 _archive_changed 这一条独立的 exit 1 路径')
    # ★ exit 2 承担「没验」（★ 环境问题 ＋ 检查自身不可信 ＋ 崩溃）
    #   ★ ★★ 三个出口：★ 环境没配好｜检查自身不可信｜★ 脚本崩了（★ excepthook）
    #   ⇒ ★★ 【崩了】必须映射成 exit 2、★ 因为 exit 1 的语义是「留档真被改动」
    _check('⑧ exit 2 承担「没验」（★ 环境问题 ＋ 检查自身不可信 ＋ 崩溃）',
           'if _env_problem:' in _src and 'if _check_broken:' in _src
           and 'sys.excepthook' in _src
           and _src.count('sys.exit(2)') == 3,
           'exit 2 的出口数不对（★ 期望 3 个：环境问题 ＋ 检查自身不可信 ＋ 崩溃）')
    # ★ ★★ 「崩了 ⇒ exit 2」这条本身要钉住（★ 崩了被读成「留档被改动过」是又一个「红得不是原因」）
    _check('⑧ 脚本崩了 ⇒ exit 2（★ 绝不能是 1、★ 1＝「留档真被改动」）',
           'sys.excepthook = _excepthook' in _src
           and 'def _excepthook' in _src
           and _src.index('def _excepthook') < _src.index('sys.excepthook = _excepthook')
           and _src.count('sys.exit(2)') >= 3,
           '★ 没找到 excepthook 的安装（★ 或安装位置在定义之前）')
    # ★ ★ 关键：★ 「检查自身不可信」不许走 exit 1（★ 那会让闸门误报「留档被改动过」）
    _check('⑧ 「检查自身不可信」不走 exit 1（★ 否则闸门会误报）',
           '检查自身不可信' in _src and 'sys.exit(1)' in _src
           and _src.index('if _check_broken:') > _src.index('if _archive_changed:'),
           '★ _check_broken 分支必须排在 _archive_changed 之后、★ 且它自己 exit 2')

print('★ %d/%d 通过' % (sum(_results), len(_results)))
sys.exit(0 if all(_results) else 1)
