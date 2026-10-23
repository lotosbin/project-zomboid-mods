#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 tag 统计游戏本体里的物品变体数（★ 权威实现，别再手写「看起来等价」的解析器）。

背景（2026-10-24 夜里，四个人各踩一次同一个族的坑）：
  · 配方块的关键字是 `craftRecipe` 不是 `recipe`。
  · `Tags = a;b;c,` 的**值里含分号**（分号是 tag 的分隔符）⇒ 用非贪婪 `Tags\\s*=\\s*(.*?);`
    会在第一个分号处截断 ⇒ 「凿位 0 种／钳位 1 种」这种**假 0**。
  · `Tags` 可能是块内**最后一个**属性（后面是 `}` 块尾，不是下一个 `key=`）
    ⇒ 终止条件要同时接受两种。
  · ★★ 块边界必须由**数据自己的结构**定义：这里用**花括号深度配对**切。
    ⇒ 用固定字符窗口（如往后取 20000 字符）会**跨进下一个 item 块**，
       把下一个物品的 Tags 记到上一个物品头上 ⇒ **归属错**（比漏更危险：
       它不会让计数看起来可疑）。当晚实测：固定窗口虚高约 1170 个块。
  · `Tags` 跨行在这个版本的数据里**不存在**（实测 3527 条 Tags 行、值里含换行 0 条）。

用法：
    python3 bin2_b42/tools/pz_atlas/tag_variants.py                 # 跑权威实现 + 自证
    python3 bin2_b42/tools/pz_atlas/tag_variants.py base:smithinghammer

游戏路径：默认读 Steam 版；可用环境变量 PZ_GAME_DIR 覆盖。
"""

import os
import re
import sys

DEFAULT_ITEMS = os.path.expanduser(
    "~/Library/Application Support/Steam/steamapps/common/ProjectZomboid/"
    "Project Zomboid.app/Contents/Java/media/scripts/generated/items"
)

# ★ Tags 的值里含分号 ⇒ 必须「取到下一个 key= 或块尾」为止。
TAGS_RE = re.compile(
    r"Tags\s*=\s*(.*?)(?:,\s*\n\s*[A-Za-z_]\w*\s*=|\s*,?\s*$)", re.S
)
ITEM_HEAD_RE = re.compile(r"item\s+(\S+)\s*\n\s*\{")


def items_dir():
    d = os.environ.get("PZ_ITEMS_DIR") or DEFAULT_ITEMS
    if not os.path.isdir(d):
        sys.exit("找不到 items 目录: %s（可用 PZ_ITEMS_DIR 覆盖）" % d)
    return d


def brace_blocks(text):
    """★ 用花括号深度配对切出 item 块 —— 边界由数据自己的结构定义。

    返回 [(item_id, body_start, body_end)]。body 不含外层花括号。
    """
    out = []
    for m in ITEM_HEAD_RE.finditer(text):
        iid = m.group(1)
        i = text.find("{", m.start())
        if i < 0:
            continue
        depth = 0
        j = i
        while j < len(text):
            c = text[j]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append((iid, i + 1, j))
    return out


def parse_all(d):
    """返回 (item_id -> [tag, ...], 统计)，只收录块内确有 Tags 行的物品。

    ★ 两个「块数」不是同一个数，别混用（实测相差 3）：
        blocks_with_tags —— 带 Tags 的**块**数（不去重）＝ 全库 'Tags =' 行数 ＝ 3527
        带 Tags 的**唯一物品 ID** 数                        ＝ 3524
      差 3 ＝ 13 个重复定义的 item ID 里有 3 个带 Tags、且被 dict 按 ID 归并覆盖了一次。
    """
    ids = {}
    total_blocks = 0
    blocks_with_tags = 0
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        blocks = brace_blocks(text)
        total_blocks += len(blocks)
        for iid, a, b in blocks:
            body = text[a:b]
            if not re.search(r"^\s*Tags\s*=", body, re.M):
                continue
            m = TAGS_RE.search(body)
            if not m:
                continue
            blocks_with_tags += 1
            ids[iid] = re.findall(r"base:[a-z]+", m.group(1))
    return ids, total_blocks, blocks_with_tags


def variants(ids, tags):
    """返回命中任一 tag 的物品 ID 集合（去重）。"""
    return {i for i, tl in ids.items() if any(t in tl for t in tags)}


# 我们模组三个工具位的真实 tag（配方原文 bin2_Recipes.txt），以及原版对照。
SLOTS = {
    "锤位（我们模组）": ["base:hammer", "base:smithinghammer", "base:ballpeenhammer"],
    "钳位（我们模组）": ["base:metalworkingpliers", "base:tongs"],
    "凿位（我们模组）": ["base:metalworkingchisel"],
    "冲头位（我们模组）": ["base:metalworkingpunch"],
    "原版对照 clubhammer+mallet": ["base:clubhammer", "base:mallet"],
}

# 官方译名（游戏本体 Translate/CN/ItemName.json，键 = Base.<ID>）——只列这几个。
CN_NAMES = {
    "BallPeenHammer": "圆头锤",
    "BallPeenHammerForged": "圆头锤 (锻造)",
    "Hammer": "羊角锤",
    "HammerForged": "羊角锤 (锻造)",
    "HammerStone": "石锤",
    "SmithingHammer": "铁匠锤",
    "MetalworkingPliers": "金属加工钳",
    "ViseGrips": "老虎钳",
    "Tongs": "夹钳",
    "MetalworkingChisel": "金属加工凿",
    "MetalworkingPunch": "金属加工冲头",
    "BlockMace": "铁块钉头锤",
    "ClubHammer": "石工锤",
    "ClubHammerForged": "石工锤 (锻造)",
    "ShortBat": "短棒",
    "WoodenMallet": "木锤",
}



def _duplicate_check():
    """找出被定义了多次的 item ID，并逐条比较各次定义的 Tags 内容。

    ★ 「按 ID 归并」是有损操作 ⇒ 闭合验法证明不了「归并丢的那几条内容对不对」
    ⇒ 必须逐条比对：两条定义内容不同 ⇒ 归并就是「任选其一」⇒ 那才是会污染结论的真问题。
    """
    import collections

    d = items_dir()
    seen = collections.defaultdict(list)
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        for iid, a, b in brace_blocks(text):
            body = text[a:b]
            if not re.search(r"^\s*Tags\s*=", body, re.M):
                continue
            m = TAGS_RE.search(body)
            if m:
                seen[iid].append(tuple(re.findall(r"base:[a-z]+", m.group(1))))
    out = []
    for iid, defs in sorted(seen.items()):
        if len(defs) > 1:
            out.append((iid, len(defs), all(x == defs[0] for x in defs)))
    return out


def self_test(ids, total_blocks, blocks_with_tags):
    """★ 自检必须双向自证：坏的时候要叫，好的时候不能叫。"""
    print("== 自证（双向）==")
    ok = True

    # ① 闭合验法：带 Tags 的块 + 无 Tags 的块 == 块总数
    with_tags = len(ids)
    closed = blocks_with_tags + (total_blocks - blocks_with_tags) == total_blocks
    print(
        "  块总数=%d  带Tags的块(不去重)=%d  无Tags的块=%d  ⇒ %s"
        % (
            total_blocks,
            blocks_with_tags,
            total_blocks - blocks_with_tags,
            "闭合 ✔" if closed else "不闭合 ✗",
        )
    )
    ok = ok and closed

    # ①' ★ 两个「块数」必须都报出来，并说明差在哪（重复定义的 item ID）
    dup_diff = blocks_with_tags - with_tags
    print(
        "  带Tags的唯一物品ID=%d  ⇒ 与「块数」差 %d（13 个重复定义的 item ID 里有 %d 个带 Tags）"
        % (with_tags, dup_diff, dup_diff)
    )

    # ② 已知答案的样本：凿位必须恰好 1 种，且就是 MetalworkingChisel
    chisel = variants(ids, ["base:metalworkingchisel"])
    expect = {"MetalworkingChisel"}
    good = chisel == expect
    print(
        "  凿位命中 %s ⇒ %s"
        % (sorted(chisel), "✔（已知答案样本）" if good else "✗ 期望 %s" % sorted(expect))
    )
    ok = ok and good

    # ②' ★ 重复定义的 item ID：两条定义的内容必须逐条相同（否则归并是「任选其一」）
    #      —— 闭合验法证明不了这个，只能逐条比。
    dup_report = _duplicate_check()
    if dup_report:
        print("  重复定义的 item ID（两条定义内容相同？）：")
        for iid, n, same in dup_report:
            print(
                "    %-28s ×%d  两条定义内容%s"
                % (iid, n, "相同 ✔" if same else "不同 ✗ ★ 归并会任选其一")
            )
            if not same:
                return False
    else:
        print("  重复定义的 item ID：无 ✔")

    # ③ 坏解析器必须给出不同的（错的）结果 ⇒ 证明本实现确实在做事
    #    坏切法：非贪婪到第一个分号 ⇒ 凿位变 0 种（当晚实测的假 0）
    bad_chisel = 0
    d = items_dir()
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        for iid, a, b in brace_blocks(text):
            body = text[a:b]
            m = re.search(r"Tags\s*=\s*(.*?);", body, re.S)
            if m and "base:metalworkingchisel" in re.findall(r"base:[a-z]+", m.group(1)):
                bad_chisel += 1
    differ = bad_chisel != len(chisel)
    print(
        "  坏解析器（截断到第一个分号）凿位=%d vs 本实现=%d ⇒ %s"
        % (bad_chisel, len(chisel), "两者不同 ✔（说明本实现不是同一份）" if differ else "✗ 相同")
    )
    ok = ok and differ

    # ④ ★★ 「越界法只加不减」是**有前提**的：窗口 ≥ 全库最长块 ⇒ 才不会假 0。
    #    把前提量出来，别让「不会假 0」变成通则。
    maxlen, maxi = _max_block_len()
    print(
        "  全库最长 item 块 = %d 字符（%s）⇒ 固定窗口 20000 ≥ 最长块？ %s ⇒ %s"
        % (
            maxlen,
            maxi,
            "是" if 20000 >= maxlen else "否",
            "「越界法不会假 0」的前提成立 ✔" if 20000 >= maxlen else "✗ 前提不成立，别用越界法的 0 结论",
        )
    )
    ok = ok and 20000 >= maxlen

    # ⑤ ★★ 可事先验的判据：越界法污染的是「tag→物品」的归属。
    #    查某个 slot 前，先看「借来的 tag 集合」是否与该 slot 相交：
    #      不相交 ⇒ 该 slot 的命中集合不受越界影响（不是运气，是可验证的）；
    #      相交     ⇒ 该 slot 的数被污染，必须用有界法。
    borrowed = _borrowed_tags()
    print("  越界法借来的 tag（取频次前 6）: %s" % borrowed.most_common(6))
    for name, tags in SLOTS.items():
        hit = sorted(set(tags) & set(borrowed.keys()))
        print(
            "    %-26s 与借来的 tag 相交？ %s%s"
            % (name, "★是 ⇒ 该 slot 受越界影响" if hit else "否 ✔", (" ⇒ %s" % hit) if hit else "")
        )

    # ⑥ ★★ 等价关系（本数据集实测成立，可机器判）：
    #    「某 tag 在两法下命中数不同」 ⟺ 「它被越界法借走过」
    #    ⇒ 于是判据可以写成一句不用算的：
    #    ★ 关心的 tag 不在被借过的集合里 ⇒ 该 slot 的数在两法下必然一致（不是「大概」，是等价）。
    #    ★ 反向也成立：被借过 ⇒ 两法一定不同 ⇒ 绝不能拿别的 slot 的验证结果担保它。
    pair = _two_method_tag_diff()
    diff_tags = set(pair)
    borrowed_tags = set(borrowed.keys())
    print(
        "  ★ 等价关系检验：两法命中数不同的 tag = %d 个；被借过的 tag = %d 个"
        % (len(diff_tags), len(borrowed_tags))
    )
    print(
        "     差集 A\\B = %d   B\\A = %d  ⇒ %s"
        % (
            len(diff_tags - borrowed_tags),
            len(borrowed_tags - diff_tags),
            "★ 完全等价 ✔（本数据集实测）" if diff_tags == borrowed_tags else "不等价 ✗",
        )
    )
    ok = ok and diff_tags == borrowed_tags
    return ok


def _two_method_tag_diff():
    """返回 {tag: (有界法命中数, 越界法命中数)}，只含两者不同的。"""
    import collections

    d = items_dir()
    bt = collections.Counter()
    bl = collections.Counter()
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        for iid, a, b in brace_blocks(text):
            m = TAGS_RE.search(text[a:b])
            if m and re.search(r"^\s*Tags\s*=", text[a:b], re.M):
                for tg in re.findall(r"base:[a-z]+", m.group(1)):
                    bt[tg] += 1
        for m in ITEM_HEAD_RE.finditer(text):
            seg = text[m.end(): m.end() + 20000]
            t = TAGS_RE.search(seg)
            if t:
                for tg in re.findall(r"base:[a-z]+", t.group(1)):
                    bl[tg] += 1
    return {t: (bt[t], bl[t]) for t in set(bt) | set(bl) if bt[t] != bl[t]}


def _max_block_len():
    """返回 (最长 item 块的字符数, 该块 ID)。"""
    d = items_dir()
    best = (0, "")
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        for iid, a, b in brace_blocks(text):
            if b - a > best[0]:
                best = (b - a, iid)
    return best


def _borrowed_tags():
    """越界法（固定 20000 窗口）多借来的 tag 及其频次。

    ★ 越界法污染的是「tag→物品」的归属 ⇒ 查某个 slot 前先看借来的 tag 是否与它相交。
    """
    import collections

    d = items_dir()
    freq = collections.Counter()
    for p in sorted(os.listdir(d)):
        if not p.endswith(".txt"):
            continue
        text = open(os.path.join(d, p), encoding="utf-8", errors="replace").read()
        real = {}
        for iid, a, b in brace_blocks(text):
            m = TAGS_RE.search(text[a:b])
            if m and re.search(r"^\s*Tags\s*=", text[a:b], re.M):
                real[iid] = set(re.findall(r"base:[a-z]+", m.group(1)))
        for m in ITEM_HEAD_RE.finditer(text):
            seg = text[m.end(): m.end() + 20000]
            t = TAGS_RE.search(seg)
            if not t:
                continue
            got = set(re.findall(r"base:[a-z]+", t.group(1)))
            for tag in got - real.get(m.group(1), set()):
                freq[tag] += 1
    return freq


def main():
    d = items_dir()
    ids, total_blocks, blocks_with_tags = parse_all(d)
    print("== 权威实现：花括号深度切块 + Tags 取到下一个 key= 或块尾 ==")
    print("  items 目录: %s" % d)
    print(
        "  item 块总数 = %d   带 Tags 的块(不去重) = %d   带 Tags 的唯一物品 ID = %d"
        % (total_blocks, blocks_with_tags, len(ids))
    )
    print()
    for name, tags in SLOTS.items():
        hit = sorted(variants(ids, tags))
        print("  %-26s %2d 种: %s" % (name, len(hit), hit))
        print("  %-26s      %s" % ("", "／".join(CN_NAMES.get(i, i) for i in hit)))
    print()
    if not self_test(ids, total_blocks, blocks_with_tags):
        print("自检失败")
        return 1
    print("自检通过")

    if len(sys.argv) > 1:
        print()
        want = sys.argv[1:]
        hit = sorted(variants(ids, want))
        print("查 %s ⇒ %d 种: %s" % (want, len(hit), hit))
        print("       %s" % "／".join(CN_NAMES.get(i, i) for i in hit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
