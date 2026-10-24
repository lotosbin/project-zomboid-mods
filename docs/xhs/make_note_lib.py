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

用法：python3 make_note.py [输出目录]
"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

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
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def mod_version_dir(mod_name="bin2_extension", mod_dir=None):
    """★ 返回该模组目录里**游戏实际加载**的那个版本目录名（★ 不写死）

    ★ ★★ 为什么要算而不是手写（★ 10-24 纪律八的同型应用）：
      · 手写 "42.19.0" 的后果不是「报错」而是「**静默读旧目录**」——
        下一个版本目录一加、生成器还在跑、但读的是旧配方 ⇒ 稿子与仓库对不上。
      · ★ 这里直接复用**引擎的选目录规则**（`ZomboidFileSystem.getModVersionDirName`
        的复刻、★ 在 `bin2_b42/tools/pz_gate_common.py`）⇒ 与游戏加载的一致。
      · ★ 并列版本号（★ 版本号相同但目录名不同）时引擎侧本身不确定 ⇒ 这里抛错、
        ★ 不默默挑一个。

    ★ ★★ ★ `mod_dir`（★ 可选、★ 相对仓库根）：★ 另一个模组的版本目录不在
    ★ `bin2_b42/Contents/mods/` 下（★ 如 NPC 扩展在 `bin2_npc_extension/Contents/mods/`）⇒
    ★ **★ 引擎规则本身是通用的（★ 只看目录名与游戏版本区间、★ 不管是哪个模组）**
    ★ ★ ★ 所以这里做成参数、★ 不为每个模组各写一份。
    """
    try:
        sys.path.insert(0, os.path.join(REPO_ROOT, "bin2_b42", "tools"))
        import pz_gate_common as C  # noqa: E402
    except ImportError as e:
        raise RuntimeError(f"找不到 pz_gate_common.py（★ 闸门的引擎规则复刻）：{e}")

    game_dir = C.game_dir()
    if not game_dir:
        raise RuntimeError("★ 找不到游戏目录（★ 设 PZ_GAME_DIR）")
    cur, mn = C.game_version_ints(game_dir)
    if cur is None or mn is None:
        raise RuntimeError("★ 读不到版本区间（★ javap 失败？）")

    if mod_dir is None:
        mod_dir = os.path.join(REPO_ROOT, "bin2_b42", "Contents", "mods", mod_name)
    else:
        mod_dir = os.path.join(REPO_ROOT, mod_dir)
    best, ties = C.select_version_dir(mod_dir, mn, cur)
    if not best:
        raise RuntimeError(f"★ {mod_name} 下没有落在 [{mn},{cur}] 的版本目录")
    if len(ties) > 1:
        raise RuntimeError(
            f"★ {mod_name} 的版本目录并列（★ {ties}）⇒ 引擎侧本身不确定、★ 不默默挑一个")
    return best

FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
]


def font(size, bold=False):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size, index=1 if bold else 0)
            except Exception:
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    continue
    return ImageFont.load_default()


def wrap(d, text, f, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if d.textlength(cur + ch, font=f) <= max_w:
            cur += ch
        else:
            lines.append(cur); cur = ch
    if cur:
        lines.append(cur)
    return lines


def icon(sprite, size=128):
    path = os.path.join(ICON_DIR, f"{sprite}@4x.png")
    if not os.path.exists(path):
        path = os.path.join(ICON_DIR, f"{sprite}.png")
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGBA")
    if im.size != (size, size):
        im = im.resize((size, size), Image.NEAREST)
    return im


def paste_icon(base, sprite, xy, size=128):
    im = icon(sprite, size)
    if im is None:
        return False
    base.paste(im, xy, im)
    return True


def new_card():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def footer(d, text):
    d.text((72, H - 92), text, font=font(28), fill=DIM)


# ── 卡 1：问题 ───────────────────────────────────────────────────
def draw_row(img, d, y, items, f_lab, slot=92):
    """一行「图标 + 下方标签」，items = [(sprite, cnt, label)]；slot 可放宽给名字长的行"""
    ICON, SLOT = 62, slot
    x = 92
    for sprite, cnt, label in items:
        if not paste_icon(img, sprite, (x, y), ICON):
            continue
        if cnt and cnt > 1:
            d.text((x + ICON - 18, y - 6), f"×{cnt}", font=font(26), fill=ACCENT2)
        if label:
            f = f_lab
            while d.textlength(label, font=f) > SLOT - 8 and f.size > 15:
                f = font(f.size - 1)
            d.text((x + ICON / 2 - d.textlength(label, font=f) / 2, y + ICON + 12),
                   label, font=f, fill=DIM)
        x += SLOT
    return ICON + 46


def recipe_block(img, d, r, y, rh):
    """一格配方：材料图标 + 名称标签 → 产出图标 + 数量"""
    d.rounded_rectangle([(56, y), (W - 56, y + rh)], radius=22, fill=CARD)
    d.text((88, y + 14), r["name"], font=font(42, True), fill=FG)
    meta = f'{r["lv"]} · {r["time"]}'
    d.text((W - 88 - d.textlength(meta, font=font(30)), y + 24), meta, font=font(30), fill=DIM)

    f_lab = font(23)
    ICON, SLOT = 62, 92
    iy = y + 76
    x = 92
    for sprite, cnt, label in r["mats"]:
        if not paste_icon(img, sprite, (x, iy), ICON):
            continue
        if cnt > 1:
            d.text((x + ICON - 18, iy - 6), f"×{cnt}", font=font(26), fill=ACCENT2)
        lab = label.split("/")[0].split("（")[0]
        f = f_lab
        while d.textlength(lab, font=f) > SLOT - 8 and f.size > 15:
            f = font(f.size - 1)
        d.text((x + ICON / 2 - d.textlength(lab, font=f) / 2, iy + ICON + 12),
               lab, font=f, fill=DIM)
        x += SLOT

    d.text((x + 4, iy + 16), "→", font=font(40), fill=DIM)
    px = x + 58
    if paste_icon(img, r["prod"], (px, iy), ICON):
        d.text((px + ICON - 20, iy - 12), f'×{r["out_n"]}', font=font(36, True), fill=GOOD)

    # 需要容器/流体的配方另起几行。先把「要画几行」量出来，再把富余高度平摊成行距，
    # 这样内容不会被挤在顶上、也不会在中间留一块突兀的空白
    rows = []
    if r.get("water"):
        rows.append(("water", None))
    if r.get("vessels"):
        rows.append(("vessel_note", None))
        rows.append(("vessels", None))
    if r.get("legend"):
        rows.append(("legend", None))
    if not rows:
        return y + rh

    ROW_H = {"water": 74, "vessel_note": 40, "vessels": 108, "legend": 40 * len(r.get("legend") or []) + 20}
    used = (iy - y) + ICON + 46 + sum(ROW_H[k] for k, _ in rows)
    extra = max(0, rh - used) // (len(rows) + 1)

    ny = iy + ICON + 46 + extra
    for kind, _ in rows:
        if kind == "water":
            paste_icon(img, "Item_Pot_Water", (92, ny), 62)
            d.text((176, ny + 16), r["water"], font=font(30), fill=ACCENT2)
        elif kind == "vessel_note":
            d.text((92, ny), r.get("vessel_note", ""), font=font(28), fill=ACCENT2)
        elif kind == "vessels":
            names = r.get("vessel_names") or []
            items = [(s, 0, names[i] if i < len(names) else "") for i, s in enumerate(r["vessels"])]
            draw_row(img, d, ny, items, f_lab, slot=158)
        else:
            yy = ny + 6
            for line in r["legend"]:
                d.text((92, yy), line, font=font(27), fill=(150, 158, 170))
                yy += 40
        ny += ROW_H[kind] + extra
    return y + rh



def block_min_height(r):
    """这条配方至少要多高才画得下：标题 70 + 图标行 62 + 标签 46，
    需要锅具行再加 100，需要额外容器行再加 92"""
    h = 70 + 62 + 46
    if r.get("water"):
        h += 92
    if r.get("vessels"):
        h += 100
    if r.get("legend"):
        h += 40 * len(r["legend"]) + 20
    return h


def recipes_card(out, fname, header_small, header_big, rs, baseline, gap, note_lines, footer_text):
    """baseline = 一行普通配方想要的高度；总高不够/富余时按比例伸缩，让整张卡填满"""
    img, d = new_card()
    d.text((72, 92), header_small, font=font(36), fill=ACCENT2)
    d.text((72, 152), header_big, font=font(64, True), fill=FG)

    top, bottom = 258, H - 132                 # 页脚留白
    avail = bottom - top - gap * (len(rs) - 1)
    note_h = (40 + 46 * len(note_lines)) if note_lines else 0
    avail -= (note_h + gap if note_lines else 0)

    need = sum(block_min_height(r) for r in rs)
    nat = baseline * len(rs)
    target = max(avail, need)                  # 空间富余就撑满，不够就压到最低需求
    scale = target / nat
    heights = [max(block_min_height(r), round(baseline * scale)) for r in rs]
    # 缩放后可能溢出，从最高的那块往下削
    while sum(heights) > avail and max(heights) > max(block_min_height(r) for r in rs):
        i = heights.index(max(heights))
        heights[i] -= 4

    y = top
    for r, h in zip(rs, heights):
        y = recipe_block(img, d, r, y, h) + gap

    if note_lines:
        d.rounded_rectangle([(56, y), (W - 56, y + note_h)], radius=20, fill=(24, 28, 34))
        yy = y + 22
        for line in note_lines:
            d.text((92, yy), line, font=font(30), fill=(206, 212, 222))
            yy += 46
    footer(d, footer_text)
    img.save(os.path.join(out, fname))
