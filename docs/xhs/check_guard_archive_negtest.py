#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★★ 共用护栏 make_note_lib.guard_archive 的负测（★ 决定性：★ 改坏它必须先叫）

★ 纪律（★ B站运营 ③ 的同型、★ 我自己 10-24 也栽过）：★ 「新写的检查脚本自己也要先被负测打一遍」
★ ⇒ 本文件造 5 个场景、★ 每个场景断言**期望的 exit code 与输出文本**。

★ ★★ 关键：★ 第 5 例是**放行侧**的负测 —— 证明它不是「永远 exit 2」也不是「永远 exit 0」。

★ ★★ 为什么要单独放一个文件（★ 2026-10-24 收敛护栏时想到的）：
★   `check_archive_integrity.py` 查的是「源码里有没有调护栏」⇒ ★ 那只能证明"调用还在"、
★   证明不了"护栏真会拦"。★ ★ **本文件才是护栏行为本身的证伪装置**。

用法：python3 docs/xhs/check_guard_archive_negtest.py
★ 期望：★ 5/5 通过、★ exit 0
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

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
    print("★ %d/%d 通过" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
