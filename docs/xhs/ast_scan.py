#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""【AST 静态求值】版生成器扫描器（★ 替代「正则读源码文本」）。

★★ ★★ 为什么必须 AST（★ 2026-10-24 09:2x）：
　　｜★★ 起因：★ @哔哩哔哩运营 提的总纲「★ 一个集合的检查、★ 必须同时回答三件事：
　　｜　　　① 我【打算】检的（清单）② 实际【检到】的（运行时）③ 【两者不等】时怎么办」
　　｜★★ 而 @bin2_extension_mod_dev 在他自己域里撞过：★ **断言去 grep 源码文本**、
　　｜　　　⇒ 修好实现之后、★ 注释里还留着那个词、★ 断言照样绿 ⇒ ★★ **判据要跟着【实现】走**
　　｜★★ ⇒ ★★ **同一个根**：★ 我域旧判据也是【读源码文本】：
　　｜　　　· 旧判据：★ 正则 `os\.path\.join\(HERE,\s*"(笔记素材[^"]*)"\)` ⇒ ★★ **只认一种写法**
　　｜　　　· 旧判据：★ `'guard_archive(' in _src` ⇒ ★★ **注释里写一句就能骗过**
　　｜★★ ⇒ 旧判据的三个漏法（★ 已逐个实测、★ 全部漏）：

　　｜★★ **漏法 ①（变量间接）**：★ `DIRNAME = "笔记素材-X"` ／ `os.path.join(HERE, DIRNAME)`
　　｜★★ **漏法 ②（字符串拼接）**：★ `os.path.join(HERE, "笔记素材-" + "X")`
　　｜★★ **漏法 ③（换基底）**：★ `os.path.join(os.path.dirname(__file__), "笔记素材-X")`

　　｜★★ ⇒ ★★ **改成解析 AST、按语义求值**：★ 读【运行时语义】、★ 不读【源码文本】
　　｜★★ ⇒ ★★ **注释、docstring、字符串字面量里写什么都骗不过它**

★★ 判据的两个概念（★ ★ 按语义分、★ 不按变量名白名单）：
　　｜★★ **根（root）** ＝【HERE 派生量】⇒ `os.path.join(根, X)` 的 **X 才是「要建的目录名」**
　　｜★★ **整条目录路径** ＝【已能解析出目录名的量】⇒ `os.path.join(它, n)` 的 n 是【文件名】、★ 不管

★★ 「无法静态判定」为什么必须报出来（★ 静默跳过 ＝ 又一个死角）：
　　｜★★ `os.path.join(根, Y)` 而 Y 静态求不出 ⇒ ★★ **它可能就是个目录名、★ 而我们看不见**
　　｜★★ ⇒ ★★ **不静默跳过、★ 计数报出来**（★ 调用方决定它是「该人工确认」还是「真漏了」）

用法：★ from ast_scan import scan, uses_argv1
"""
import ast as _ast

# ★ 「根」的判定：★ ① 约定名 ② 「从 __file__ 派生的路径」两种形态
_HERE_NAMES = ('HERE', '_HERE', 'HERE_DIR', '_HERE_DIR')


def _str_const(node, env):
    """★ 静态求一个表达式的字符串值、★ 求不出返回 None（★ 不猜、★ 不瞎报）"""
    if isinstance(node, _ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, _ast.BinOp) and isinstance(node.op, _ast.Add):
        left = _str_const(node.left, env)
        right = _str_const(node.right, env)
        if left is not None and right is not None:
            return left + right
    if isinstance(node, _ast.Name):
        v = env.get(node.id)
        return v if isinstance(v, str) else None
    return None


def _is_here_like(node, env):
    """★ 这个表达式是不是【路径的根】（★ HERE 或它的派生量）"""
    if isinstance(node, _ast.Name):
        return node.id in _HERE_NAMES
    if isinstance(node, _ast.Call):
        fname = ''
        if isinstance(node.func, _ast.Attribute):
            fname = node.func.attr
        # ★ os.path.dirname(__file__) ／ os.path.abspath(__file__) ／ Path(__file__).parent
        if fname in ('dirname', 'abspath', 'realpath', 'parent'):
            return True
    if isinstance(node, _ast.Attribute) and node.attr == 'parent':
        return True
    return False


def _env(tree):
    """★ 模块级常量表（★ 支持 str／int、★ 支持变量间接、★ 支持「根 + 名字」⇒ 目录名）"""
    env = {}
    for _ in range(4):
        for node in _ast.walk(tree):
            if not isinstance(node, _ast.Assign):
                continue
            for target in node.targets:
                if not isinstance(target, _ast.Name):
                    continue
                if isinstance(node.value, _ast.Constant) and isinstance(node.value.value, int):
                    env[target.id] = node.value.value
                    continue
                # ★ NAME = join(根, "目录名") ⇒ NAME 本身【是一条目录路径】
                if (isinstance(node.value, _ast.Call) and isinstance(node.value.func, _ast.Attribute)
                        and node.value.func.attr == 'join' and len(node.value.args) >= 2
                        and _is_here_like(node.value.args[0], env)):
                    tail = _str_const(node.value.args[1], env)
                    if tail is not None:
                        env[target.id] = tail
                    continue
                v = _str_const(node.value, env)
                if v is not None:
                    env[target.id] = v
    return env


def scan(src):
    """★ 返回 (目录名列表, 是否真的调 guard_archive, 无法静态判定的根目录 join 数)

    ★ 「无法静态判定」＝ ★ 一个 `join(根, Y)`、★ 而 Y 静态求不出
      ⇒ ★ 它可能就是个目录名、★ 而我们看不见 ⇒ ★ **必须报出来、★ 不能静默跳过**
    """
    tree = _ast.parse(src)
    env = _env(tree)
    dirs = set()
    guard = False
    unknown = 0

    for node in _ast.walk(tree):
        if isinstance(node, _ast.Call):
            func = node.func
            fname = func.attr if isinstance(func, _ast.Attribute) else (
                func.id if isinstance(func, _ast.Name) else '')
            if fname == 'guard_archive':
                # ★ ★ 真调用、★ 不是注释里写的那几个字
                guard = True
            if fname == 'join' and len(node.args) >= 2 and _is_here_like(node.args[0], env):
                tail = _str_const(node.args[1], env)
                if tail is None:
                    unknown += 1
                elif tail.startswith('笔记素材'):
                    dirs.add(tail)
    return sorted(dirs), guard, unknown


def uses_argv1(src):
    """★ 真的取 `sys.argv[1]` 当路径（★ AST 判定、★ 注释与字符串骗不过）"""
    tree = _ast.parse(src)
    env = _env(tree)
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Subscript):
            value = node.value
            if (isinstance(value, _ast.Attribute) and value.attr == 'argv'
                    and isinstance(value.value, _ast.Name) and value.value.id == 'sys'):
                idx = None
                if isinstance(node.slice, _ast.Constant):
                    idx = node.slice.value
                elif isinstance(node.slice, _ast.Name):
                    iv = env.get(node.slice.id)
                    if isinstance(iv, int):
                        idx = iv
                if idx == 1:
                    return True
    return False
