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


def main():
    print("★ guard_archive 负测（★ 5 例）：")
    results = [run_case(*c) for c in CASES]
    print("★ %d/%d 通过" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
