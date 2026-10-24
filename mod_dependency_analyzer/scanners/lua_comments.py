# -*- coding: utf-8 -*-
"""
PZ 脚本文件的注释剥除（★ 共用实现、★ 不为同一条规则写第二份）。

★ 为什么需要（★ 起因见 docs/rolling_log.md 第六轮）：
  PZ 的 .txt 脚本里，`/* ... */` 是**块注释**、可以跨行、可以包住整行配方字段。
  引擎自己的脚本加载器（ScriptManager.Load()）会跳过它们，
  但离线解析器若不剥，就会把注释里那一行当成真的配方内容
  ⇒ ★★ 「引擎认得、离线解析器不认」⇒ ★★ 离线结论与引擎行为相反。

★ 为什么要共用一份（★ 纪律：★ 不为同一个引擎规则写第二份实现）：
  仓库里有两个 B42 配方解析器（validate_recipes.parse_b42_recipe 与
  scanners/recipe_scanner_b42.parse_b42），★ 它们都要剥注释 ⇒ ★★ 剥法必须一致，
  否则同一个文件在两处会得到不同的输入表。

★ 剥什么：
  · `/* ... */` 块注释（★ 可跨行、★ 嵌套不保证、★ PZ 自己也不嵌套）
  · `//` 行注释（★ 只到行尾）
★ ★ 顺序很关键：★ 先剥块注释、★ 再剥行注释
  —— ★ 否则块注释里出现的 `//` 会把块注释的后半截当成代码留下。

★ 不做什么（★ 边界）：
  · 不解析字符串字面量（★ PZ 脚本里配方字段没有带 `/*` 的字符串常量；
    ★ 真要严格，★ 得先做词法扫描、★ 那属于另一件事、★ 不在这里混进来）
"""

import re

# ★ ★★ 块注释：★ 非贪婪匹配到第一个 `*/`（★ PZ 不支持嵌套块注释）
RE_BLOCK_COMMENT = re.compile(r'/\*.*?\*/', re.DOTALL)

# ★ ★★ 行注释：★ `//` 到行尾（★ ★ 注意要先剥块注释、★ 否则块注释里的 // 会截断它）
RE_LINE_COMMENT = re.compile(r'//[^\n]*')


def strip_lua_comments(text: str) -> str:
    """剥掉 PZ 脚本里的 `/* */` 块注释与 `//` 行注释。

    ★ 剥块注释时把内容替换成【同样数量的换行】——
      这样行号不变、★ 报错时还能指回原文的行。
    ★ ★★ 这是刻意的：★ 直接删掉会让后面的行号全错位、★ 报错就指不到位了。
    """
    if not text:
        return text

    # ★ ① 块注释：★ 保留换行、★ 丢掉其余字符
    def _blank_block(m):
        return '\n' * m.group(0).count('\n')

    out = RE_BLOCK_COMMENT.sub(_blank_block, text)

    # ★ ② 行注释：★ 保留换行
    def _blank_line(m):
        return '\n' * m.group(0).count('\n')

    out = RE_LINE_COMMENT.sub(_blank_line, out)
    return out
