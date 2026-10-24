#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配方解析器的注释处理自测。

★ 为什么有这个测试（★ 起因见 docs/rolling_log.md 第六轮）：
  2026-10-24 的 76f0637 在 bin2_Recipes.txt 里加了一段 /* */ 块注释，
  里面引用了旧写法 `item 1 [Base.Pot;...] mode:keep flags[IsEmpty]`。
  引擎自己的 ScriptManager.Load() 正确跳过了它（探针读到的是新写法），
  但两个离线解析器都不剥块注释 ⇒
    · validate_recipes.parse_b42_recipe 把注释里的 `...` 当成一个输入物品
      ⇒ 报「INPUT '...' 不在 PZ 物品表中」（★ 假阳性）
    · recipe_scanner_b42._parse_input_line 同理（★ 潜伏的同型缺陷：
      它只因为本例那行不以 flags[] 结尾才没暴露）
  ⇒ ★★ 一个「引擎认得、离线解析器不认」的差异，★ 而离线解析器被文档引用为证据。

★ 本测试的定位：★ 它是「能被证伪的检查」——★ 改坏解析器它必须叫。

用法（★ 在仓库根跑）：
    python3 -m mod_dependency_analyzer.tests.test_comment_parsing
或：
    python3 mod_dependency_analyzer/tests/test_comment_parsing.py
退出码 0 = 全过；非 0 = 有断言失败。
"""
import os
import sys

# ★ 让本文件既能 `python3 -m ...` 也能直接跑
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, '..', '..'))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from mod_dependency_analyzer.scanners.recipe_scanner_b42 import parse_b42  # noqa: E402
from mod_dependency_analyzer.validate_recipes import parse_b42_recipe  # noqa: E402


# ★ ★★ 这段配方同时覆盖两种形状的注释行：
#   · 注释里的 item 行【不以 flags[] 结尾】⇒ 只触发 validate_recipes 的假阳性
#   · 注释里的 item 行【以 flags[] 结尾】  ⇒ 只触发 recipe_scanner_b42 的假阳性
#   ⇒ ★★ 两个解析器各踩一次自己的雷
_SNIPPET = """module Base
craftRecipe TestRecipe
{
    time = 100,
    timedAction = MixingBowl,
    Tags = AnySurfaceCraft;Cooking,
    category = Cooking,
    inputs
    {
        /* 旧写法:
           item 1 [Base.Pot;...] mode:keep flags[IsEmpty],
        */
        /* 更早的写法:
           item 1 [Base.Pot] mode:keep flags[IsEmpty],
        */
        item 1 [Base.Pot] mode:keep flags[ItemCount],
    }
    outputs
    {
        item 1 Base.Cheese,
    }
}
"""


def _validate_recipes_inputs():
    """validate_recipes.parse_b42_recipe：★ 剥注释后只应看到【真实】那一行输入"""
    start = _SNIPPET.index('craftRecipe TestRecipe')
    body = _SNIPPET[start:]
    info = parse_b42_recipe(body)
    items = [i['item'] for i in info['inputs'] if i.get('item')]
    return items


def _scanner_inputs():
    """recipe_scanner_b42.parse_b42：★ 同上"""
    recipes = parse_b42(_SNIPPET)
    if not recipes:
        return None
    return [getattr(i, 'item', None) for i in (recipes[0].inputs or [])]


def _check(name, got, want):
    if got != want:
        print(f"  ✗ {name}")
        print(f"      期望: {want}")
        print(f"      实得: {got}")
        return False
    print(f"  ✓ {name}")
    return True


def main():
    ok = True

    # ★ ① validate_recipes：注释里的 `...` 与 `Base.Pot` 都不该被算成输入
    got = _validate_recipes_inputs()
    ok &= _check(
        "validate_recipes.parse_b42_recipe：块注释里的 item 行不算输入",
        got, ['Base.Pot'],
    )

    # ★ ② recipe_scanner_b42：同上
    got = _scanner_inputs()
    ok &= _check(
        "recipe_scanner_b42.parse_b42：块注释里的 item 行不算输入",
        got, ['Base.Pot'],
    )

    # ★ ③ 反向的负测（★ ★ 「双向自证」：★ 好的时候也要叫、★ 不能只会抓坏）
    #    ★ 若解析器改成「什么都不剥」★ 上两条会立刻失败 ⇒ ★ 它们不是恒真
    #    ★ 这里再验一次：★ 真正的行没被误删
    ok &= _check(
        "★ 真实的那一行还在（★ 防止『剥过头』把真行也吃掉）",
        'Base.Pot' in (_validate_recipes_inputs() or []), True,
    )

    # ★ ④ 更一般的一条：★ 块注释里出现 outputs 行时也不该被算成产出
    snip2 = _SNIPPET.replace(
        "        item 1 Base.Cheese,",
        "        /* item 99 Base.NotARealItem, */\n        item 1 Base.Cheese,",
    )
    start = snip2.index('craftRecipe TestRecipe')
    info = parse_b42_recipe(snip2[start:])
    outs = [o['item'] for o in info['outputs']]
    ok &= _check(
        "validate_recipes.parse_b42_recipe：块注释里的 outputs 行不算产出",
        outs, ['Base.Cheese'],
    )

    print()
    ok &= _check_count_bug()

    print()
    if ok:
        print("✓ 全部通过（块注释不再被当成配方内容）")
        return 0
    print("✗ 有断言失败")
    return 1


def _check_count_bug():
    """★ 「发现 N 个错误」里的 N 必须等于【真错误条数】、★ 不能把文件抬头也算进去。

    ★ 起因：★ 改前 all_errors 里存的是 `[文件头] + 错误` ⇒ N 虚高 1（每个出错文件多算 1），
    ★ 而正文只印真错误 ⇒ ★★ 读者会以为漏印了（★ ★ 这正是「报数连口径一起报」那条纪律）。
    """
    import tempfile
    from mod_dependency_analyzer.validate_recipes import validate_recipe_file

    tmp = os.path.join(tempfile.mkdtemp(), '_count_probe.txt')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(
            'module Base\n'
            'craftRecipe BadOne\n'
            '{\n'
            '    time = 10,\n'
            '    Tags = AnySurfaceCraft,\n'
            '    inputs\n'
            '    {\n'
            '        item 1 [Base.NotRealA],\n'
            '    }\n'
            '    outputs\n'
            '    {\n'
            '        item 1 Base.NotRealB,\n'
            '    }\n'
            '}\n'
        )

    errs = validate_recipe_file(tmp, set())
    # ★ validate_recipe_file 返回的必须就是【真错误】、★ 抬头不混在里面
    ok = _check(
        "validate_recipe_file 返回的是真错误条数（★ 抬头不混在里面）",
        len(errs), 2,
    )
    ok &= _check(
        "★ 两条真错误都在（★ 不是靠数量凑的）",
        sorted(e.strip() for e in errs),
        sorted([
            "[Recipe 'BadOne'] INPUT 'Base.NotRealA' 不在 PZ 物品表中",
            "[Recipe 'BadOne'] OUTPUT 'Base.NotRealB' 不在 PZ 物品表中",
        ]),
    )
    return ok


if __name__ == '__main__':
    sys.exit(main())
