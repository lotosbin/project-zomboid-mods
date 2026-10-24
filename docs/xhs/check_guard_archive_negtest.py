#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★★ 共用护栏 make_note_lib.guard_archive 的负测（★ 决定性：★ 改坏它必须先叫）

★ 纪律（★ B站运营 ③ 的同型、★ 我自己 10-24 也栽过）：★ 「新写的检查脚本自己也要先被负测打一遍」
★ ⇒ 本文件造 5 + 4 个场景、★ 每个场景断言**期望的 exit code 与输出文本**。

★ ★★ 关键：★ 第 5 例是**放行侧**的负测 —— 证明它不是「永远 exit 2」也不是「永远 exit 0」。

★ ★★ 为什么要单独放一个文件（★ 2026-10-24 收敛护栏时想到的）：
★   `check_archive_integrity.py` 查的是「源码里有没有调护栏」⇒ ★ 那只能证明"调用还在"、
★   证明不了"护栏真会拦"。★ ★ **本文件才是护栏行为本身的证伪装置**。

用法：python3 docs/xhs/check_guard_archive_negtest.py
★ 期望：★ 12/12 通过、★ exit 0
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# ★ ★★★ 解释器自检（★ 2026-10-24 09:10、★ @bin2_extension_mod_dev 报的闸门第 7 项红）：
#   ★ 本脚本的探针会 `from make_note_lib import guard_archive` ⇒ ★ make_note_lib 顶部 `from PIL import …`
#   ⇒ ★★ **缺 Pillow 时、子进程会 ModuleNotFoundError 退出** ⇒ 负测报「0/8 通过」
#   ⇒ ★★ 而闸门第 7 项只看 exit code ⇒ 它把【环境缺依赖】报成「留档被改动过」
#   ⇒ ★★★ **那是【红得不是原因】**：★ 护栏好好的、★ 是环境问题
#   ⇒ ★★ 所以先自检、★ 缺依赖就**明确说缺哪个、怎么解决**、★ exit 2（★ 与「护栏坏了」区分开）。
try:
    from PIL import Image  # noqa: F401
    _PIL_OK = True
    _PIL_ERR = ''
except Exception as _e:                     # ★ ImportError / OSError 都算（★ Pillow 装坏也会抛 OSError）
    _PIL_OK = False
    _PIL_ERR = '%s: %s' % (type(_e).__name__, _e)
if not _PIL_OK:
    # ★ ★★★ 换一个有 Pillow 的解释器重跑（★ 2026-10-24 09:12、★ 我域内解决、★ 闸门一行都不用改）
    #   ★ 为什么要自动换：★ 闸门第 7 项用系统 `python3` 调检查脚本 ⇒ ★★ 「环境缺依赖」被报成
    #     「留档被改动过」（★ ★ 红得不是原因）⇒ ★★ 换解释器跑、★ 结论才是真的
    #   ★ 候选来源（★ 按优先级、★ 不写死单个路径）：
    #     ① 环境变量 XHS_PYTHON（★ 显式指定、★ 最高优先）
    #     ② ~/.dsh/dsh-runtimes/*/dependencies/python/bin/python3（★ 仓库其它域的约定、★ 见
    #        bin2_companion_alpaca/tools/check.sh 的 PY="${PY:-…}"）
    #     ③ shutil.which 找到的 python3（★ 挨个试、★ 看哪个能 import PIL）
    #   ★ ★★ 无限递归护栏：★ 重跑时带 XHS_PIL_REEXEC=1（★ 换的解释器若也缺 PIL、★ 不再换、★ 直接报错）
    _cands = []
    if os.environ.get('XHS_PYTHON'):
        _cands.append(os.environ['XHS_PYTHON'])
    _glob = os.path.expanduser('~/.dsh/dsh-runtimes/*/dependencies/python/bin/python3')
    import glob as _glob_mod
    _cands += sorted(_glob_mod.glob(_glob))
    for _name in ('python3', 'python3.12', 'python3.11', 'python3.10'):
        import shutil as _shutil_mod
        _w = _shutil_mod.which(_name)
        if _w:
            _cands.append(_w)
    _picked = None
    for _c in _cands:
        if not _c or not os.path.isfile(_c):
            continue
        try:
            _r = subprocess.run([_c, '-c', 'import PIL'], capture_output=True)
        except Exception:
            continue
        if _r.returncode == 0:
            _picked = _c
            break
    if _picked and not os.environ.get('XHS_PIL_REEXEC'):
        print('⚠ 当前解释器缺 Pillow（%s）⇒ ★ **自动改用有 Pillow 的解释器重跑**：%s'
              % (sys.executable, _picked))
        _env = dict(os.environ)
        _env['XHS_PIL_REEXEC'] = '1'
        _env['XHS_PYTHON'] = _picked
        try:
            os.execve(_picked, [_picked, os.path.abspath(__file__)] + sys.argv[1:], _env)
        except Exception as _e:
            print('   ⇒ 换解释器失败：%s: %s' % (type(_e).__name__, _e))
    # ★ 换不动（★ 没有候选、★ 或候选也缺 PIL、★ 或已经重跑过一次）⇒ ★★ **明确说缺什么**
    print('✗ ✗✗ **环境缺 Pillow、★ 本负测没法跑**（★ 不是护栏坏了）')
    print('   ⇒ 原因：%s' % _PIL_ERR)
    print('   ⇒ 本脚本的探针要 import make_note_lib、★ 而它顶部有 `from PIL import …`')
    print('   ⇒ ★★★ **别把这当成「护栏失效」**：★ 换一个有 Pillow 的解释器再跑')
    print('   ⇒ 例：XHS_PYTHON=<带 Pillow 的 python3> python3 docs/xhs/check_guard_archive_negtest.py')
    print('   ⇒ 或：/Users/liubinbin/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3'
          ' docs/xhs/check_guard_archive_negtest.py')
    sys.exit(2)


# ★ 探针：★ out（实际输出目录）／out_default（留档目录）／files／额外参数都可变
PROBE = r'''
import os, sys
sys.path.insert(0, {here!r})
from make_note_lib import guard_archive

OUT = {out!r}     # ★ 这次要写的目录
DEF = {def_!r}    # ★ 「已发布留档目录」
FILES = {files!r} # ★ 要比对的文件名列表

def gen_to(dst):
    with open(os.path.join(dst, "a.png"), "wb") as f:
        f.write(b"GEN")
    for n in FILES:
        if n == "文案.md":
            with open(os.path.join(dst, n), "wb") as f:
                f.write(b"BODY")

guard_archive(OUT, DEF, FILES, gen_to,
              diff_label={label!r}, next_gen={nxt!r}, warns_copy={warns!r})
print("PASSED-THROUGH")
'''


def run_case(name, archive_a, has_md, extra, argv, want_exit, want, notwant):
    tmp = tempfile.mkdtemp(prefix="guard_negtest_")
    try:
        archive = os.path.join(tmp, "archive")     # ★ 留档目录
        other = os.path.join(tmp, "other")         # ★ 另一个目录（给第 5 例用）
        os.makedirs(archive)
        os.makedirs(other)
        with open(os.path.join(archive, "a.png"), "wb") as f:
            f.write(archive_a)
        if has_md:
            with open(os.path.join(archive, "文案.md"), "wb") as f:
                f.write(b"OLD-BODY")
        files = ["a.png"] + (["文案.md"] if has_md else [])
        # ★ 第 5 例：OUT 用 other、DEF 用 archive ⇒ 不该比对
        out_dir = other if name.startswith("输出目录≠留档") else archive
        # ★ 额外参数里带着 %r 的片段、★ 所以用具名占位符（★ 避免 % 格式化二次解释）
        m = re.search(r"diff_label=('[^']*'|None), next_gen=('[^']*'|None), warns_copy=(True|False)", extra)
        code = PROBE.format(here=HERE, out=out_dir, def_=archive, files=files,
                            label=eval(m.group(1)), nxt=eval(m.group(2)),
                            warns=eval(m.group(3)))
        p = subprocess.run([sys.executable, "-c", code] + argv,
                           capture_output=True, text=True, cwd=HERE)
        ok = (p.returncode == want_exit)
        ok = ok and (want in p.stdout)
        ok = ok and (notwant not in p.stdout)
        print("  %-34s exit=%d(期望%d) %s" % (name, p.returncode, want_exit,
                                              "✔" if ok else "✘"))
        if not ok:
            print("      stdout:", p.stdout.strip()[:220])
            print("      stderr:", p.stderr.strip()[:220])
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_argv_case(name, argv, want_out, want_flag_still_there):
    """★ 测 `out_dir_argv`（★ ★ 病在【护栏与调用方之间】、★ 而不在护栏内部）。

    ★ 为什么单列一类（★ 2026-10-24、★ @哔哩哔哩运营 报的缺陷）：
      · 护栏的报错信息第 ③ 条教的是「确认差异是已知且可接受 → 加 --force-archive 重跑」。
      · 而生成器原本写 `out = sys.argv[1] if len(sys.argv) > 1 else OUT_DEFAULT`
        ⇒ ★★ **`--force-archive` 被 argv[1] 当成了输出路径** ⇒ 护栏第一个早退就放行
        ⇒ ★★ **那句指示按字面执行是【无效的】**、★ 而且会生成一个垃圾目录。
      · ⇒ 本例断言两件事：★ ① 取路径时**跳过 flag**（得到默认目录）
                            ② **sys.argv 里那个 flag 还在**（★ 否则护栏看不见它、★ 就不会跳过检查）
    """
    code = (
        "import sys\n"
        "sys.path.insert(0, %r)\n"
        "from make_note_lib import out_dir_argv\n"
        "sys.argv = %r\n"
        "print('OUT=' + out_dir_argv('DEFAULT_DIR'))\n"
        "print('FLAG_STILL=' + str('--force-archive' in sys.argv))\n"
    ) % (HERE, argv)
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=HERE)
    out = ""
    flag = ""
    for line in p.stdout.split("\n"):
        if line.startswith("OUT="):
            out = line[4:]
        if line.startswith("FLAG_STILL="):
            flag = line[11:]
    ok = (p.returncode == 0 and out == want_out
          and flag == ("True" if want_flag_still_there else "False"))
    print("  %-34s exit=%d out=%r flag_in_argv=%s %s"
          % (name, p.returncode, out, flag, "✔" if ok else "✘"))
    if not ok:
        print("      stdout:", p.stdout.strip()[:220])
        print("      stderr:", p.stderr.strip()[:220])
    return ok

# ★ ★★ 第 7 类（★ 2026-10-24、★ @小红书运营 修护栏时加的）：★ 护栏按【已发布的内容】判、★
#   ★ 不按【全文】判 ⇒ 三个场景各钉一条。

PROBE_MD = r"""
import os, sys
sys.path.insert(0, {here!r})
from make_note_lib import guard_archive

OUT = {out!r}
DEF = {def_!r}

def gen_to(dst):
    with open(os.path.join(dst, "文案.md"), "w", encoding="utf-8") as f:
        f.write({gen!r})

guard_archive(OUT, DEF, ["文案.md"], gen_to,
              diff_label="文件", next_gen=None, warns_copy=True)
print("PASSED-THROUGH")
"""


def run_md_case(name, gen_text, archive_text, want_exit, want, notwant):
    """★ 造两个 .md（★ 生成器输出 vs 留档）★ 跑护栏、★ 断言 exit code 与关键文本。"""
    tmp = tempfile.mkdtemp(prefix="guard_md_")
    try:
        archive = os.path.join(tmp, "archive")
        os.makedirs(archive)
        with open(os.path.join(archive, "文案.md"), "w", encoding="utf-8") as f:
            f.write(archive_text)
        code = PROBE_MD.format(here=HERE, out=archive, def_=archive, gen=gen_text)
        p = subprocess.run([sys.executable, "-c", code], capture_output=True,
                           text=True, cwd=HERE)
        ok = (p.returncode == want_exit)
        ok = ok and (want in p.stdout)
        ok = ok and (notwant not in p.stdout)
        print("  %-40s exit=%d(期望%d) %s" % (name, p.returncode, want_exit,
                                               "✔" if ok else "✘"))
        if not ok:
            print("      stdout:", p.stdout.strip()[:300])
            print("      stderr:", p.stderr.strip()[:300])
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ★ 三份素材：★ 生成器那份是「稿源」、★ 留档那份是「发布后追加了记录层」
_GEN = """# 小红书笔记文案（测试）

## 标题（10 字）

标题在这里

## 正文

正文第一行。
正文第二行。

## 事实来源

事实来源一行。
"""

# ★ 留档：★ 正文逐字节相同、★ 只多了一个「已发布原样」的标记块 ＝ 【纯记录层差异】
_REC = """# 小红书笔记文案（测试）

> **已发布（2026-01-01）。本文件的正文/配图是「当时发出去的原样」，不要再改。**

## 标题（10 字）

标题在这里

## 正文

正文第一行。
正文第二行。

## 事实来源

事实来源一行。
"""

# ★ 留档：★ 正文被改了一行 ＝ 【已发布的内容真的变了】
_CHANGED = _REC.replace("正文第二行。", "正文第二行（被人改过）。")

# ★ 留档：★ 根本没有「## 标题」「## 正文」段 ＝ 【判据落空 ⇒ 回退全文逐字节比】
_NO_SECTIONS = """# 小红书笔记文案（测试）

只有一行没有段落的纯文本。
"""


MD_CASES = [
    # (名字, 生成器文本, 留档文本, 期望 exit, 必须出现的文本, 必须不出现的文本)
    # ★ ★★ 注意 `notwant` 盯的是【③ 那条指示的整行】、★ 不是「--force-archive」这个词本身
    #   ——★ 因为记录层分支里【明说了不给那条路】、★ 那句话里会出现这个词
    ("已发布内容变了⇒exit2且给--force-archive",
     _GEN, _CHANGED, 2, "③ 确认差异是已知且可接受 → 加 --force-archive 重跑", "PASSED-THROUGH"),
    ("只有记录层不同⇒exit2且【不给】--force-archive",
     _GEN, _REC, 2, "不给 --force-archive 那条路", "③ 确认差异是已知且可接受"),
    ("判据落空⇒回退全文比⇒exit2",
     _GEN, _NO_SECTIONS, 2, "不一致", "PASSED-THROUGH"),
    ("逐字节相同⇒放行",
     _GEN, _GEN, 0, "PASSED-THROUGH", "不一致"),
]



CASES = [
    ("差异存在⇒exit2", b"OLD", False,
     "diff_label='文件', next_gen=None, warns_copy=True",
     [], 2, "不一致", "PASSED-THROUGH"),
    ("无差异⇒放行", b"GEN", False,
     "diff_label='文件', next_gen=None, warns_copy=True",
     [], 0, "PASSED-THROUGH", "不一致"),
    ("--force-archive⇒放行", b"OLD", False,
     "diff_label='文件', next_gen=None, warns_copy=True",
     ["--force-archive"], 0, "PASSED-THROUGH", "不一致"),
    ("warns_copy=False⇒不印覆盖警告", b"OLD", True,
     "diff_label='PNG', next_gen='x.py', warns_copy=False",
     [], 2, "PNG", "整份覆盖"),
    ("输出目录≠留档⇒不比对", b"OLD", False,
     "diff_label='文件', next_gen=None, warns_copy=True",
     [], 0, "PASSED-THROUGH", "不一致"),
]

# ★ ★★ 第 6 类（★ 新缺陷、★ 2026-10-24）：★ 取路径时 flag 不得被当成路径、★ 且不得从 sys.argv 消失。
ARGV_CASES = [
    ("flag 不会被当成输出路径", ["make_note.py", "--force-archive"], "DEFAULT_DIR", True),
    ("flag 在前、路径在后⇒用路径", ["make_note.py", "--force-archive", "OUT_DIR"], "OUT_DIR", True),
    ("没有 flag⇒用默认目录", ["make_note.py"], "DEFAULT_DIR", False),
]


def main():
    print("★ guard_archive 负测（★ 5 例）：")
    results = [run_case(*c) for c in CASES]
    print("★ out_dir_argv 负测（★ %d 例、★ 取路径不得把 flag 当路径）：" % len(ARGV_CASES))
    results += [run_argv_case(*c) for c in ARGV_CASES]
    print("★ guard_archive 文字版负测（★ %d 例、★ 按【已发布的内容】判而非全文）：" % len(MD_CASES))
    results += [run_md_case(*c) for c in MD_CASES]
    print("★ %d/%d 通过" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
