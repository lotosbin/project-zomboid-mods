#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 bin2_separate_rust 的两张预览图（纯 Pillow 绘制，无需联网）。

  preview.png                                → 工坊物品预览图（256x256）
  Contents/mods/ZBSeparateRust/42.21/poster.png → 模组列表海报（512x512）

尺寸规则来自游戏 `zombie.core.znet.SteamWorkshopItem.validatePreviewImage(Path)` 的字节码：

  1. 必须存在 / 可读 / 不是目录
  2. 文件 <= 1024000 字节
  3. 必须正方形，边长只能是 256 或 512
  4. 必须是 PNG（能被 PNGDecoder 解析）

所以 preview.png 用 256x256，poster.png 用 512x512。

用法：
    python3 make_images.py            # 生成
    python3 make_images.py --check    # 只校验现有图片是否满足规则
"""

from __future__ import annotations

import argparse
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("需要 Pillow：python3 -m pip install pillow", file=sys.stderr)
    raise SystemExit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.dirname(HERE)
MOD_VERSION = os.environ.get("MOD_VERSION", "42.21")
OUT_PREVIEW = os.path.join(ITEM_DIR, "preview.png")
OUT_POSTER = os.path.join(ITEM_DIR, "Contents", "mods", "ZBSeparateRust",
                          MOD_VERSION, "poster.png")

BG = (18, 20, 26)
GRID = (30, 34, 44)
CARD = (28, 32, 42)
FG = (222, 228, 238)
DIM = (130, 140, 158)
BLUE = (74, 144, 226)
GREEN = (108, 190, 120)
ORANGE = (217, 138, 74)
MONO = "Menlo"


def _font(size: int):
    for name in (MONO, "DejaVuSansMono", "Courier New", "monospace"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_image(size: int, path: str) -> None:
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)

    # 细网格
    step = max(16, size // 16)
    for x in range(0, size, step):
        d.line([(x, 0), (x, size)], fill=GRID, width=1)
    for y in range(0, size, step):
        d.line([(0, y), (size, y)], fill=GRID, width=1)

    s = size / 256.0
    pad = int(18 * s)
    card_top = int(52 * s)
    card_h = int(150 * s)
    radius = int(8 * s)

    # 标题
    title_font = _font(int(19 * s))
    d.text((pad, int(22 * s)), "ZBSeparateRust", font=title_font, fill=FG)
    sub_font = _font(int(11 * s))
    d.text((pad, int(38 * s)), "Rust kernel for separate()", font=sub_font, fill=DIM)

    # 终端日志卡片
    d.rounded_rectangle(
        [pad, card_top, size - pad, card_top + card_h],
        radius=radius, fill=CARD, outline=GRID, width=max(1, int(1 * s)),
    )

    log_font = _font(int(10 * s))
    lines = [
        ("javap -c IsoMovingObject", DIM),
        ("  separate()  526 instrs", DIM),
        ("  getNextX x3  tryCastTo x6", ORANGE),
        ("  sqrt x1  acos x1", ORANGE),
        ("", DIM),
        ("rust kernel:", BLUE),
        ("  bit-identical", GREEN),
        ("  300k cases  0 diff", GREEN),
    ]
    y = card_top + int(12 * s)
    for text, color in lines:
        d.text((pad + int(10 * s), y), text, font=log_font, fill=color)
        y += int(15 * s)

    # 底部标签
    badge_font = _font(int(10 * s))
    d.text((pad, size - int(28 * s)), "ZombieBuddy + FFM", font=badge_font, fill=BLUE)
    d.text((size - pad - int(72 * s), size - int(28 * s)), "Build 42", font=badge_font, fill=DIM)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG")
    print(f"wrote {path}  ({size}x{size}, {os.path.getsize(path)} bytes)")


def check() -> None:
    ok = True
    for path, allowed in ((OUT_PREVIEW, {256, 512}), (OUT_POSTER, {256, 512})):
        if not os.path.isfile(path):
            print(f"MISSING {path}")
            ok = False
            continue
        size = os.path.getsize(path)
        with Image.open(path) as im:
            w, h = im.size
        problems = []
        if size > 1024000:
            problems.append(f"file too large: {size}")
        if w != h:
            problems.append(f"not square: {w}x{h}")
        if w not in allowed:
            problems.append(f"bad side length: {w} (must be 256 or 512)")
        if problems:
            ok = False
            print(f"FAIL {path}: " + "; ".join(problems))
        else:
            print(f"ok   {path}  {w}x{h}, {size} bytes")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        check()
    else:
        draw_image(256, OUT_PREVIEW)
        draw_image(512, OUT_POSTER)
