#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 bin2_ZVirusVaccine_SuBuffPotion 的配方表（发布前自检，不依赖游戏本体）。

校验项：
  1. 括号配平、每条 craftRecipe 的必填字段（time/category/Tags/timedAction/inputs/outputs）
  2. 配方 id 不重复
  3. 输入物品能解析：上游 LabItems.* / 上游 SuBuffPotion 物品 / vanilla 药片类
  4. 输出物品全部是「药剂buff」已有的药剂（本模组不新增物品）
  5. 输入流体全部是上游 LabFluids.txt 里存在的液体
  6. Tags 是上游 registries.lua 里注册过的工位标签
  7. 中英文翻译覆盖全部配方名与 Tooltip 键
  8. 本模组只声明配方，不声明物品（避免与上游物品 id 冲突）

用法：python3 tools/verify_recipes.py
退出码 0 = 全部通过；1 = 有失败项。
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "Contents", "mods", "bin2_ZVirusVaccine_SuBuffPotion", "42")
RECIPE_FILE = os.path.join(MOD_DIR, "media", "scripts", "recipes_SuBuffPotionLab.txt")
TRANS = os.path.join(MOD_DIR, "media", "lua", "shared", "Translate")

WORKSHOP = os.path.expanduser(
    "~/Library/Application Support/Steam/steamapps/workshop/content/108600"
)
ZVIRUS = os.path.join(WORKSHOP, "3615135168", "mods", "ZVirusVaccine42BETA")
SUBUFF = os.path.join(WORKSHOP, "3648911095", "mods", "SuBuffPotion")
# 游戏本体脚本（用于 vanilla 物品 id 白名单）
GAME_SCRIPTS = os.path.expanduser(
    "~/Library/Application Support/Steam/steamapps/common/ProjectZomboid"
    "/Project Zomboid.app/Contents/Java/media/scripts"
)

REQUIRED_FIELDS = ["time", "category", "Tags", "timedAction", "inputs", "outputs"]

failures = []
notes = []


def fail(msg):
    failures.append(msg)
    print("  FAIL  %s" % msg)


def ok(msg):
    print("  ok    %s" % msg)


def note(msg):
    notes.append(msg)
    print("  note  %s" % msg)


def read(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def find_version_dir(mod_root, wanted):
    """在 mod 根下找出含 media/scripts 的版本目录（42.20 / 42 / common）。"""
    cands = []
    for name in (wanted, "42", "common", "42.20", "42.14"):
        p = os.path.join(mod_root, name)
        if os.path.isdir(p) and os.path.exists(os.path.join(p, "media", "scripts")):
            cands.append(p)
    return cands


def find_file(mod_root, filename):
    """在 mod 根下按文件名递归查找（上游把脚本放在 42.20/ 或 common/ 下，位置不固定）。"""
    for root, _dirs, files in os.walk(mod_root):
        if filename in files:
            return os.path.join(root, filename)
    return None


def vanilla_name(ref):
    """把 Base.Pills 这类写法归一成 Pills，便于和裸名集合比对。"""
    return ref.split(".", 1)[1] if ref.startswith("Base.") else ref


def find_recipe_files(mod_root):
    """找出 mod 根下 media/scripts 里名字含 recipe 的脚本文件。"""
    out = []
    for root, _dirs, files in os.walk(mod_root):
        if os.path.basename(root) != "scripts":
            continue
        for name in files:
            if "recipe" in name.lower() and name.lower().endswith(".txt"):
                out.append(os.path.join(root, name))
    return out


def extract_item_refs(text):
    """取出所有 item N [...] 里的物品引用；支持 [A;B] 这种一行多个的写法。"""
    refs = []
    for group in re.findall(r"item\s+\d+\s+\[([^\]]+)\]", text):
        for one in re.split(r"[;,]", group):
            one = one.strip()
            if one:
                refs.append(one)
    return refs


def parse_script_items(text):
    """返回脚本里定义的所有 (module, itemName)。"""
    out = set()
    module = None
    for line in text.splitlines():
        m = re.match(r"\s*module\s+(\w+)\s*\{", line)
        if m:
            module = m.group(1)
            continue
        m = re.match(r"\s*item\s+([\w]+)\s*\{", line)
        if m and module:
            out.add((module, m.group(1)))
    return out


def parse_script_fluids(text):
    """返回脚本里定义的液体名。"""
    return set(re.findall(r"\n\s*fluid\s+(\w+)\s*\{", text))


def extract_blocks(text, keyword):
    """按关键字抽出配平的 {...} 块，返回 [(name, body)]。"""
    out = []
    pattern = re.compile(r"\b%s\s+([\w]+)\s*\{" % keyword)
    for m in pattern.finditer(text):
        depth = 1
        i = m.end()
        while i < len(text) and depth > 0:
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            i += 1
        if depth != 0:
            raise ValueError("块未闭合: %s %s" % (keyword, m.group(1)))
        out.append((m.group(1), text[m.end() : i - 1]))
    return out


def main():
    print("== 校验目标 ==")
    print(RECIPE_FILE)
    text = read(RECIPE_FILE)
    if not text:
        print("找不到配方文件")
        return 1

    # 1) 括号配平
    if text.count("{") != text.count("}"):
        fail("花括号不配平: { = %d, } = %d" % (text.count("{"), text.count("}")))
    else:
        ok("花括号配平 (%d 对)" % text.count("{"))

    # 2) 本模组只声明配方，不声明物品
    declared_items = parse_script_items(text)
    if declared_items:
        fail("本模组不应声明物品: %s" % sorted(declared_items))
    else:
        ok("本模组只声明配方，未声明任何物品")

    # 3) 上游物品 / 流体 / 工位标签
    lab_items = set()
    lab_fluids = set()
    lab_tags = set()
    vanilla_pool = set()

    lab_items_file = find_file(ZVIRUS, "LabItems.txt")
    lab_fluids_file = find_file(ZVIRUS, "LabFluids.txt")
    regs_file = find_file(ZVIRUS, "registries.lua")
    if lab_items_file:
        lab_items |= parse_script_items(read(lab_items_file))
    if lab_fluids_file:
        lab_fluids |= parse_script_fluids(read(lab_fluids_file))
    if regs_file:
        lab_tags |= set(re.findall(r'ItemTag\.register\("([^"]+)"\)', read(regs_file)))
    if not lab_items:
        note("读不到上游 ZVirusVaccine 的 LabItems（工坊内容不在本机），跳过 LabItems 解析检查")
    if not lab_tags:
        note("读不到上游 registries.lua，跳过工位标签检查")

    su_items = set()
    su_items_file = find_file(SUBUFF, "SuBuffPotionItems.txt")
    su_recipe_file = find_file(SUBUFF, "SuBuffPotionCraftRecipe.txt")
    if su_items_file:
        su_items |= parse_script_items(read(su_items_file))
    if su_recipe_file:
        su_items |= parse_script_items(read(su_recipe_file))

    # vanilla 物品池：游戏本体 items/*.txt 里定义的物品名（最权威）+ 上游模组配方引用
    for mod_root in (ZVIRUS, SUBUFF):
        for path in find_recipe_files(mod_root):
            text_r = read(path)
            for ref in extract_item_refs(text_r):
                vanilla_pool.add(vanilla_name(ref))
    # 游戏本体脚本：解析 generated/items/*.txt 里的 item <name> 行
    game_items_dir = os.path.join(GAME_SCRIPTS, "generated", "items")
    if os.path.isdir(game_items_dir):
        for fname in os.listdir(game_items_dir):
            if not fname.endswith(".txt"):
                continue
            for line in open(os.path.join(game_items_dir, fname), encoding="utf-8", errors="replace"):
                m = re.match(r"\s+item\s+(\w+)\s*$", line)
                if m:
                    vanilla_pool.add(m.group(1))
    if not vanilla_pool:
        note("读不到上游配方文件，跳过 vanilla 物品 id 检查")

    # 4) 逐条配方检查
    recipes = extract_blocks(text, "craftRecipe")
    print("\n== 配方 %d 条 ==" % len(recipes))
    ids = [r[0] for r in recipes]
    if len(ids) != len(set(ids)):
        fail("配方 id 重复: %s" % sorted({i for i in ids if ids.count(i) > 1}))
    else:
        ok("配方 id 无重复")

    for rid, body in recipes:
        problems = []
        for field in REQUIRED_FIELDS:
            if not re.search(r"(?m)^\s*%s\b" % field, body):
                problems.append("缺字段 %s" % field)
        tm = re.search(r"(?m)^\s*time\s*=\s*(\d+)", body)
        if not tm:
            problems.append("time 不是数字")
        elif int(tm.group(1)) <= 0:
            problems.append("time <= 0")

        # 输入物品
        for ref in extract_item_refs(body):
            if ref.startswith("LabItems."):
                name = ref.split(".", 1)[1]
                if lab_items and ("LabItems", name) not in lab_items:
                    problems.append("上游没有这个 LabItems: %s" % name)
            elif ref.startswith("Base."):
                name = ref.split(".", 1)[1]
                if name.startswith("Su"):
                    if su_items and ("Base", name) not in su_items:
                        problems.append("上游没有这个药剂物品: %s" % name)
                elif vanilla_pool and name not in vanilla_pool:
                    problems.append("vanilla 物品未在上游配方里出现过（可能不是 B42 有效 id）: %s" % name)
            else:
                if vanilla_pool and ref not in vanilla_pool:
                    problems.append("vanilla 物品未在上游配方里出现过（可能不是 B42 有效 id）: %s" % ref)

        # 输出物品：必须都是「药剂buff」原有物品
        for ref in re.findall(r"outputs\s*\{(.*?)\n\s*\}", body, re.S):
            for out in re.findall(r"item\s+\d+\s+([\w.]+)", ref):
                mod, name = (out.split(".", 1) + [""])[:2]
                if mod != "Base":
                    problems.append("输出不是 Base.<物品>: %s" % out)
                elif su_items and ("Base", name) not in su_items:
                    problems.append("输出的药剂在上游不存在: %s" % out)

        # 流体
        for fluid in re.findall(r"-fluid\s+([\w.]+)\s*\[([\w]+)\]", body):
            name = fluid[1]
            if lab_fluids and name not in lab_fluids:
                problems.append("上游没有这个液体: %s" % name)

        # 工位标签
        for tag in re.findall(r"Tags\s*=\s*([^,]+),", body):
            tag = tag.strip()
            if lab_tags and tag not in lab_tags:
                problems.append("上游没注册这个工位标签: %s" % tag)

        if problems:
            fail("%s -> %s" % (rid, "; ".join(problems)))
        else:
            print("  ok    %s" % rid)

    # 5) 翻译覆盖
    print("\n== 翻译覆盖 ==")
    for lang in ("CN", "EN"):
        rp = os.path.join(TRANS, lang, "Recipes.json")
        tp = os.path.join(TRANS, lang, "Tooltip.json")
        if not (os.path.exists(rp) and os.path.exists(tp)):
            fail("%s 翻译文件缺失" % lang)
            continue
        recipes_json = json.loads(read(rp))
        tooltip_json = json.loads(read(tp))
        missing_r = [i for i in ids if i not in recipes_json]
        missing_t = [i for i in ids if ("Tooltip_" + i) not in tooltip_json]
        if missing_r:
            fail("%s Recipes.json 缺: %s" % (lang, missing_r))
        if missing_t:
            fail("%s Tooltip.json 缺: %s" % (lang, missing_t))
        if not missing_r and not missing_t:
            ok("%s 翻译覆盖全部 %d 条配方" % (lang, len(ids)))

    # 6) workshop.txt 基础校验
    print("\n== workshop.txt ==")
    wtxt = read(os.path.join(ROOT, "workshop.txt"))
    desc = "".join(
        line[len("description=") :] for line in wtxt.splitlines() if line.startswith("description=")
    )
    desc_bytes = len("\n".join(l[len("description=") :] for l in wtxt.splitlines() if l.startswith("description=")).encode("utf-8"))
    if desc_bytes > 8000:
        fail("简介超过 8000 字节: %d" % desc_bytes)
    else:
        ok("简介 %d 字节（上限 8000）" % desc_bytes)
    for key in ("version=", "title=", "tags=", "visibility="):
        if key not in wtxt:
            fail("workshop.txt 缺字段 %s" % key)
    if not re.search(r"(?m)^tags=.*;.*", wtxt):
        fail("tags 至少要有一个分号分隔的标签")
    else:
        ok("关键字段齐全，tags 格式正确")

    print("\n== 结果 ==")
    if failures:
        print("失败 %d 项" % len(failures))
        return 1
    print("全部通过（%d 条配方）" % len(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
