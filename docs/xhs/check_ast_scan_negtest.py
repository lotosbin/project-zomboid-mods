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
import io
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


def _shorten_negtests(patched):
    """把【两处 spawn 负测子进程】换成【空操作脚本】。

    ★ ★★★ 必须短路的原因（★ 我自己撞出来的）：
      · 检查脚本会 spawn `check_ast_scan_negtest.py`（★ 就是本文件）
      · 本文件再 exec 检查脚本 ⇒ ★★ 无限递归 ⇒ ★ 卡死
    ★ ★★ 而短路掉它们【不影响本文件要验的东西】：
      · ① 那三条零扫描护栏在 spawn 之前就跑了（★ 它们在脚本前部）
      · ② 短路的是【④段的两个负测】、★ 而本文件只关心「清单空／跳过分支 ⇒ 哪个退出码」
      · ③ 被短路的只是「判据能不能被证伪」那一项、★ 它另有自己的负测文件在管
    ★ ★★ 怎么短路：★ 把【子进程指向的那个脚本】换成一个【空操作脚本】
      ——★ 而不是把 subprocess.run 整句改掉（★ 那样后面读 r.stdout 会炸）
    """
    import tempfile

    _stub = os.path.join(tempfile.gettempdir(), 'xhs_noop_negtest.py')
    if not os.path.exists(_stub):
        io.open(_stub, 'w', encoding='utf-8').write(
            '# ★ 空操作：★ 负测短路用（★ 避免与 check_ast_scan_negtest.py 递归）\n'
            'import sys\nsys.exit(0)\n')
    patched = patched.replace(
        "r = subprocess.run([sys.executable, NEGTEST], capture_output=True, text=True)",
        "r = subprocess.run([sys.executable, %r], capture_output=True, text=True)" % _stub)
    patched = patched.replace(
        "_r2 = subprocess.run([sys.executable, AST_NEGTEST], capture_output=True, text=True)",
        "_r2 = subprocess.run([sys.executable, %r], capture_output=True, text=True)" % _stub)
    return patched


def _run_checker_with_body_removed():
    """造「已发布留档的「## 正文」段被删掉」这个场景、★ 返回检查的退出码。

    ★ ★★★ 造场景的正确做法（★ 我先试了【拷一份文案到临时目录】、★ 那条路走不通）：
      · 检查脚本用 `git show <基线>:<仓库相对路径>` 查基线
      · ⇒ ★ 副本路径若与基线里的路径不同、★ 基线就查不到
      · ⇒ ★ 会走「基线无文件」那一支、★ 测到的是【另一个分支】⇒ ★★ **假测**
    ★ ★★ 正确做法：★ 在内存里把 body() 改成【永远返回 None】
      ⇒ ★ 那正是「正文段被删掉或改名」在检查脚本眼里的样子
      ⇒ ★ 走的是【真正要测的那一支】、★ 且主仓一个字节都不动
    """
    _checker = os.path.join(HERE, 'check_archive_integrity.py')
    if not os.path.exists(_checker):
        return -1
    _src = io.open(_checker, encoding='utf-8').read()
    # ★ 把 body() 改成「永远返回 None」（★ 语法合法、★ 注入点真会被走到）
    #   ——★ ★★ 注意（★ 我先写了一版、★ 它把 docstring 变成了孤儿字符串 ⇒ SyntaxError）：
    #   ★ ★★ 注入必须【既到得了那一步、★ 又不破坏到达它的前提】⇒ ★ 保留函数头与 docstring
    # ★ ★★ 用 AST 定位 body() 这个函数的【整段】（★ 比按文本找稳得多：
    #   ★ ★★ 我先前按文本找、★ 抓到了 docstring 的第二行 ⇒ 语法坏了
    #   ——★ ★★ 教训：★ 【注入点要按【结构】定位、★ 不要按【文本】定位】）
    import ast as _ast

    _tree = _ast.parse(_src)
    _fn = None
    for _node in _tree.body:
        if isinstance(_node, _ast.FunctionDef) and _node.name == 'body':
            _fn = _node
            break
    if _fn is None:
        return -1
    _lines_s = _src.split('\n')
    _lines_s[_fn.lineno - 1:_fn.end_lineno] = [
        'def body(s):',
        '    return None  # ★ 负测注入：★ 模拟「留档的正文段被删掉」',
    ]
    _patched = '\n'.join(_lines_s)
    _patched = _shorten_negtests(_patched)
    _g = {'__file__': _checker, '__name__': '__main__'}
    _old_hook = sys.excepthook
    try:
        exec(compile(_patched, _checker, 'exec'), _g)
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else (0 if _e.code is None else 1)
    except BaseException:
        _rc = 1
    finally:
        sys.excepthook = _old_hook
    return _rc


def _run_checker_replacing(anchor, repl):
    """把检查脚本源码里【某一行】换成别的、★ 在内存里跑一次、★ 返回退出码。

    ★ ★★ 与 _run_checker_with 同理：★ 主仓一个字节都不动、★ 只在内存里改字符串。
    """
    _checker = os.path.join(HERE, 'check_archive_integrity.py')
    if not os.path.exists(_checker):
        return -1
    _src = io.open(_checker, encoding='utf-8').read()
    if _src.count(anchor) != 1:
        return -1
    _patched = _shorten_negtests(_src.replace(anchor, repl, 1))
    _g = {'__file__': _checker, '__name__': '__main__'}
    _old_hook = sys.excepthook
    try:
        exec(compile(_patched, _checker, 'exec'), _g)
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else (0 if _e.code is None else 1)
    except BaseException:
        _rc = 1
    finally:
        sys.excepthook = _old_hook
    return _rc


def _run_checker_with(list_name):
    """把检查脚本源码里的某张清单换成空的、★ 在内存里跑一次、★ 返回它的退出码。

    ★ ★★ 为什么在内存里跑（★ 而不是拷一份到 /tmp）：
        ★ 那个脚本按【相对路径】读仓库的留档、★ 而且 `import ast_scan` 依赖
        ★ `docs/xhs` 在 sys.path 上 ⇒ ★ 拷到别处会【路径全断】、★ 测的就不是同一个脚本了。
    ★ ★★ 为什么这样仍然算「隔离」（★ 纪律：★ 负测不许碰主仓）：
        ★ **主仓那个文件一个字节都不动**（★ 只在内存里改字符串）｜★ 只读它的源码。
    ★ ★★ 为什么必须真跑（★ @bin2_extension_mod_dev ④ 那条元教训）：
        ★ 「★ 改完一条【从没被走过的分支】、★ 先确认它真能被走到」
        ——★ 那三条分支正常运行时永远走不到、★ ⇒ ★ 只能【造场景】把它们逼出来。
    """
    import ast
    import tempfile

    _checker = os.path.join(HERE, 'check_archive_integrity.py')
    if not os.path.exists(_checker):
        return -1
    _src = io.open(_checker, encoding='utf-8').read()
    _tree = ast.parse(_src)
    _target = None
    for _node in _tree.body:
        if isinstance(_node, ast.Assign) and len(_node.targets) == 1 \
                and isinstance(_node.targets[0], ast.Name) \
                and _node.targets[0].id == list_name:
            _target = _node
            break
    if _target is None:
        return -1
    _lines = _src.split('\n')
    _start = _target.lineno - 1
    _end = _target.end_lineno - 1
    _lines[_start:_end + 1] = ['%s = []' % list_name]
    _patched = '\n'.join(_lines)

    # ★ ★★★ ★★ 必须把【两处 spawn 负测子进程】短路掉（★ 否则递归）：
    #   ★ 检查脚本会 spawn `check_ast_scan_negtest.py`（★ 就是本文件）
    #   ⇒ ★ 本文件再 exec 检查脚本 ⇒ ★★ 无限递归 ⇒ ★ 卡死
    #   ★ ★★ 而短路掉它们【不影响本测试要验的东西】：★
    #   ★ ★★ ① 那三条零扫描护栏在 spawn 之前就跑了（★ 它们在 L222/L226/L277）
    #   ★ ★★ ② 短路的是【④段的两个负测】、★ 而本测试只关心「清单空 ⇒ exit 2」
    #   ★ ★★ ⇒ ★ 被短路的只是「判据能不能被证伪」这一项、★ 它另有自己的负测文件在管
    #   ★ ★★ 怎么短路：★ 把【子进程指向的那个脚本】换成一个【空操作脚本】
    #   ★   ——★ 而不是把 subprocess.run 整句改掉（★ 那样后面读 r.stdout 会炸）
    #   ★   ——★ 空操作脚本 exit 0 ⇒ 那两段判据「护栏负测通过／AST 判据负测通过」
    _stub = os.path.join(tempfile.gettempdir(), 'xhs_noop_negtest.py')
    if not os.path.exists(_stub):
        io.open(_stub, 'w', encoding='utf-8').write('# ★ 空操作：★ 负测短路用\nimport sys\nsys.exit(0)\n')
    _patched = _patched.replace(
        "r = subprocess.run([sys.executable, NEGTEST], capture_output=True, text=True)",
        "r = subprocess.run([sys.executable, %r], capture_output=True, text=True)" % _stub)
    _patched = _patched.replace(
        "_r2 = subprocess.run([sys.executable, AST_NEGTEST], capture_output=True, text=True)",
        "_r2 = subprocess.run([sys.executable, %r], capture_output=True, text=True)" % _stub)

    _g = {'__file__': _checker, '__name__': '__main__'}
    _old_hook = sys.excepthook
    try:
        exec(compile(_patched, _checker, 'exec'), _g)
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else (0 if _e.code is None else 1)
    except BaseException:
        _rc = 1
    finally:
        sys.excepthook = _old_hook
    return _rc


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

# ── ⑨ 【零扫描护栏】那三条分支必须【真的会被走到】、★ 而且真的被钉住
#      （★ 2026-10-24 09:4x、★ @bin2_extension_mod_dev ④ 那条元教训：
#        「★ 改完一条【从没被走过的分支】、★ 先确认它真能被走到」
#        ——★ 他那条是 shell 侧的、★ 而这三个分支在我域【正常运行时永远走不到】）
#   ⇒ ★ 它们里面若有错、★ 一直没人发现；★ 若有人改坏、★ 也没人会发现
print('★ 零扫描护栏负测（★ 那三条【正常跑永远走不到】的分支）：')
_ZERO_CASES = ['DOC_TARGETS', 'PNG_TARGETS', 'GENERATOR_RULES']
for _label in _ZERO_CASES:
    # ★ 把清单换成空的、★ 跑一次检查、★ 它必须【不报成功】
    _rc = _run_checker_with(_label)
    _check('⑨ 清单被清空（%s）⇒ 不许报「全部仍是原样」' % _label,
           _rc != 0, 'exit=%s（★ 期望非 0）' % _rc)
    _check('⑨ 清单被清空（%s）⇒ exit 2（★ 是「没验」、★ 不是「留档被改」）' % _label,
           _rc == 2, 'exit=%s（★ 期望 2）' % _rc)

# ── ⑩ 【「什么都没检到」不许长得像「全都正常」】（★ 2026-10-24 09:5x）
#      ★ 我自己核出来的洞：★ 留档的「## 正文」段被删掉／改名 ⇒
#        检查印「? 找不到「## 正文」段」然后 continue ⇒ exit 0 ⇒
#        ★★ 闸门说「✓ 留档未被改动」——★ ★ 而留档其实已经被改了
#   ⇒ ★ 这些「静默跳过」的分支必须【各自归到正确的退出码】、★ 且有断言钉住
print('★ 静默跳过分支负测（★ 「没检到」不许长得像「全都正常」）：')
# ★ ① 留档的正文段找不到 ⇒ 该算【留档真被改动】
#    ★ 造场景：★ 把 DOC_TARGETS 里【第一项的 mode】改成 'whole'（★ 一个脚本不认识的比较方式）
#      ⇒ ★ 那一条会走到「未知比较方式」那一支、★ 而【正文段找不到】那一支就永远走不到
#      ⇒ ★ ★★ 所以两条必须【分开造场景】、★ 不能用同一个注入去测两条
_rc = _run_checker_replacing(
    "('docs/xhs/笔记素材/文案.md',        'db298cc', 'body'),",
    "('docs/xhs/笔记素材/文案.md',        'db298cc', 'whole'),")
_check('⑩ 未知比较方式 ⇒ exit 2（★ 是「没验」、★ 不静默跳过）',
       _rc == 2, 'exit=%s（★ 期望 2）' % _rc)
# ★ ② 「未知比较方式」那一支【不许静默跳过】⇒ 源码里必须有 _check_broken = True
_src = io.open(os.path.join(HERE, 'check_archive_integrity.py'), encoding='utf-8').read()
_check('⑩ 「未知比较方式」那一支被钉住（★ 它自己置 _check_broken）',
       "print(f'✗ {path}: 未知比较方式 {mode}（★ ★ 配置写错了、★ 这一项没验）')" in _src
       and _src.count('_check_broken = True') >= 4,
       '★ 找不到那一条的 _check_broken')
# ★ ③ 「正文段找不到」⇒ 该算【留档真被改动】⇒ exit 1（★ 造场景：★ 改掉已发布留档的正文标题）
_rc = _run_checker_with_body_removed()
_check('⑩ 留档的正文段被删掉/改名 ⇒ exit 1（★ 是「留档真被改动」）',
       _rc == 1, 'exit=%s（★ 期望 1）' % _rc)

print('★ %d/%d 通过' % (sum(_results), len(_results)))
sys.exit(0 if all(_results) else 1)
