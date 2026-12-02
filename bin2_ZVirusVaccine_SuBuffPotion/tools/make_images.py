#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 bin2_ZVirusVaccine42BETA_S 的工坊预览图与模组海报（可复现）。

用法：
    python3 tools/make_images.py            # 生成 preview.png(256) 与 poster.png(512)
    python3 tools/make_images.py --check    # 只打印现有图片尺寸与规则校验结果

规则来源（docs/workshop_create.sop.md §6 §7）：
  * preview.png 必须是真 PNG、正方形、边长只能 256 或 512、文件 <= 1024000 字节
    （SteamWorkshopItem.validatePreviewImage 的硬性校验，超尺寸直接被拒）
  * poster.png 游戏不校验尺寸，仓库惯例 512x512
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview.png")
POSTER = os.path.join(ROOT, "Contents", "mods", "bin2_ZVirusVaccine42BETA_S", "42", "poster.png")

BG = (18, 24, 30)
PANEL = (28, 38, 46)
ACCENT = (86, 208, 178)
ACCENT2 = (236, 168, 74)
TEXT = (232, 240, 244)

# 中文字体候选（macOS 自带 PingFang；找不到就退回英文标题）
FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


def load_font(size, index=0):
    """按候选顺序找字体；返回 (font, 支持中文与否)。"""
    for path in FONT_CANDIDATES:
        if not os.path.exists(path):
            continue
        try:
            return ImageFont.truetype(path, size, index=index), True
        except Exception:
            continue
    return ImageFont.load_default(), False


def draw_flask(draw, x, y, w, h, fill, outline):
    """画一个锥形瓶：矩形瓶身 + 三角瓶颈 + 瓶内液体。"""
    body_h = int(h * 0.62)
    neck_w = int(w * 0.26)
    neck_h = int(h * 0.30)
    cx = x + w // 2

    # 瓶内液体
    liquid_top = y + int(h * 0.42)
    draw.polygon(
        [
            (cx - neck_w // 2, liquid_top),
            (cx + neck_w // 2, liquid_top),
            (x + w - 4, y + h - 4),
            (x + 4, y + h - 4),
        ],
        fill=fill,
    )
    # 瓶颈
    draw.rectangle([cx - neck_w // 2, y, cx + neck_w // 2, liquid_top], fill=fill)
    # 轮廓
    draw.polygon(
        [
            (cx - neck_w // 2, y),
            (cx + neck_w // 2, y),
            (cx + neck_w // 2, liquid_top),
            (x + w - 4, y + h - 4),
            (x + 4, y + h - 4),
            (cx - neck_w // 2, liquid_top),
        ],
        outline=outline,
        width=max(2, w // 22),
    )
    draw.rectangle(
        [cx - neck_w // 2, y, cx + neck_w // 2, liquid_top + 2],
        outline=outline,
        width=max(2, w // 22),
    )


def build(size, path):
    """按目标尺寸画一张图。256 与 512 各用一套排版，避免小图上字太小。"""
    img = Image.new("RGB", (size, size), BG)
    draw = ImageDraw.Draw(img)

    # 背景面板
    pad = size // 16
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad], radius=size // 22, fill=PANEL, outline=ACCENT, width=max(2, size // 128)
    )

    # 三个瓶子：化学实验台（左）、工作台（中）、成品药剂（右）
    flask_w = int(size * 0.18)
    flask_h = int(size * 0.30)
    base_y = int(size * 0.60)
    xs = [int(size * 0.18), int(size * 0.42), int(size * 0.66)]
    colors = [ACCENT, ACCENT2, (168, 128, 226)]
    for x, c in zip(xs, colors):
        draw_flask(draw, x, base_y - flask_h, flask_w, flask_h, c, TEXT)

    # 标题
    title_size = int(size * 0.085)
    sub_size = int(size * 0.052)
    font, cjk = load_font(title_size)
    sub_font, _ = load_font(sub_size)

    if cjk:
        draw.text((size // 2, int(size * 0.14)), "实验室药剂桥接", font=font, fill=TEXT, anchor="mm")
        draw.text(
            (size // 2, int(size * 0.22)),
            "ZVirusVaccine × SuBuffPotion",
            font=sub_font,
            fill=ACCENT,
            anchor="mm",
        )
    else:
        draw.text((size // 2, int(size * 0.14)), "LAB POTION", font=font, fill=TEXT, anchor="mm")
        draw.text(
            (size // 2, int(size * 0.22)),
            "ZVirusVaccine x SuBuffPotion",
            font=sub_font,
            fill=ACCENT,
            anchor="mm",
        )

    # 底部说明
    foot = "17 RECIPES" if not cjk else "17 条药剂配方"
    draw.text((size // 2, int(size * 0.78)), foot, font=sub_font, fill=TEXT, anchor="mm")
    draw.text((size // 2, int(size * 0.86)), "BUILD 42", font=sub_font, fill=ACCENT2, anchor="mm")

    # 校验后再落盘
    assert img.size[0] == img.size[1], "必须正方形"
    if path == PREVIEW:
        assert img.size[0] in (256, 512), "preview 边长只能是 256 或 512"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, format="PNG", optimize=True)
    size_bytes = os.path.getsize(path)
    assert size_bytes <= 1024000, "文件超过 1024000 字节"
    print("wrote %s  %dx%d  %d bytes" % (os.path.relpath(path, ROOT), img.size[0], img.size[1], size_bytes))


def check():
    """打印现有图片的尺寸与规则校验结果。"""
    for path in (PREVIEW, POSTER):
        if not os.path.exists(path):
            print("MISSING %s" % os.path.relpath(path, ROOT))
            continue
        with Image.open(path) as im:
            w, h = im.size
        nbytes = os.path.getsize(path)
        ok = (w == h) and (w in (256, 512)) and nbytes <= 1024000 and path == PREVIEW
        print(
            "%s  %dx%d  %d bytes  %s"
            % (os.path.relpath(path, ROOT), w, h, nbytes, "OK" if ok else "CHECK")
        )


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        build(256, PREVIEW)
        build(512, POSTER)
