#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ★ 2026-12-08（主模组线）：这是**征集建议篇（第二轮）的「下次发用」稿源**，
#   不是 2026-10-13 已发布那篇的留档。
#   已发布那篇 = noteId `6acd9b52000000001a032155`（2026-10-13 10:45 由 @human 手动发），
#   它的留档由 `make_note_ask.py` 原样保持 —— **原样重发＝重复内容**，所以这一版换了角度：
#     · 开场不是「你们想要什么」，而是先交作业：上一轮评论区提的「纸做护甲」已进 1.7.3
#     · 卡 2 从「五配方＋制盐」换成「造纸 / 纸做护甲 / 拆枕头取海绵 / 1.7.4 那两件」
#     · 标题、正文、四张卡全部重写
# **★ 输出目录是 `笔记素材-征集建议-1_7_4/`，与留档目录 `笔记素材-征集建议/` 分开** ——
#   跑这个生成器**不会**覆写已发布那篇的留档（也因此不需要 guard_archive，
#   与 `make_note_5recipes_1_7_4.py` / `make_note_paper_1_7_4.py` 同一形态）。
"""
生成小红书笔记素材：4 张图文卡（用游戏原生图标）+ 文案。

每一条都可复核，来源写进「事实来源」：
  · 「评论区提的纸做护甲」  -> docs/xhs/需求分析-2026-10-19.md（评论 id 6acf63ad000000000702761c）
  · 三条配方本体/材料/产出/耗时
        -> bin2_b42/Contents/mods/bin2_extension/42.19.0/media/scripts/recipes/bin2_Recipes.txt
  · 1.7.4 修奶酪、造纸水量 1.0→0.5
        -> bin2_b42/Changelog.txt（[ 10/24/2026 ] 版本 1.7.4 段）
  · 药剂桥接 17 种
        -> bin2_ZVirusVaccine_extension/Contents/mods/bin2_ZVirusVaccine_SuBuffPotion/42/{mod.info,media/scripts/*.txt}
  · 已上线（1.7.4 全量）
        -> appworkshop_108600.acf 的 timeupdated=1796289024（2026-12-03 09:10:24 UTC）
  · 图标 -> docs/xhs/游戏图标素材/（manifest 只登记了 58 个 sprite，图片文件另有更多）

用法：python3 make_note_ask_1_7_4.py [输出目录]   默认 docs/xhs/笔记素材-征集建议-1_7_4
"""
import os
import re
import sys

from make_note_lib import (  # noqa: E402  共用画卡工具
    font, wrap, icon, paste_icon, new_card, footer, draw_row, mod_version_dir,
)
import make_note_lib as mn  # noqa: E402  ★ 取输出目录用（★ 别把 --force-archive 当路径）

HERE = os.path.dirname(os.path.abspath(__file__))
# ★★ 版本目录**不写死**（★ 10-24 纪律八）：★ 用引擎的选目录规则算、★ 与游戏加载的一致。
MOD_INFO = os.path.join(HERE, "..", "..", "bin2_b42", "Contents", "mods",
                        "bin2_extension", mod_version_dir(), "mod.info")
RECIPE_PATH = "bin2_b42/Contents/mods/bin2_extension/%s" % mod_version_dir()
BRIDGE_DIR = "bin2_ZVirusVaccine_extension/Contents/mods/bin2_ZVirusVaccine_SuBuffPotion/42"


def mod_version():
    """卡片上的版本号从模组 mod.info 现读，别手写（手写迟早和仓库对不上）。"""
    try:
        with open(MOD_INFO, encoding="utf-8") as f:
            m = re.search(r"^modversion=(.+)$", f.read(), re.M)
        return m.group(1).strip() if m else "?"
    except OSError:
        return "?"


VERSION = mod_version()

W, H = 1080, 1440
BG = (18, 20, 24)
CARD = (30, 34, 41)
FG = (238, 240, 244)
DIM = (150, 158, 170)
ACCENT = (255, 92, 92)
ACCENT2 = (255, 190, 80)
GOOD = (110, 210, 150)

OUT_DEFAULT = os.path.join(HERE, "笔记素材-征集建议-1_7_4")

# 平台标题上限 20 字（不含空格）——数一遍再改：上次提的做了，再征一次 = 11 字
NOTE_TITLE = "上次提的做了，再征一次"

NOTE_BODY = """上一轮征集（10 月 13 日那条）之后，评论区提的「纸做护甲」已经加进去了 —— 1.7.3 新增「制作纸胸甲」和「制作纸护臂 (左)」。

纸从哪来：1.7.2 的造纸，1 块木板 + 1 口锅 + 0.5 升水 → 12 张纸。一次造纸正好 12 张，做一件胸甲刚好用完；锅具收 6 种（平底煮锅 / 铜平底煮锅 / 蒸煮锅 / 粗制蒸煮锅 / 水壶 / 铜制水壶）。

同版还顺手补了拆枕头取海绵：1 个枕头 + 1 把剪刀或尖刀 → 2 块海绵，刀剪留着接着用。

再往后是 1.7.4（12 月 3 日上线）：修了奶酪在实机里做不出来的毛病，还把两个第三方模组的 17 种药剂接进了它们的实验室体系 —— 只在自己的脚本里声明配方，不动上游任何一个文件。

所以，再征一次：接下来做什么？

什么样的建议最有用：

· 最好的一句是「原版里本来该能做、但游戏里没有任何路径的东西」
· 说清场景就够：你什么时候卡住、想要的结果长什么样。上面那条「纸做护甲」就是这么来的
· 不用会写代码，也不用知道该怎么做

先说清哪几类我们做不了，省得你白等：

· 改平衡数值（伤害、价格、掉率）
· 把别的模组整包合并进来
· 需要从零画美术的
· 会形成材料循环的：拿 1 块料能无限刷成品

说完之后会发生什么：

1. 每条都会被记下来（原文 + 出处），汇总成一张清单，交到做模组的人手里
2. 逐条过：能做的排进计划；不能做的，写明是哪条门槛挡住的
3. 被拒绝的也留痕 —— 下次有人再提，能直接看到理由

不承诺「一定做」，也不承诺在评论区逐条回复；但每条都会进清单，给出「做 / 不做 + 理由」。

评论区直接说。没有选项，也不用懂代码。

模组在工坊搜「bin2's B42 mods」（条目号 3628652563）。

#僵尸毁灭工程 #僵毁 #projectzomboid #僵毁mod #B42 #生存游戏 #单机游戏 #游戏模组"""

FILES = ["1-再问一次.png", "2-做过什么.png", "3-怎么提.png", "4-会怎么处理.png"]


# ── 卡 1：上次提的，加进去了；再征一次 ───────────────────────────
def card1(out):
    img, d = new_card()
    d.text((72, 104), "僵尸毁灭工程 Build 42 · 中文模组", font=font(36), fill=ACCENT2)

    y = 196
    for line in ["上次提的", "已经加进去了"]:
        d.text((72, y), line, font=font(80, True), fill=FG)
        y += 104

    y += 30
    for line, f, c in [
        ("上一轮征集是 10 月 13 日。", 38, (206, 212, 222)),
        ("评论区提的「纸做护甲」，", 38, (206, 212, 222)),
        ("1.7.3 里已经加好了。", 46, FG),
    ]:
        d.text((72, y), line, font=font(f, f >= 46), fill=c)
        y += 62

    y += 52
    d.rounded_rectangle([(56, y), (W - 56, y + 300)], radius=26, fill=(33, 40, 34))
    d.text((92, y + 34), "所以再征一次", font=font(30), fill=DIM)
    d.text((92, y + 78), "评论区直接说", font=font(64, True), fill=FG)
    for i, line in enumerate(["没有选项，也不用懂代码；",
                              "你说什么，我们就看什么。"]):
        d.text((92, y + 176 + i * 46), line, font=font(34), fill=GOOD)

    y += 348
    for line in ["我们只做「原版缺的那一块」，",
                 "不把别的模组的功能整包合并进来。"]:
        d.text((72, y), line, font=font(38), fill=FG)
        y += 58

    d.text((72, y + 20), "模组在工坊搜 bin2's B42 mods", font=font(30), fill=DIM)

    footer(d, "第二次征求建议，不是发布新功能")
    img.save(os.path.join(out, FILES[0]))


# ── 卡 2：我们最近做过什么（只放已上线的）────────────────────────
def card2(out):
    img, d = new_card()
    d.text((72, 92), "先说我们做过什么", font=font(36), fill=ACCENT2)
    d.text((72, 152), "这一轮交的作业", font=font(66, True), fill=FG)

    # ① 纸做护甲 1.7.3
    y = 264
    h = 320
    d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=24, fill=CARD)
    d.text((92, y + 26), "①  纸做护甲", font=font(44, True), fill=FG)
    d.text((W - 92 - d.textlength("1.7.3", font=font(30)), y + 38), "1.7.3", font=font(30), fill=DIM)
    draw_row(img, d, y + 104, [("Item_Paper", 12, "纸张"),
                               ("Item_DuctTape", 4, "管道胶带")], font(23), slot=150)
    d.text((470, y + 116), "→", font=font(40), fill=DIM)
    paste_icon(img, "Item_MagazineArmour_Chest", (552, y + 100), 62)
    d.text((620, y + 92), "杂志胸甲", font=font(32, True), fill=GOOD)
    d.text((620, y + 134), "（原版那件）", font=font(24), fill=DIM)

    d.text((92, y + 206), "12 张纸 + 4 卷管道胶带 → 杂志胸甲", font=font(30), fill=GOOD)
    d.text((92, y + 250), "护臂 (左) 是 4 张纸 + 2 卷胶带；评论区提的那条，两件都做了",
           font=font(27), fill=DIM)

    # ② 造纸 1.7.2
    y += h + 22
    h = 214
    d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=24, fill=CARD)
    d.text((92, y + 26), "②  造纸（纸的来路）", font=font(44, True), fill=FG)
    d.text((W - 92 - d.textlength("1.7.2", font=font(30)), y + 38), "1.7.2", font=font(30), fill=DIM)
    draw_row(img, d, y + 104, [("Item_Paper", 12, "纸张")], font(23), slot=150)
    d.text((300, y + 84), "1 木板 + 1 锅 + 0.5 升水 → 12 张纸", font=font(31), fill=GOOD)
    d.text((300, y + 132), "6 种锅都能用；一次造纸刚好够一件胸甲", font=font(27), fill=DIM)

    # ③ 拆枕头取海绵 1.7.3
    y += h + 22
    h = 206
    d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=24, fill=CARD)
    d.text((92, y + 26), "③  拆枕头取海绵", font=font(44, True), fill=FG)
    d.text((W - 92 - d.textlength("1.7.3", font=font(30)), y + 38), "1.7.3", font=font(30), fill=DIM)
    draw_row(img, d, y + 100, [("Item_Pillow", 1, "枕头"),
                               ("Item_Scissors", 1, "剪刀/尖刀")], font(22), slot=150)
    d.text((430, y + 112), "→", font=font(40), fill=DIM)
    paste_icon(img, "Item_Sponge", (512, y + 96), 60)
    d.text((580, y + 86), "×2 海绵", font=font(32, True), fill=GOOD)
    d.text((580, y + 130), "刀剪留着，会磨损", font=font(26), fill=DIM)

    # ④ 1.7.4
    y += h + 22
    h = 232
    d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=24, fill=CARD)
    d.text((92, y + 24), "④  1.7.4（12 月 3 日上线）", font=font(38, True), fill=FG)
    yy = y + 86
    for line in wrap(d, "修了奶酪在实机里做不出来的毛病（奶被绑到了醋瓶上）；"
                        "还把两个第三方模组的 17 种药剂接进了它们的实验室体系 —— "
                        "只在自己的脚本里声明配方，不动上游任何一个文件。", font(28), W - 200):
        d.text((92, yy), line, font=font(28), fill=(200, 206, 216))
        yy += 40

    footer(d, "都已上线：工坊搜 bin2's B42 mods（条目号 3628652563）")
    img.save(os.path.join(out, FILES[1]))


# ── 卡 3：什么样的建议最有用 + 做不了的四类 ──────────────────────
def card3(out):
    img, d = new_card()
    d.text((72, 92), "怎么提，我们才用得上", font=font(36), fill=ACCENT2)
    d.text((72, 152), "什么样的建议最有用", font=font(62, True), fill=FG)

    y = 280
    d.rounded_rectangle([(56, y), (W - 56, y + 236)], radius=24, fill=(33, 40, 34))
    d.text((92, y + 28), "最好的一句是", font=font(30), fill=DIM)
    yy = y + 76
    for line in wrap(d, "「原版里本来该能做、但游戏里没有任何路径的东西」",
                     font(42, True), W - 190):
        d.text((92, yy), line, font=font(42, True), fill=FG)
        yy += 56

    y = 540
    for title, body in [
        ("说清场景就够", "你什么时候卡住、想要的结果长什么样。"),
        ("举个真例子", "「纸做护甲」就是这么来的 —— 这次已经把它做进去了。"),
        ("不用懂代码", "也不用知道该怎么实现，那是我们的事。"),
    ]:
        d.ellipse([(78, y + 12), (98, y + 32)], fill=ACCENT2)
        d.text((126, y), title, font=font(38, True), fill=FG)
        yy = y + 56
        for line in wrap(d, body, font(31), W - 210):
            d.text((126, yy), line, font=font(31), fill=DIM)
            yy += 42
        y = yy + 16

    y += 10
    d.text((72, y), "先说清这几类我们做不了，省得你白等：", font=font(33, True), fill=ACCENT)
    y += 54
    for line in ["改平衡数值（伤害 / 价格 / 掉率）",
                 "把别的模组整包合并 · 需要从零画美术",
                 "会形成材料循环的：拿 1 块料能无限刷成品"]:
        d.text((72, y), line, font=font(30), fill=(200, 206, 216))
        y += 44

    footer(d, "这几类是按模组侧给的判据写的，不是随口推的")
    img.save(os.path.join(out, FILES[2]))


# ── 卡 4：说完之后会发生什么 ─────────────────────────────────────
def card4(out):
    img, d = new_card()
    d.text((72, 92), "不是喊完就散", font=font(36), fill=ACCENT2)
    d.text((72, 152), "说完之后会发生什么", font=font(62, True), fill=FG)

    y = 296
    items = [
        ("每条都记下来", "原文 + 出处（哪条笔记、哪一楼），汇总成一张清单，交到做模组的人手里。"),
        ("逐条过", "能做的排进计划；不能做的，写明是哪条门槛挡住的。"),
        ("被拒绝也留痕", "下次有人再提同一件事，能直接看到理由，不用重新问一遍。"),
    ]
    for i, (title, body) in enumerate(items, 1):
        d.rounded_rectangle([(56, y), (W - 56, y + 196)], radius=22, fill=CARD)
        d.text((92, y + 30), "%d" % i, font=font(56, True), fill=ACCENT2)
        d.text((156, y + 34), title, font=font(42, True), fill=FG)
        yy = y + 100
        for line in wrap(d, body, font(31), W - 280):
            d.text((156, yy), line, font=font(31), fill=DIM)
            yy += 42
        y += 216

    y += 26
    d.rounded_rectangle([(56, y), (W - 56, y + 210)], radius=26, fill=(33, 40, 34))
    d.text((92, y + 24), "不承诺「一定做」，也不承诺在评论区逐条回复",
           font=font(30), fill=DIM)
    d.text((92, y + 70), "但每条都会进清单、给出「做 / 不做 + 理由」。", font=font(36, True), fill=FG)
    d.text((92, y + 146), "这次也是老规矩：评论区直接说。", font=font(34, True), fill=ACCENT2)

    footer(d, "清理方式与去标识化：只留原文与出处，不留昵称")
    img.save(os.path.join(out, FILES[3]))


def check_icons():
    """自检：卡上引用的 sprite 必须有真实图片文件（★ manifest 只登记了 58 个、
    图标文件另有更多 ⇒ 以**文件在不在**为准，不拿 manifest 当全集）。"""
    used = [
        "Item_Paper", "Item_DuctTape", "Item_MagazineArmour_Chest",
        "Item_MagazineArmour", "Item_Pillow", "Item_Scissors", "Item_Sponge",
    ]
    missing = [s for s in used if icon(s) is None]
    return ["素材里没有 %s 的图片文件" % s for s in missing]


def check_copy():
    """稿子自身的闸门（发布工具那边的判据先在这里跑一遍，省得发布时才炸）。"""
    problems = []
    title = NOTE_TITLE.replace(" ", "")
    if len(title) > 20:
        problems.append("标题 %d 字 > 20（平台会静默拒绝发布）" % len(title))
    if len(NOTE_BODY) > 1000:
        problems.append("正文 %d 字 > 1000（小红书正文上限）" % len(NOTE_BODY))
    # ★ 事实纪律：纸甲只过了引擎解析器、没人在游戏里做过 ⇒ 正文不许出现这些词
    for w in ["实测", "亲测", "我试过", "已经验证"]:
        if w in NOTE_BODY:
            problems.append("正文出现「%s」——纸甲只过了脚本解析器，不许写成验过" % w)
    # ★ 口径：不用「整合包」这个词（与自有工坊页简介打架，见 社区建议/README.md L469 邻段）
    if "整合包" in NOTE_BODY:
        problems.append("正文出现「整合包」——改用「不把别的模组的功能整包合并进来」")
    # ★ 硬约束：不摆选项；但「没有选项」这句是对的，别被下面的判据误伤
    for w in ["还是", "或者你想要", "选项 A"]:
        if w in NOTE_BODY:
            problems.append("正文出现摆选项的字眼「%s」" % w)
    if "没有选项" not in NOTE_BODY:
        problems.append("正文丢了「没有选项」这句（征集话术的硬约束）")
    if "不承诺" not in NOTE_BODY:
        problems.append("正文丢了「不承诺」这句（只承诺能兑现的）")
    return problems


def write_copy(out):
    """写文案.md —— **发布工具（发布笔记.js --docs）必须读它**，缺了整篇发不出去。"""
    with open(os.path.join(out, "文案.md"), "w", encoding="utf-8") as f:
        f.write("# 小红书笔记文案（征求模组建议 · 第二轮）\n\n")
        f.write("> **这是「下次发用」的稿**。已发布那篇（2026-10-13 10:45，"
                "noteId `6acd9b52000000001a032155`）在 `docs/xhs/笔记素材-征集建议/`，"
                "**留档一个字不改**；本篇不是它的复刻 —— 原样重发＝重复内容。\n")
        f.write("> 与那篇的区别：① 开场先交作业（上一轮评论区提的「纸做护甲」已进 1.7.3）；"
                "② 卡 2 换成「造纸 / 纸做护甲 / 海绵 / 1.7.4」；③ 标题与正文全部重写。\n\n")
        f.write("## 标题（%d 字）\n\n%s\n\n" % (len(NOTE_TITLE.replace(" ", "")), NOTE_TITLE))
        f.write("## 正文\n\n%s\n\n" % NOTE_BODY)
        f.write("## 配图（按顺序上传，共 4 张）\n\n")
        for i, n in enumerate(FILES, 1):
            f.write("%d. %s\n" % (i, n))
        f.write("\n## 内容取舍（为什么这么写）\n\n")
        f.write("- **不摆选项**：摆选项会把回答引到我们想到的方向上，征集就白做了"
                "（Thread 47db2704 定）。正文里没有「你想要 A 还是 B」，也没有备选方向清单\n")
        f.write("- **先说自己做过什么**：只放**已上线**的，而且一句一条、不复述配方细节"
                "（细节在各自的笔记里，复述一遍就是重复内容）\n")
        f.write("- **先说清做不了什么**：判据照抄模组侧给的四类，不是自己推的\n")
        f.write("- **承诺只承诺能兑现的**：写「每条都会进清单、给出做/不做 + 理由」，"
                "**不承诺一定做、也不承诺在评论区逐条回复**（三态：能做的 / 不能做的 + 理由 / "
                "被拒绝 + 理由，口径见 `docs/社区建议/README.md`）\n")
        f.write("- **不用「整合包」这个词**：我们自己的工坊页简介里就写着「整合包」，"
                "正文里说「不做整合包」玩家一对照就会问「那你们做的算什么」⇒ "
                "收窄成「不把别的模组的功能整包合并进来」\n")
        f.write("- **和已发布那篇不重复**：标题、开场、卡 2 全换；五配方与制盐的细节留给第一篇/第二篇，"
                "这里一个字都不复述\n")
        f.write("\n## 事实来源（都自己核过）\n\n")
        f.write("- **已发布那篇（不能原样重发）**：noteId `6acd9b52000000001a032155`，"
                "2026-10-13 10:45 由 @human 手动发布，"
                "https://www.xiaohongshu.com/explore/6acd9b52000000001a032155 ；"
                "到 10-25 仍是 20 条评论（连续多日零新增）\n")
        f.write("- **「评论区提的纸做护甲」**：`docs/xhs/需求分析-2026-10-19.md` 记的那条——"
                "评论 id `6acf63ad000000000702761c`（原文「造纸＋传单」）；技术侧 10-19 更正："
                "原版支撑护甲配方的是 `tags[base:magazine]`，`Base.Flier` 只有 "
                "`base:fastread;base:picture` ⇒ **真正缺口是「纸张」**，1.7.3 补的就是纸张那条\n")
        f.write("- **纸甲配方本体**：`%s/media/scripts/recipes/bin2_Recipes.txt` —— "
                "`Bin2MakePaperArmorBody`（`item 12 [Base.SheetPaper2]` + `item 4 [Base.DuctTape]` "
                "→ `Base.Cuirass_Magazine` 杂志胸甲），`Bin2MakePaperArmorForearm`"
                "（`item 4` 纸 + `item 2` 胶带 → `Base.VambraceMagazine_Left` 杂志护臂 (左)）\n" % RECIPE_PATH)
        f.write("- **造纸**：同文件 `Bin2MakePaper`（`-fluid 0.5 categories[Water]` + 6 个锅具 fullType "
                "→ `12 Base.SheetPaper2`）；水量 1.0→0.5 是 1.7.4 改的"
                "（`Base.Saucepan`/`SaucepanCopper` 容量只有 0.6 升）⇒ 对外一律写 **0.5 升**\n")
        f.write("- **海绵**：同文件 `Bin2MakeSponge`（`item 1 [Base.Pillow]` + "
                "`tags[base:scissors;base:sharpknife] mode:keep flags[MayDegradeLight;IsNotDull]` "
                "→ `item 2 Base.Sponge`）\n")
        f.write("- **1.7.4 修奶酪**：`bin2_b42/Changelog.txt` 的 `[ 10/24/2026 ]` 段——"
                "`-fluid` 绑到了醋瓶（`Base.Vinegar2` 没有 FluidContainer）、`flags[IsEmpty]`→`[ItemCount]`、"
                "去掉悬空的 `mappers[CheeseContainer]`\n")
        f.write("- **药剂桥接 17 种**：`%s/mod.info`（`id=bin2_ZVirusVaccine_SuBuffPotion`、"
                "`modversion=1.0.0`、`versionMin=42.14.0`、`require=ZVirusVaccine42BETA,SuBuffPotion`，"
                "自述「不改动上游任何文件」）；`%s/media/scripts/recipes_SuBuffPotionLab.txt` "
                "实测 **17 条** `craftRecipe`\n" % (BRIDGE_DIR, BRIDGE_DIR))
        f.write("- **1.7.4 已上线**：`appworkshop_108600.acf` 条目 `3628652563` 的 "
                "`timeupdated=1796289024`（2026-12-03 09:10:24 UTC）；Steam 副本 "
                "`.../workshop/content/108600/3628652563/mods/bin2_extension/42.19.0/mod.info` = "
                "`modversion=1.7.4`；工坊页 2026-12-08 回读「Updated 3 Dec」\n")
        f.write("- **「不接」四类**：模组侧 2026-10-13 10:12 在 Thread 47db2704 给的判据"
                "（改平衡数值 / 整合别的模组 / 需要从零画美术 / 会形成材料循环）\n")
        f.write("- **三态与留痕**：`docs/社区建议/README.md`——`已采纳` 必须指向 commit/任务，"
                "`已拒绝` 必须写理由；且不承诺逐条答复\n")
        f.write("- **图标**：`docs/xhs/游戏图标素材/`（sprite → 物品见 manifest.json；"
                "manifest 只登记 58 个，图片文件更多，出图以文件存在为准）\n")
        f.write("- **★★ 不许写「实测」**：纸甲/海绵只过了游戏自带的脚本解析器"
                "（16 条配方 ALL RECIPES PARSED），**没人在游戏里真做过** ⇒ 正文只写「加进去了」\n")
        f.write("\n## 发布前待核（闸门清单）\n\n")
        f.write("- [ ] **creator 后台登录态**：2026-12-08 三次实测都是 "
                "`/login?redirectReason=401` 弹回 ⇒ 先让 @human 在 Safari 用短信验证码重登，再发\n")
        f.write("- [ ] `node 发布笔记.js --title-check --docs <本目录>`：标题 **%d 字** ≤ 20（去空格口径）\n"
                % len(NOTE_TITLE.replace(" ", "")))
        f.write("- [ ] 正文逐字一致（`--fill` 后回读比对）；**不许出现「实测/亲测」**\n")
        f.write("- [ ] 配图 4 张与 `## 配图` 段逐行一致（生成后核张数＝4）\n")
        f.write("- [ ] 话题 8 个与前几篇同一组，插成**真话题**（走建议下拉，不能只写 # 文字）\n")
        f.write("- [ ] 发完回读「笔记管理」：状态、noteId（**别拿按后那一瞬 URL 的 id**）\n")
        f.write("- [ ] 同一天不连发两条\n")


def main():
    out = mn.out_dir_argv(OUT_DEFAULT)
    problems = check_icons() + check_copy()
    if problems:
        print("✗ 自检没过，先别生成/发布：")
        for p in problems:
            print("   -", p)
        sys.exit(1)
    os.makedirs(out, exist_ok=True)
    card1(out)
    card2(out)
    card3(out)
    card4(out)
    write_copy(out)
    print("已生成 4 张＋文案.md 到 %s（模组版本 %s）" % (out, VERSION))
    print("   标题 %d 字 / 正文 %d 字" % (len(NOTE_TITLE.replace(" ", "")), len(NOTE_BODY)))
    for n in FILES + ["文案.md"]:
        p = os.path.join(out, n)
        print("   %-18s %s" % (n, ("%d bytes" % os.path.getsize(p)) if os.path.exists(p) else "缺失"))


if __name__ == "__main__":
    main()
