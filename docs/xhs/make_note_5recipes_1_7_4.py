# ★ 2026-10-24（主模组线）：这是**五配方篇的「下次发用」稿源**，不是已发布那篇的留档。
# 已发布那篇 = noteId `6accf095000000001b03265f`（2026-10-12 22:37 发）的留档由 `make_note.py` 保持原样。
# **本文件写的是 1.7.4 之后的口径**：熬胶水水量 1 升 → 0.5 升
# （平底煮锅/铜平底煮锅容量只有 0.6 升、灌不进 1 升水）；
# 配方译名也对齐官方「制作螺母与螺栓」。
# **★ 输出目录是 `笔记素材-五配方-1_7_4/`，与留档目录 `笔记素材/` 分开** ——
#   跑这个生成器**不会**覆写已发布那篇的留档。
#
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成小红书笔记素材：4 张图文卡（用游戏原生图标）+ 文案。

每一条都可复核，来源写进「事实来源」：
  · 5 条配方与材料/产出/耗时/技能
        -> bin2_b42/Contents/mods/bin2_extension/42.19.0/media/scripts/recipes/bin2_Recipes.txt
  · 中文配方名     -> .../media/lua/shared/Translate/CN/Recipes.json
  · 「新增 5 条」   -> git show aa9f32a（feat: 补齐缺失配方 5 条,版本 1.7.0）
  · 消耗条数 33/11/10/9/3 -> docs/craft-recipe-study.md 14.2（扫 969 条原版 craftRecipe）
  · 已上线         -> appworkshop_108600.acf 的 timeupdated=1791812609（2026-10-12 21:43:29）
  · 物品图标       -> docs/xhs/游戏图标素材/（@bin2_extension_mod_dev 用 pz_atlas 从
                      UI2.pack/UI.pack 导出；sprite 名→物品 ID 见 manifest.json）

用法：python3 make_note_5recipes_1_7_4.py [输出目录]    默认 docs/xhs/笔记素材-五配方-1_7_4
"""
import json
import os
import re
import sys
from PIL import Image, ImageDraw, ImageFont

from make_note_lib import (  # noqa: E402  共用画卡工具
    font, wrap, icon, paste_icon, new_card, footer, draw_row, recipes_card,
    mod_version_dir,
)
import make_note_lib as mn  # noqa: E402  ★ 取输出目录用（★ 别把 --force-archive 当路径）

HERE = os.path.dirname(os.path.abspath(__file__))
# ★★ 版本目录**不写死**（★ 10-24 纪律八）：★ 用引擎的选目录规则算、★ 与游戏加载的一致。
#    当前算出来是 42.19.0、★ 行为与写死时完全一致、★ 但下一个版本目录一加也不会静默读旧目录。
MOD_INFO = os.path.join(HERE, "..", "..", "bin2_b42", "Contents", "mods",
                        "bin2_extension", mod_version_dir(), "mod.info")
# ★★ 同理、★ 写进「事实来源」段的**仓库**路径也不写死（★ 10-24 纪律八）
RECIPE_PATH = "bin2_b42/Contents/mods/bin2_extension/%s" % mod_version_dir()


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

HERE = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(HERE, "游戏图标素材")

FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
]
# ── 卡 1：问题 ───────────────────────────────────────────────────
def card1(out):
    img, d = new_card()
    d.text((72, 104), "僵毁 Build 42 · 原版配方缺口", font=font(38), fill=ACCENT2)
    y = 178
    for line in ["这些东西", "原版没法自己造"]:
        d.text((72, y), line, font=font(74, True), fill=FG)
        y += 94

    y += 26
    rows = [
        ("Item_NutsBolts", "螺母与螺栓", 33, ACCENT),
        ("Item_CircularSawBlade", "圆锯片", 11, ACCENT),
        ("Item_Screws", "螺丝", 10, ACCENT2),
        ("Item_Glue", "胶水", 9, ACCENT2),
        ("Item_Sawblade", "手锯条", 3, DIM),
    ]
    for sprite, name, n, color in rows:
        paste_icon(img, sprite, (72, y - 14), 74)
        d.text((170, y), name, font=font(42), fill=FG)
        d.text((496, y - 24), str(n), font=font(96, True), fill=color)
        d.text((648, y + 12), "条配方要用它", font=font(34), fill=DIM)
        y += 112

    y += 14
    d.line([(72, y), (W - 72, y)], fill=(60, 66, 76), width=2)
    y += 36
    for line in ["没有一条能用材料把它们做出来的配方，", "只能拆家具、翻箱子搜刮碰运气。"]:
        d.text((72, y), line, font=font(40), fill=(200, 206, 216))
        y += 58

    footer(d, "数据：扫描原版 969 条 craftRecipe")
    img.save(os.path.join(out, "1-缺口.png"))


# ── 卡 2+3：5 条配方（材料 → 产出）───────────────────────────────
# sprite 名取自 游戏图标素材/ 里真实存在的文件；材料清单照抄 bin2_Recipes.txt
# 标签用游戏内实际物品名（对照 游戏图标素材/manifest.json 的 cn 字段）
# ★ 图标旁的字＝玩家在游戏里能搜到的**官方译名**（不要写「锤子/凿子/钳子」：
#   「锤子」「凿子」在 ItemName.json 里 0 命中 ⇒ 搜不到；「钳子」搜得到的是 Base.Pliers，
#   它没有 base:metalworkingpliers/base:tongs ⇒ **拿它做不了这五条配方**。
# 变体数＝材料标签是「或」语义（引擎按 tag 集合取并集），下面按 tags 实测列出。
HAM = "铁匠锤"      # Base.SmithingHammer（标签 base:hammer;base:smithinghammer;base:ballpeenhammer → 6 种）
PLI = "金属加工钳"  # Base.MetalworkingPliers（base:metalworkingpliers → 金属加工钳/老虎钳；base:tongs → 夹钳；共 3 种）
CHI = "金属加工凿"  # Base.MetalworkingChisel（只有 base:metalworkingchisel → 只有这一种）
RECIPES = [
    dict(
        name="制作螺母与螺栓", lv="金工 1 级", time="200 秒", out_n=6,
        mats=[("Item_Charcoal", 1, "木炭"), ("Item_IronChunk", 1, "铁块/钢块"),
              ("Item_SmithingHammer", 0, HAM), ("Item_Pliers_Forged", 0, PLI)],
        prod="Item_NutsBolts",
    ),
    dict(
        name="制作螺丝", lv="金工 1 级", time="200 秒", out_n=6,
        mats=[("Item_Charcoal", 1, "木炭"), ("Item_IronChunk", 1, "铁块/钢块"),
              ("Item_SmithingHammer", 0, HAM), ("Item_Pliers_Forged", 0, PLI)],
        prod="Item_Screws",
    ),
    dict(
        name="制作圆锯片", lv="金工 2 级", time="300 秒", out_n=1,
        mats=[("Item_Charcoal", 2, "木炭"), ("Item_SheetMetal", 1, "金属板"),
              ("Item_SmithingHammer", 0, HAM), ("Item_HotChisel_Forged", 0, CHI),
              ("Item_Pliers_Forged", 0, PLI)],
        prod="Item_CircularSawBlade",
    ),
    dict(
        name="制作手锯条", lv="金工 2 级", time="200 秒", out_n=2,
        mats=[("Item_Charcoal", 1, "木炭"), ("Item_MetalSheetSmall", 1, "小金属板"),
              ("Item_SmithingHammer", 0, HAM), ("Item_HotChisel_Forged", 0, CHI)],
        prod="Item_Sawblade",
    ),
    dict(
        name="熬制胶水", lv="烹饪 2 级", time="240 秒", out_n=2,
        mats=[("Item_Bone", 2, "动物骨头")],
        prod="Item_Glue",
        water="0.5 升水 + 1 口锅（锅里那些就是水）",
        vessels=["Item_Pot", "Item_SaucepanEmpty", "Item_Pot_Forged",
                 "Item_Kettle", "Item_CopperKettle", "Item_CopperPot"],
        vessel_note="共 6 种锅具任选，用完原样留手里",
        vessel_names=["蒸煮锅", "平底煮锅", "粗制蒸煮锅", "水壶", "铜制水壶", "铜平底煮锅"],
        legend=["图标旁的字是配方里的材料；铁匠锤、金属加工钳收多个变体", "金属加工凿只有这一种；制盐同样收这 6 种锅具，只多烧 0.5 升水"],
    ),
]
# ── 卡 4：几点要知道的（收尾/行动卡）─────────────────────────────
def card4(out):
    img, d = new_card()
    d.text((72, 110), "bin2 扩展 v%s" % VERSION, font=font(38), fill=ACCENT2)
    d.text((72, 178), "几点要知道的", font=font(66, True), fill=FG)

    y = 300
    items = [
        ("工具不消耗", "铁匠锤／金属加工凿／金属加工钳和锅具，用完原样留在手里，只吃材料和水。"),
        ("顺带修了刷物品 bug", "制盐原先只烧木炭、不消耗水，有木炭就能无限刷盐；1.7.4 上架后补上 0.5 升水的消耗，并支持 6 种锅具。"),
        ("要 B42.21.0 以上", "低于这个版本会显示不可用；42.15 的 v1.0.4 已标 EOL，请用 42.19.0+。"),
        ("不用额外工具台", "配方就在「制作」菜单里，分类是金工／烹饪，按技能等级解锁。"),
    ]
    for title, body in items:
        d.ellipse([(78, y + 12), (98, y + 32)], fill=ACCENT2)
        d.text((126, y), title, font=font(38), fill=FG)
        yy = y + 58
        for line in wrap(d, body, font(32), W - 220):
            d.text((126, yy), line, font=font(32), fill=DIM)
            yy += 42
        y = yy + 30

    # 收尾：告诉人怎么找到它
    y += 8
    h = 214
    d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=24, fill=(33, 40, 34))
    d.text((92, y + 28), "工坊搜索", font=font(30), fill=DIM)
    d.text((92, y + 70), "bin2's B42 mods", font=font(48, True), fill=FG)
    d.text((92, y + 142), "条目号 3628652563 · v%s" % VERSION,
           font=font(30), fill=GOOD)

    footer(d, "图标：游戏原生素材（UI2.pack / UI.pack 导出）")
    img.save(os.path.join(out, "4-说明.png"))


NOTE_TITLE = "僵毁 B42 里最缺的东西，终于能自己造了"

NOTE_BODY = """玩 Build 42 的时候有没有这种感觉：要做点东西，配方要求「螺母与螺栓」，但这玩意儿根本没地方造，只能拆家具、翻垃圾桶碰运气。

我把原版 969 条配方全扫了一遍，发现真不是错觉：
螺母与螺栓被 33 条配方要用，圆锯片 11 条，螺丝 10 条，胶水 9 条，手锯条 3 条——没有一条能用材料把它们做出来的配方。

（螺丝严格说有一条「开盒装螺丝 → 100 螺丝」，但那只是把搜刮到的盒子拆开，不是生产。）

bin2 扩展 v1.7.0 这次一次补齐了这 5 条：

· 制作螺母与螺栓 → 1 木炭 + 1 铁料 + 铁匠锤 + 金属加工钳，200 秒出 6 个（金工 1 级）
· 制作螺丝 → 同上，200 秒出 6 个（金工 1 级）
· 制作圆锯片 → 2 木炭 + 1 金属板 + 铁匠锤 + 金属加工凿 + 金属加工钳，300 秒出 1 个（金工 2 级）
· 制作手锯条 → 1 木炭 + 1 小金属板 + 铁匠锤 + 金属加工凿，200 秒出 2 个（金工 2 级）
· 熬制胶水 → 2 动物骨头 + 1 锅具（蒸煮锅 / 平底煮锅 / 粗制蒸煮锅 / 水壶 / 铜制水壶 / 铜平底煮锅 任选）+ 0.5 升水，240 秒出 2 个（烹饪 2 级）

几个细节：
· 工具和锅具用完原样留在手里，只消耗材料和水；铁匠锤和金属加工钳都收多个变体，不必凑特定那一把（金属加工凿只有这一种）
· 铁料也不挑：铁块、钢块、铁废料、钢废料、铁片、钢片都收
· 顺带修了个刷物品 bug：制盐配方原先不消耗水，有木炭就能无限刷盐，1.7.4 上架后补上 0.5 升水的消耗，锅具也支持这 6 种（蒸煮锅 / 平底煮锅 / 粗制蒸煮锅 / 水壶 / 铜制水壶 / 铜平底煮锅）
· 需要 Build 42.21.0 以上；42.15 的 v1.0.4 已 EOL

模组：bin2 扩展（bin2_extension），工坊搜「bin2's B42 mods」，条目号 3628652563，需要 Build 42.21.0 以上。

#僵尸毁灭工程 #僵毁 #projectzomboid #僵毁mod #B42 #生存游戏 #单机游戏 #游戏模组"""


def main():
    out = mn.out_dir_argv(os.path.join(HERE, "笔记素材-五配方-1_7_4"))
    os.makedirs(out, exist_ok=True)

    missing = set()
    for r in RECIPES:
        for s, _c, _l in r["mats"] + [(r["prod"], 0, "")]:
            if icon(s) is None:
                missing.add(s)
    if missing:
        print("⚠️ 缺这些图标（会留空）：" + "、".join(sorted(missing)))
        sys.exit(1)

    # 自检：脚本引用的 sprite 必须真在素材里，且卡上写的容器名必须和 manifest 的中文名一致
    # （之前把 Item_Pot 写成「陶锅」、Item_CopperPot 写成「铜锅」，都是这一步抓出来的）
    manifest_path = os.path.join(ICON_DIR, "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
        problems = []
        for r in RECIPES:
            for sprite, _c, label in r["mats"]:
                if sprite not in manifest:
                    problems.append(f"素材里没有 {sprite}")
            if r["prod"] not in manifest:
                problems.append(f"素材里没有 {r['prod']}")
            for i, sprite in enumerate(r.get("vessels") or []):
                cn = [x["cn"] for x in manifest.get(sprite, {}).get("items", [])]
                want = (r.get("vessel_names") or [])[i] if i < len(r.get("vessel_names") or []) else None
                if want and not any(want in c or c in want for c in cn):
                    problems.append(f"{sprite} 卡上写「{want}」，manifest 是 {cn}")
        if problems:
            print("⚠️ 图标/名称对不上，先别发布：")
            for p in problems:
                print("   -", p)
            sys.exit(1)

    card1(out)
    # 卡片分工：4 条纯金属配方一张；熬胶要画「6 种锅具」那一排，单独给一张整图
    recipes_card(
        out, "2-配方-1.png", "bin2 扩展 v1.7.0 · 新增 5 条配方", "金属这四条",
        [RECIPES[0], RECIPES[1], RECIPES[3], RECIPES[2]], 220, 28,
        ["铁匠锤、金属加工钳收多个变体，不必凑特定那一把",
         "工具用完原样留手里；铁料不挑，铁块/钢块/废料/铁片都收"],
        "图标：游戏原生素材 · 材料照抄模组脚本 bin2_Recipes.txt")
    recipes_card(
        out, "3-配方-2.png", "bin2 扩展 v1.7.0 · 新增 5 条配方 · 第 5 条", "熬制胶水",
        [RECIPES[4]], 470, 28,
        ["动物骨头到处都有，锅具用完原样留在手里",
         "水是流体、没有独立物品图标；那把带水的锅是原版贴图，示意用"],
        "配方分类：金工 / 烹饪 · 按技能等级解锁，无需额外工具台")
    card4(out)

    files = ["1-缺口.png", "2-配方-1.png", "3-配方-2.png", "4-说明.png"]
    with open(os.path.join(out, "文案.md"), "w", encoding="utf-8") as f:
        f.write("# 小红书笔记文案（bin2 扩展 v1.7.0）\n\n")
        f.write("## 标题（%d 字）\n\n%s\n\n" % (len(NOTE_TITLE), NOTE_TITLE))
        f.write("## 正文\n\n%s\n\n" % NOTE_BODY)
        f.write("## 配图（按顺序上传）\n\n")
        for i, n in enumerate(files, 1):
            f.write("%d. %s\n" % (i, n))
        f.write("\n## 事实来源\n\n")
        f.write("- 消耗条数 33/11/10/9/3：`python3 bin2_b42/tools/recipe_gap/scan_recipe_gaps.py` 现跑复现，"
                "详见 `docs/craft-recipe-study.md` 14.2（扫 969 条原版 craftRecipe / 5079 个物品）\n")
        f.write("- **螺丝的口径**：`Base.Screws` 在扫描结果里确实出现在 `produced` 里，唯一一条是 "
                "`OpenBox100`（`Base.ScrewsBox` → 100 螺丝，`category = Packing`，见 "
                "`media/scripts/generated/recipes/recipes_packing.txt`）。那是拆战利品、不是从材料生产，"
                "所以正文写成「没有一条能用材料把它们做出来的配方」并单独加括号说明，**不写「没有任何配方能造出它」**\n")
        f.write("- 铁料六个成员的中文名取自游戏自带 "
                "`media/lua/shared/Translate/CN/ItemName.json`：铁块/钢块/铁片/钢片/**铁废料/钢废料**"
                "（`IronScrap`=铁废料、`SteelScrap`=钢废料，不要写成「铁屑/钢屑」）\n")
        f.write("- **三样工具的名与变体数（2026-10-24 实测，图标旁的字据此写）**："
                "官方译名取自 `ItemName.json`（`Base.SmithingHammer`=铁匠锤、`Base.MetalworkingPliers`=金属加工钳、"
                "`Base.MetalworkingChisel`=金属加工凿）；材料标签取自 `bin2_Recipes.txt`（`base:hammer;base:smithinghammer;base:ballpeenhammer`／"
                "`base:metalworkingpliers;base:tongs`／`base:metalworkingchisel`）；"
                "**标签之间是「或」**（引擎 `InputScript` 把 tags 拆成集合、按 tag 取并集，见 `ItemTags.getItemsForTag`）"
                "⇒ 铁匠锤 6 种、金属加工钳 3 种（金属加工钳/老虎钳/夹钳）、**金属加工凿只有 1 种**\n")
        f.write("- ★ **为什么不能写「锤子/凿子/钳子」**：`ItemName.json` 里含「锤子」「凿子」的译名各 **0 条**"
                "（搜不到）；含「钳子」的只有 `Base.Pliers` 一条，而它的 Tags 是 `base:pliers;base:removebullet;base:removeglass`，"
                "**没有** `base:metalworkingpliers`/`base:tongs` ⇒ **玩家搜「钳子」拿到的那把做不了这五条配方**"
                "（在 `media/scripts/generated/items/normal.txt` 的 `item Pliers` 块）\n")
        f.write("- 「新增 5 条」：git `aa9f32a` feat(bin2_extension): 补齐缺失配方 5 条,版本 1.7.0\n")
        f.write("- 材料/产出/耗时/技能/中文名：`%s/media/scripts/recipes/bin2_Recipes.txt`"
                " + `media/lua/shared/Translate/CN/Recipes.json`\n" % RECIPE_PATH)
        f.write("- 已上线：`appworkshop_108600.acf` timeupdated=1791812609（2026-10-12 21:43:29），"
                "Steam 副本 mod.info 为 modversion=1.7.0\n")
        f.write("- 图标：`docs/xhs/游戏图标素材/`（pz_atlas 自 UI2.pack / UI.pack 导出，对应见 manifest.json）\n")
        f.write("\n## 发布前待核\n\n")
        f.write("- [ ] 发布时 `live_status` 是否真在播；不在播就不要在正文里邀请来直播间\n")

    print("已生成：", out)
    for n in sorted(os.listdir(out)):
        print("   ", n)


if __name__ == "__main__":
    main()
