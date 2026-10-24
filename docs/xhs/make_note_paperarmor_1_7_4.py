# ★ 2026-10-24（主模组线）：这是**纸甲篇的「下次发用」稿源**（1.7.4 口径）。
# 留档在 `make_note_paperarmor.py`（= 已发布那篇的原样）。
# 与留档版的差别只有一处：图上那行「1 木板 + 1 锅具 + 0.5 升水 → 12 张」——
# 1.7.4 之后造纸的水量确实是 0.5 升。但**注意**：留档版正文里那句「上一版…1 升水」
# 是**对 1.7.2 的历史陈述**，在 1.7.4 之后**依然正确**，不要改成 0.5。
# **★ 输出目录 `笔记素材-纸甲-1_7_4/`，与留档目录分开** ⇒ 跑它不会覆写留档。
#
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成小红书笔记素材（第七篇知识贴）：纸甲 + 拆枕头取海绵（bin2 扩展 1.7.3）—— 4 张图文卡 + 文案。

来源（全部自己核过）：
  · 配方本体 = 模组脚本 `bin2_Recipes.txt`：`Bin2MakePaperArmorBody`(295 行)、
    `Bin2MakePaperArmorForearm`(312)、`Bin2MakeSponge`(347)；mod.info `modversion=1.7.3`
  · 中文名 = 模组 `Recipes.json`（制作纸胸甲 / 制作纸护臂 (左) / 拆枕头取海绵）
    ＋ 游戏自带 `ItemName.json`（杂志胸甲 / 杂志护臂 (左) / 枕头 / 海绵 / 管道胶带 / 纸张）
  · 原版杂志护甲 = `recipes_tailoring_armor.txt`（8 本杂志+4 卷管道胶带 / 1 本杂志+2 卷管道胶带），本模组未改
  ★★ 名词口径：官方名是「杂志」（Base.Magazine）；「期刊」在本体 CN 全表 0 命中 ⇒ 对外只写「杂志」
  · 海绵的两口消耗 = `recipes_gasmasks.txt` 的 `MakeCraftedGasMaskFilter`、`RechargeFilters`，
    两条都带 NeedToBeLearn = true ⇔ 「能做海绵 ≠ 能用海绵」

★ 红线：只写"过了脚本解析器"，**不写"实测可用"**；正文里保留"还没在游戏里真做过一件"。
★ 上线判据：远端 `time_updated` 变新（2026-10-19 14:05:06，207717 字节）——本机副本不参与判断。

用法：python3 make_note_paperarmor_1_7_4.py [输出目录]    默认 docs/xhs/笔记素材-纸甲-1_7_4
★ ★★ 订正（★ 2026-10-24 09:08、★ @哔哩哔哩运营 的边界讨论时核出）：★ ★ 这一行原先写的是
★   「默认 docs/xhs/笔记素材-纸甲」⇒ ★★ **那正是【已发布那篇（1.7.3 口径）的留档目录】**、★
★   而这个文件是「下次发用」稿源（★ 1.7.4 口径）⇒ ★ 人照着这行跑、★ 会以为默认写的是留档
★   ⇒ ★★ **手一抖就改了发布件**（★ 而真默认是 笔记素材-纸甲-1_7_4）。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_note_lib as mn  # noqa: E402
from make_note_lib import (  # noqa: E402
    W, H, CARD, FG, DIM, ACCENT, ACCENT2, GOOD,
    font, wrap, paste_icon, new_card, footer, draw_row,
)

OUT_DEFAULT = os.path.join(HERE, "笔记素材-纸甲-1_7_4")
# ★★ 版本目录**不写死**（★ 10-24 纪律八）：★ 用引擎的选目录规则算、★ 与游戏加载的一致。
#    当前算出来是 42.19.0、★ 行为与写死时完全一致、★ 但下一个版本目录一加也不会静默读旧目录。
MOD_INFO = os.path.join(HERE, "..", "..", "bin2_b42", "Contents", "mods",
                        "bin2_extension", mn.mod_version_dir(), "mod.info")
# ★★ 同理、★ 写进「事实来源」段的配方路径也不写死（★ 那是对内核对记录、★ 同样会静默过期）
RECIPE_PATH = "bin2_b42/Contents/mods/bin2_extension/%s" % mn.mod_version_dir()


def mod_version():
    try:
        with open(MOD_INFO, encoding="utf-8") as f:
            m = re.search(r"^modversion=(.+)$", f.read(), re.M)
        return m.group(1).strip() if m else "?"
    except OSError:
        return "?"


VERSION = mod_version()

FILES = ["1-缺口.png", "2-纸胸甲.png", "3-纸护臂与海绵.png", "4-说明.png"]

# ── 标题与正文（1.7.4 口径的「下次发用」稿）────────────────────────
# ★ 与已发布那篇（笔记素材-纸甲/文案.md，1.7.3 口径）的关系：
#   已发布篇正文写的是 1.7.3 的口径（造纸 1 升水、「期刊护甲」）；
#   这一版是**下一次要发的那篇**：造纸水量已是 0.5 升、物品名统一成官方名「杂志」。
#   ⇒ 已发布留档一个字不改（改不动、也不该改）；差异只在这一篇里说。
NOTE_TITLE = "僵毁B42纸张能造了，还能做护甲"  # 平台标题上限 20 字（不含空格）

NOTE_BODY = """上一版我给纸张做了一条造纸（1 木板 + 1 锅具 + 0.5 升水 → 12 张；锅具 6 种：平底煮锅 / 铜平底煮锅 / 蒸煮锅 / 粗制蒸煮锅 / 水壶 / 铜制水壶）。这次 1.7.3 把纸往下一步推：纸能做护甲了，顺带把「海绵」也补上了。

先说纸甲。游戏里本来就有杂志护甲这条路（8 本杂志 + 4 卷管道胶带 → 杂志胸甲），我照着同样的代价给纸张开了一条：

· 制作纸胸甲 → 12 纸张 + 4 管道胶带 → 1 杂志胸甲（缝纫 1 级，任意表面，100 秒）
· 制作纸护臂 (左) → 4 纸张 + 2 管道胶带 → 1 杂志护臂 (左)（手持，100 秒）

名字要说清：配方叫「制作纸胸甲」，做出来的是游戏原本那件「杂志胸甲」——不是新物品。纸的代价也照旧继承原版：纸甲沾水即毁，护臂一件就碎。原版那两条杂志护甲我没动。

12 张纸是按一次造纸的产量定的：一次造纸正好 12 张，做一件胸甲刚好用完，不用为一件甲反复造纸。

再说海绵。原版「海绵」只有搜刮和杂物两条来路，可防毒面具的两条配方都要吃它（制作防毒面具滤芯、更换过滤器，各 1 块，**两条都得先学会**），多人档里很容易不够分。1.7.3 加了一条：

· 拆枕头取海绵 → 1 枕头 + 1 把剪刀或剔骨刀（保留，会磨损）→ 2 海绵（手持，30 秒）

一个枕头正好够两次滤芯。枕芯本来就是海绵/纤维填充，所以这条路是「拆」不是「造」——原版海绵没有能对应的原料，硬造反而没依据。

这三样的配方都只过了游戏自带的脚本解析器（16 条配方全部解析通过），我还没在游戏里真做过一件。等你在合成面板里看到它们、真做出来，才算数。

模组：bin2 扩展（bin2_extension），工坊搜「bin2's B42 mods」，条目号 3628652563，需要 Build 42.21.0 以上。

#僵尸毁灭工程 #僵毁 #projectzomboid #僵毁mod #B42 #生存游戏 #单机游戏 #游戏模组"""


# ── 卡 1：原版能拿杂志做护甲，纸张做不了 ─────────────────────────
def card1(out):
    img, d = new_card()
    d.text((72, 92), "僵毁 Build 42 · 纸张 → 护甲", font=font(36), fill=ACCENT2)
    d.text((72, 152), "纸能做的东西，又多一样", font=font(64, True), fill=FG)

    d.rounded_rectangle([(56, 276), (W - 56, 700)], radius=22, fill=CARD)
    d.text((92, 306), "游戏自带脚本里，护甲这条路的现状", font=font(28), fill=DIM)
    rows = [
        ("2", "条原版配方拿杂志做护甲 —— 杂志胸甲、杂志护臂", FG),
        ("0", "条配方拿纸张做护甲 —— 纸张只能做爆竹材料", ACCENT),
        ("12", "张纸刚好是一次「造纸」的产量", GOOD),
    ]
    y = 372
    for num, label, color in rows:
        d.text((92, y), num, font=font(72, True), fill=color)
        d.text((238, y + 22), label, font=font(30), fill=(214, 219, 228))
        y += 100

    d.text((72, 736), "杂志护甲的原版代价：8 本杂志 + 4 卷管道胶带 → 杂志胸甲", font=font(29), fill=DIM)
    d.text((72, 780), "纸甲就照这条代价换算，不额外加难度门槛。", font=font(29), fill=DIM)

    y = 860
    paste_icon(img, "Item_Paper", (92, y), 70)
    paste_icon(img, "Item_DuctTape", (200, y), 70)
    d.text((300, y + 6), "纸张来自 1.7.2 的「造纸」：", font=font(31), fill=(200, 206, 216))
    d.text((300, y + 50), "1 木板 + 1 锅具 + 0.5 升水 → 12 张", font=font(31, True), fill=FG)
    for i, line in enumerate(wrap(d, "锅具 6 种：平底煮锅 / 铜平底煮锅 / 蒸煮锅 / 粗制蒸煮锅 / 水壶 / 铜制水壶",
                                  font(26), W - 300)):
        d.text((300, y + 92 + i * 34), line, font=font(26), fill=DIM)

    d.text((72, 1030), "1.7.3 加了两条：" , font=font(38, True), fill=ACCENT2)
    d.text((72, 1090), "「制作纸胸甲」、「制作纸护臂 (左)」", font=font(54, True), fill=FG)
    footer(d, "数据：模组脚本 bin2_Recipes.txt + 游戏自带 recipes_tailoring_armor.txt")
    img.save(os.path.join(out, FILES[0]))


# ── 卡 2：制作纸胸甲 ────────────────────────────────────────────
def card2(out):
    img, d = new_card()
    d.text((72, 92), "bin2 扩展 · 制作纸胸甲", font=font(36), fill=ACCENT2)
    d.text((72, 152), "12 张纸 + 4 卷管道胶带 → 杂志胸甲", font=font(54, True), fill=FG)

    d.rounded_rectangle([(56, 272), (W - 56, 664)], radius=22, fill=CARD)
    d.text((88, 302), "制作纸胸甲", font=font(48, True), fill=FG)
    meta = "缝纫 1 级 · 100 秒"
    d.text((W - 88 - d.textlength(meta, font=font(30)), 318), meta, font=font(30), fill=DIM)

    draw_row(img, d, 392, [("Item_Paper", 12, "纸张"),
                           ("Item_DuctTape", 4, "管道胶带")], font(25), slot=170)
    d.text((470, 404), "→", font=font(46), fill=DIM)
    paste_icon(img, "Item_MagazineArmour_Chest", (552, 388), 66)
    d.text((620, 376), "杂志胸甲", font=font(34, True), fill=GOOD)
    d.text((620, 420), "（原版那件）", font=font(26), fill=DIM)

    yy = 552
    for line in ["任意平面就能做，不用工作台（AnySurfaceCraft）",
                 "做出来的不是新物品 —— 就是游戏原本那件杂志胸甲"]:
        d.text((92, yy), line, font=font(28), fill=(170, 178, 190))
        yy += 42

    d.rounded_rectangle([(56, 700), (W - 56, 1150)], radius=22, fill=CARD)
    d.text((92, 728), "为什么是 12 张", font=font(34, True), fill=ACCENT2)
    yy = 796
    for title, body in [
        ("一次造纸正好 12 张", "做一件胸甲刚好用完，不用为一件甲反复造纸。"),
        ("代价继承原版", "纸甲沾水即毁 —— 便宜，但下雨天别穿。"),
        ("原版两条没动", "8 本杂志+4 卷管道胶带那条杂志护甲照旧能造。"),
        ("不新增物品", "不新增图标、不改原版物品定义，装了就能用。"),
    ]:
        d.ellipse([(94, yy + 12), (112, yy + 30)], fill=ACCENT2)
        d.text((136, yy), title, font=font(34), fill=FG)
        d.text((136, yy + 46), body, font=font(29), fill=DIM)
        yy += 86

    footer(d, f"配方：bin2_Recipes.txt 的 Bin2MakePaperArmorBody（模组 {VERSION}）")
    img.save(os.path.join(out, FILES[1]))


# ── 卡 3：纸护臂 + 拆枕头取海绵 ─────────────────────────────────
def card3(out):
    img, d = new_card()
    d.text((72, 92), "bin2 扩展 · 另外两条", font=font(36), fill=ACCENT2)
    d.text((72, 152), "护臂，还有海绵", font=font(64, True), fill=FG)

    # 上：纸护臂
    d.rounded_rectangle([(56, 268), (W - 56, 660)], radius=22, fill=CARD)
    d.text((88, 296), "制作纸护臂 (左)", font=font(44, True), fill=FG)
    meta = "手持 · 100 秒"
    d.text((W - 88 - d.textlength(meta, font=font(28)), 312), meta, font=font(28), fill=DIM)
    draw_row(img, d, 380, [("Item_Paper", 4, "纸张"),
                           ("Item_DuctTape", 2, "管道胶带")], font(24), slot=150)
    d.text((430, 392), "→", font=font(44), fill=DIM)
    paste_icon(img, "Item_MagazineArmour", (508, 376), 64)
    d.text((576, 366), "杂志护臂 (左)", font=font(32, True), fill=GOOD)
    d.text((576, 408), "护臂一件就碎，纸的代价照付", font=font(26), fill=DIM)

    # 下：拆枕头
    d.rounded_rectangle([(56, 700), (W - 56, 1180)], radius=22, fill=CARD)
    d.text((88, 728), "拆枕头取海绵", font=font(44, True), fill=FG)
    meta = "手持 · 30 秒"
    d.text((W - 88 - d.textlength(meta, font=font(28)), 744), meta, font=font(28), fill=DIM)
    draw_row(img, d, 812, [("Item_Pillow", 1, "枕头"),
                           ("Item_Scissors", 1, "剪刀/剔骨刀"), ], font(23), slot=170)
    d.text((470, 824), "→", font=font(44), fill=DIM)
    paste_icon(img, "Item_Sponge", (548, 810), 62)
    d.text((612, 800), "×2 海绵", font=font(34, True), fill=GOOD)
    d.text((612, 848), "刀剪保留，会磨损；刀要够锋利", font=font(26), fill=DIM)

    yy = 930
    for line in wrap(d, "原版「海绵」只有搜刮和杂物两条来路，而防毒面具的两条配方都要吃它"
                        "（制作防毒面具滤芯、更换过滤器，各 1 块；两条都得先学会）。", font(28), W - 190):
        d.text((92, yy), line, font=font(28), fill=(190, 198, 210))
        yy += 40
    d.text((92, yy + 10), "一个枕头正好够两次滤芯。", font=font(28, True), fill=ACCENT2)

    footer(d, f"配方：Bin2MakePaperArmorForearm / Bin2MakeSponge（模组 {VERSION}）")
    img.save(os.path.join(out, FILES[2]))


# ── 卡 4：边界与说法 ───────────────────────────────────────────
def card4(out):
    img, d = new_card()
    d.text((72, 92), "bin2 扩展 · 三句话", font=font(36), fill=ACCENT2)
    d.text((72, 152), "装上之前，先说清边界", font=font(60, True), fill=FG)

    y = 280
    blocks = [
        ("名字别混", "配方叫「制作纸胸甲」，做出来的是游戏原本那件「杂志胸甲」——"
                     "我们没做新护甲，只是多了一条用纸的路。"),
        ("代价照旧", "纸甲沾水即毁、护臂一件就碎；12 张纸 = 一次造纸的产量。"),
        ("还没实测", ["这三条只过了游戏自带的脚本解析器",
                     "（16 条配方全部解析通过），我还没在游戏里",
                     "真做过一件 —— 合成面板里能不能点出来，要等你试。"]),
    ]
    for title, body in blocks:
        lines = body if isinstance(body, list) else wrap(d, body, font(30), W - 200)
        h = 104 + 42 * len(lines)
        d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=20, fill=CARD)
        d.text((92, y + 24), title, font=font(38, True), fill=ACCENT2)
        yy = y + 78
        for line in lines:
            d.text((92, yy), line, font=font(30), fill=(214, 219, 228))
            yy += 42
        y += h + 28

    d.text((72, 1120), "模组：bin2 扩展 · 工坊搜 bin2's B42 mods", font=font(32), fill=FG)
    d.text((72, 1170), "条目 3628652563 · 需要 Build 42.21.0 以上", font=font(30), fill=DIM)
    footer(d, f"版本 {VERSION} · 数据来源见文案.md 的事实段")
    img.save(os.path.join(out, FILES[3]))


def write_copy(out):
    """写文案.md —— **发布工具（发布笔记.js --docs）必须读它**，缺了整篇发不出去。
    （2026-10-24 我发现：本稿原先只出 4 张 PNG、不写文案.md ⇒
      `node 发布笔记.js --docs 笔记素材-纸甲-1_7_4 --fill` 报「读不到文案」。)"""
    with open(os.path.join(out, "文案.md"), "w", encoding="utf-8") as f:
        f.write("# 小红书笔记文案（bin2 扩展 · 纸甲 + 拆枕头取海绵，1.7.4 口径）\n\n")
        f.write("> **这是「下次发用」的稿**（1.7.4 口径）。已发布那篇（1.7.3 口径）在 "
                "`docs/xhs/笔记素材-纸甲/`，**留档一个字不改**。\n")
        f.write("> 两处差异：① 造纸水量已是 **0.5 升**（1.7.4 改的，1 升水那是 1.7.2/1.7.3 的数）；"
                "② 物品名统一成官方名「**杂志**」（「期刊」在本体 CN 全表 0 命中 ⇒ 玩家搜不到）。\n\n")
        f.write("## 标题（%d 字）\n\n%s\n\n" % (len(NOTE_TITLE.replace(" ", "")), NOTE_TITLE))
        f.write("## 正文\n\n%s\n\n" % NOTE_BODY)
        f.write("## 配图（按顺序上传，共 4 张）\n\n")
        for i, n in enumerate(FILES, 1):
            f.write("%d. %s\n" % (i, n))
        f.write("\n## 事实来源（都自己核过）\n\n")
        f.write("- **配方本体**：`%s/media/scripts/recipes/" % RECIPE_PATH +
                "bin2_Recipes.txt` —— `Bin2MakePaperArmorBody`：`time=100`、"
                "`timedAction=CraftArmourPiece`、`category=Tailoring`、`SkillRequired=Tailoring:1`、"
                "`Tags=AnySurfaceCraft`，输入 `item 12 [Base.SheetPaper2]` + `item 4 [Base.DuctTape]`，"
                "输出 `item 1 Base.Cuirass_Magazine`；`Bin2MakePaperArmorForearm`：`Tags=InHandCraft`，"
                "输入 `item 4 [Base.SheetPaper2]` + `item 2 [Base.DuctTape]`，输出 "
                "`item 1 Base.VambraceMagazine_Left`；`Bin2MakeSponge`：`time=30`、"
                "`category=Tailoring`，输入 `item 1 [Base.Pillow]` + "
                "`item 1 tags[base:scissors;base:sharpknife] mode:keep flags[MayDegradeLight]`，"
                "输出 `item 2 Base.Sponge`\n")
        f.write("- **中文配方名**（模组自带 `media/lua/shared/Translate/CN/Recipes.json`）："
                "`Bin2MakePaperArmorBody`=制作纸胸甲、`Bin2MakePaperArmorForearm`=制作纸护臂 (左)、"
                "`Bin2MakeSponge`=拆枕头取海绵\n")
        f.write("- **物品中文名**（游戏自带 `media/lua/shared/Translate/CN/ItemName.json`，"
                "键带 `Base.` 前缀）：`Base.Cuirass_Magazine`=杂志胸甲、"
                "`Base.VambraceMagazine_Left`=杂志护臂 (左)、`Base.Pillow`=枕头、`Base.Sponge`=海绵、"
                "`Base.DuctTape`=管道胶带、`Base.SheetPaper2`=纸张、"
                "`Base.Magazine`=杂志\n")
        f.write("- **★★ 名词口径（2026-10-24 订正）**：官方名是「**杂志**」（`Base.Magazine`）；"
                "**「期刊」在本体 CN 全表（5138 条）里 0 命中** ⇒ 「期刊」是自造词、玩家搜不到 ⇒ "
                "**对外只写「杂志」**\n")
        f.write("- **原版杂志护甲**（游戏自带 `generated/recipes/recipes_tailoring_armor.txt`）："
                "`MakeBodyMagazineArmor` 输入 `item 8 tags[base:magazine]`（**8 本杂志**）；"
                "`MakeForearmMagazineArmor` 输入 `item 1 tags[base:magazine]`（1 本杂志）"
                "——**本模组没改这两条**，只是\"往既有体系补一条纸的路\"\n")
        f.write("- **海绵的两口消耗**（游戏自带 `generated/recipes/recipes_gasmasks.txt`）："
                "`MakeCraftedGasMaskFilter`=制作防毒面具滤芯、`RechargeFilters`=更换过滤器，"
                "两条**都带 `NeedToBeLearn=true`**（要先学会）⇒ 对外口径「海绵可用于防毒面具滤芯"
                "（需先学会对应配方）」，**不许写\"枕头的完美去处\"**\n")
        f.write("- **解析校验**：16 条配方全部 `: OK`、`ALL RECIPES PARSED`、exit 0\n")
        f.write("\n## 发布前待核（闸门清单）\n\n")
        f.write("- [ ] **线上版本**：远端 `GetPublishedFileDetails(3628652563)` 的 `time_updated` 变新"
                "（技术侧读、带时刻），或 @human 明说已上传；**两条都没有就不发**\n")
        f.write("- [ ] `node 发布笔记.js --title-check --docs <本目录>`：标题 **%d 字** ≤ 20（去空格口径）\n"
                % len(NOTE_TITLE.replace(" ", "")))
        f.write("- [ ] 正文逐字一致（`--fill` 后回读比对）；**不许出现\"实测可用/亲测能做出来\"**\n")
        f.write("- [ ] 话题 8 个与前几篇同一组，插成**真话题**（先 `--dry` 查存在性）\n")
        f.write("- [ ] 配图 4 张与 `## 配图` 段逐行一致（生成后核张数＝4）\n")
        f.write("- [ ] 发完回读「笔记管理」：状态、noteId（**别拿按后那一瞬 URL 的 id**）\n")
        f.write("- [ ] 同一天不连发两条\n")


def main():
    out = mn.out_dir_argv(OUT_DEFAULT)
    os.makedirs(out, exist_ok=True)
    card1(out)
    card2(out)
    card3(out)
    card4(out)
    write_copy(out)
    print(f"已生成 4 张＋文案.md 到 {out}（模组版本 {VERSION}）")
    for n in FILES + ["文案.md"]:
        p = os.path.join(out, n)
        print("   %-18s %s" % (n, ("%d bytes" % os.path.getsize(p)) if os.path.exists(p) else "缺失"))


if __name__ == "__main__":
    main()
