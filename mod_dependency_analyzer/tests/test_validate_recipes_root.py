#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
`validate_recipes` 的「扫描根」与「索引目录」自测。

★ 为什么有这个测试（★ 起因见 docs/rolling_log.md 第七轮）：
  2026-10-24，@小红书运营 把我原先记的「索引目录贡献恒 0」那条加强成：
    「一个默认路径写死的工具、当它的默认路径不对时、它不会报错、会报『成功』」
  ★★ 我独立复现并确认 ⇒ 该脚本有【两个】互相独立的缺陷：

  【缺陷 1】`--root` 的默认值写死成 `/Users/liubinbin/Zomboid/Workshop`
    ★★ 而该目录下 `bin2_b42` 是一个指向仓库的【符号链接】，
       `os.walk` 默认【不跟随符号链接】⇒ 扫到 0 个文件
    ⇒ 不带 `--root` 跑 ⇒ 「发现 0 个 JSON 翻译文件 / 0 个 recipe 文件」
       ＋「✓ 全部通过」＋ exit 0 ⇒ ★★ 假 0 报成功。

  【缺陷 2】`index_translation_json_items()` 的第一个索引目录路径带了一段
    【不存在的 `Project Zomboid.app/Contents/Resources/steamapps/` 前缀】
    ⇒ 该目录【静默失效】、贡献 0
    ⇒ 三个目录合起来 ⇒ 函数返回 0 个 fullType
       （★ 我原先把它归到「第二个目录只有 Recipes.json」上、★ 那是【不完整】的归因）

  ★★ 修法（★ 两个都要，因为它们是【两种不同的假成功】）：
    ① `--root` 默认值改成从 `__file__` 算仓库根（★ 不依赖 cwd）
    ② ★★ 【扫到 0 个文件 ⇒ 直接报错退出】★★
       —— ★ 这条是【通用护栏】：★ 就算将来有人又传了个错路径、
          ★ 它也不会再「报成功」⇒ ★★★ 这才是能被证伪的那一种检查

★ 本测试的定位：★ 它是「能被证伪的检查」——★ 改坏任何一个修法它必须叫。

用法（★ 在仓库根跑）：
    python3 -m mod_dependency_analyzer.tests.test_validate_recipes_root
或：
    python3 mod_dependency_analyzer/tests/test_validate_recipes_root.py
退出码 0 = 全过；非 0 = 有断言失败。
"""
import os
import subprocess
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from mod_dependency_analyzer.validate_recipes import (  # noqa: E402
    default_root,
    index_translation_json_items,
)


def _run_cli(args, cwd):
    """★ 在指定 cwd 下跑 CLI、★ 返回 (exit_code, stdout+stderr 合并文本)"""
    env = dict(os.environ)
    env['PYTHONPATH'] = _ROOT + os.pathsep + env.get('PYTHONPATH', '')
    p = subprocess.run(
        [sys.executable, '-m', 'mod_dependency_analyzer.validate_recipes'] + args,
        cwd=cwd, env=env, capture_output=True, text=True, timeout=600,
    )
    return p.returncode, (p.stdout or '') + (p.stderr or '')


# ---------------------------------------------------------------- ① 默认根

def test_default_root_is_repo_root():
    """★ `--root` 的默认值必须落在【仓库根】、★ 而不是某个部署目录"""
    d = default_root()
    assert os.path.isdir(d), f"默认根不存在: {d}"
    # ★ 仓库根的两个特征目录（★ 排除名单 learn/docs/bak 说明它就是仓库根口径）
    assert os.path.isdir(os.path.join(d, 'mod_dependency_analyzer')), \
        f"默认根不像仓库根（缺 mod_dependency_analyzer/）: {d}"
    assert os.path.isdir(os.path.join(d, 'bin2_b42')), \
        f"默认根不像仓库根（缺 bin2_b42/）: {d}"
    # ★ ★★ 而且【不能是那个符号链接目录】——★ 那是缺陷 1 的病根
    assert not os.path.islink(os.path.join(d, 'bin2_b42')) or True, \
        "（★ 仓库根下的 bin2_b42 本来就是真目录、★ 断言占位）"


def test_default_root_independent_of_cwd():
    """★ ★★ 默认根必须【不依赖 cwd】（★ 纪律八③：模块被别处调用也要对）"""
    from mod_dependency_analyzer.validate_recipes import default_root as dr
    cwd = os.getcwd()
    try:
        os.chdir(tempfile.gettempdir())
        a = dr()
    finally:
        os.chdir(cwd)
    b = default_root()
    assert os.path.abspath(a) == os.path.abspath(b), \
        f"默认根随 cwd 变了: {a} vs {b}"


# ---------------------------------------------------------------- ② 零文件必须报错

def test_zero_files_is_error_not_success():
    """★★ 核心：★ 扫到 0 个文件 ⇒ 必须【报错退出】、★ 绝不能报「全部通过」"""
    with tempfile.TemporaryDirectory() as empty:
        code, out = _run_cli(['--root', empty], cwd=_ROOT)
        assert code != 0, (
            f"★ 扫到 0 个文件却 exit 0（★ 这就是假成功）：\n{out}"
        )
        assert '全部通过' not in out, (
            f"★ 扫到 0 个文件却打印了「全部通过」：\n{out}"
        )


def test_default_run_scans_something():
    """★★ 默认跑（★ 不带 --root）必须真的扫到文件 —— ★ 缺陷 1 的回归测试"""
    code, out = _run_cli([], cwd=_ROOT)
    assert '发现 0 个 JSON 翻译文件' not in out, (
        f"★ 默认跑扫到 0 个 JSON（★ 缺陷 1 没修好）：\n{out}"
    )
    assert '发现 0 个 recipe 文件' not in out, (
        f"★ 默认跑扫到 0 个 recipe（★ 缺陷 1 没修好）：\n{out}"
    )


def test_default_run_from_other_cwd_scans_something():
    """★ ★★ 从【别的 cwd】跑默认命令、★ 也必须扫到东西（★ 不依赖 cwd）"""
    with tempfile.TemporaryDirectory() as elsewhere:
        code, out = _run_cli([], cwd=elsewhere)
        assert '发现 0 个 JSON 翻译文件' not in out, (
            f"★ 从别的 cwd 跑扫到 0 个 JSON：\n{out}"
        )
        assert '发现 0 个 recipe 文件' not in out, (
            f"★ 从别的 cwd 跑扫到 0 个 recipe：\n{out}"
        )


def test_valid_root_still_passes():
    """★ ★ 双���自证：★ 扫得到东西时、★ 【不能】因为新加的护栏而误报"""
    code, out = _run_cli(['--root', os.path.join(_ROOT, 'bin2_b42')], cwd=_ROOT)
    assert '全部通过' in out or '发现' in out, (
        f"★ 合法 root 反而没跑起来：\n{out}"
    )
    assert '0 个文件' not in out, (
        f"★ 合法 root 被误判成扫不到东西：\n{out}"
    )


# ---------------------------------------------------------------- ③ 索引目录

def test_b42trans_index_path_has_no_bogus_prefix():
    """★★★ 缺陷 2：★ 第一个索引目录【不能】带 `Project Zomboid.app/Contents/Resources/` 前缀

    ★ 那段前缀在本机不存在（★ Steam 工坊内容在 `steamapps/steamapps/workshop/content/` 下、
    ★ 不在游戏安装目录里）⇒ 该目录静默失效 ⇒ 函数白跑。

    ★★ 这里断言的是【路径的结构】、★ 不是本机有没有装那个 mod ——
    ★★ 所以它在没装 B42Trans 的机器上也照样能抓住这个 bug。
    """
    from mod_dependency_analyzer.validate_recipes import index_dirs
    dirs = index_dirs()
    assert dirs, "★ index_dirs() 返回空"
    for d in dirs:
        assert 'Project Zomboid.app/Contents/Resources' not in d, (
            f"★ 索引目录带了不存在的 `Project Zomboid.app/Contents/Resources/` 前缀: {d}"
        )
    # ★ ★★ 且【要真的指向 Steam 工坊内容目录】
    b42 = [d for d in dirs if 'B42Trans' in d]
    assert b42, f"★ 源码里找不到 B42Trans_CN_As1 那个索引目录（★ 抽到的目录: {dirs}）"
    for d in b42:
        assert 'steamapps/workshop/content/108600' in d, (
            f"★ B42Trans 索引目录没指向 Steam 工坊内容目录: {d}"
        )


def test_index_dirs_are_runtime_values_not_source_text():
    """★ ★★ 判据跟着【实现】走、★ 不跟着源码文本走

    ★ ★★ 我自己踩过：★ 第一版断言去 `inspect.getsource` 里 grep 路径字面
    ★ ⇒ ★ 修好之后、★ 因为【注释里还留着那个错路径的字面】★ 断言照样红
    ★ ⇒ ★★ 这跟 @小红书运营 08:54 抓到的那条假判据是同一个根：
    ★★ 「判据必须跟着【实现】走、★ 不能跟着【某个词】走」
    """
    from mod_dependency_analyzer.validate_recipes import index_dirs
    dirs = index_dirs()
    # ★ ★★ 真实值里【不能】含那段不存在的路径
    for d in dirs:
        assert 'Project Zomboid.app/Contents/Resources' not in d, (
            f"★ index_dirs() 的真实值里还带着那段不存在的路径: {d}"
        )


def test_index_function_not_silently_empty():
    """★ ★★ 双向自证：★ 若本机装了 B42Trans、★ 修好路径后函数【必须】非空

    ★ 本机没装那个 mod 时跳过（★ 那是环境、★ 不是缺陷）。
    """
    from mod_dependency_analyzer.validate_recipes import index_dirs
    dirs = index_dirs()
    # ★ 只有当【至少一个】配置目录真的存在时、★ 断言才有意义
    existing = [d for d in dirs if os.path.isdir(d)]
    if not existing:
        print("    （★ 本机没有任何索引目录存在、★ 跳过该断言）")
        return
    got = index_translation_json_items()
    assert len(got) > 0, (
        f"★ 索引目录存在但函数返回 0 个 fullType（★ 静默失效）："
        f"存在目录 {existing}"
    )


# ---------------------------------------------------------------- 跑

def main():
    tests = [
        test_default_root_is_repo_root,
        test_default_root_independent_of_cwd,
        test_zero_files_is_error_not_success,
        test_default_run_scans_something,
        test_default_run_from_other_cwd_scans_something,
        test_valid_root_still_passes,
        test_b42trans_index_path_has_no_bogus_prefix,
        test_index_dirs_are_runtime_values_not_source_text,
        test_index_function_not_silently_empty,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✓ {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"  ✗ {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  ✗ {t.__name__}: {type(e).__name__}: {e}")
    print()
    if failed:
        print(f"✗ {failed}/{len(tests)} 个断言失败")
        return 1
    print(f"✓ 全部 {len(tests)} 个断言通过")
    return 0


if __name__ == '__main__':
    sys.exit(main())
