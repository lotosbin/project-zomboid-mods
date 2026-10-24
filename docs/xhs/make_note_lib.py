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


def out_dir_argv(default, argv=None):
    """★ 从命令行取「输出目录」，★ 但**不把 flag 当成路径**。

    ★ ★★★ 为什么需要它（★ 2026-10-24、★ @哔哩哔哩运营 报的缺陷）：
      · 9 个生成器原本都写 `out = sys.argv[1] if len(sys.argv) > 1 else OUT_DEFAULT`。
      · ⇒ **`--force-archive` 这个 flag 会被 `argv[1]` 当成输出路径** ⇒ ★★ 两个后果：
        ① 护栏的第一个早退（out ≠ 留档目录 ⇒ 放行）先命中 ⇒ **护栏一行都没跑**；
        ② 生成器把成品写进一个**名叫 `--force-archive` 的垃圾目录**（★ exit 0、★ 产物看起来正常）。
      · ⇒ ★★ **护栏自己报错时第 ③ 条印的是「确认差异是已知且可接受 → 加 --force-archive 重跑」**
        ⇒ ★★ **而照这句话按字面执行是【无效的】**：★ out 变成那个 flag、★ 留档根本没被覆盖。

    ★ ★★ 本函数怎么修（★ 关键是**只影响取路径、★ 不动 sys.argv 本身**）：
      · 从 argv 里**跳过所有以 `-` 开头的参数**、★ 取第一个**不是** flag 的当路径；
      · ★ **不把 flag 从 sys.argv 里删掉** —— 因为 `guard_archive()` 靠
        `"--force-archive" in sys.argv` 判断要不要跳过检查（★ 删掉它护栏就看不见了）。
      · ⇒ 跑 `python3 make_note_ask.py --force-archive` 时：★ out ＝ 默认留档目录
        ⇒ 护栏的①不命中、★ ②命中 ⇒ **跳过检查、★ 真的覆盖留档** ⇒ ★ **指示终于有效**。
    """
    if argv is None:
        argv = sys.argv
    for a in argv[1:]:
        if a.startswith('-'):
            continue
        return a
    return default


def _md_published(text):
    """★ 取一篇笔记的【已发布内容】＝（标题段正文, 正文段正文）。

    ★ ★★ 为什么只取这两段（★ 2026-10-24、★ @小红书运营 修护栏时核出）：
      · 已发布留档的 `文案.md` 里有【发布后人工追加的记录层】——★ 标记块、事实订正、
        「发布前待核」的勾选与结论。★ ★★ 那些**不是发布内容**、★ 生成器也产不出来。
      · ⇒ ★★ 拿【全文】逐字节比 ⇒ **恒假判据**（★ 每篇已发布留档都比不过）
      · ⇒ ★★ 而【真正要保护的是发布内容】：★ 玩家在平台上实际看到的那部分
        （★ 标题 ＋ 正文 ＋ 配图）。

    ★ ★★ 返回 None ＝ 文本里找不到那两段 ⇒ ★ 调用方回退到【全文逐字节比】
      （★ 负测里用的就是这种极简文本、★ 回退路径必须保持原行为）。
    """
    lines = text.split("\n")

    def _section(prefix):
        start = None
        for i, l in enumerate(lines):
            if l.strip().startswith(prefix):
                start = i + 1
                break
        if start is None:
            return None
        out = []
        for l in lines[start:]:
            if l.startswith("## "):
                break
            out.append(l)
        while out and out[0].strip() == "":
            out.pop(0)
        while out and out[-1].strip() == "":
            out.pop()
        return "\n".join(out)

    title = _section("## 标题")
    body = _section("## 正文")
    if title is None or body is None:
        return None
    return title, body


def guard_archive(out, out_default, files, generate_to,
                  diff_label="文件", next_gen=None, warns_copy=True):
    """★★ 「已发布留档不许被静默改掉」护栏（★ 共用一份、★ 各篇传自己的文件集与提示）

    ★ ★★ 为什么收敛成一份（★ 纪律八第 ④ 层：★ 「同一个值被几处读、★ 就要几处一起改」）：
      · 收敛前本仓库有 **8 份**几乎一样的实现（★ `make_note.py`／`_rake`／`_paper`／
        `_paperarmor`／`_salt`／`_weld`／`_npc`／`_recruit`）、★ 实为 **4 种写法**
        （`ARCHIVE_FILES` 常量／`FILES + ["文案.md"]`／内联字面量／for 循环）⇒
        ★★ **改了一处不代表还有七处跟上了**。
      · 收敛的验收判据＝**收敛前后的输出逐字节一致**（★ 基线对照、★ 不是「看着对」）。

    ★ ★★ 规则（★ 各篇原本就是这套、★ 收敛不改变它）：
      · 默认输出目录 **就是** 已发布留档目录 ⇒ 不带参数跑会直接改发布件。
      · ⇒ 先生成到**临时目录**、与留档**逐字节**比；不一致就**拒绝写**并 exit 2。
      · `--force-archive` 才跳过这道检查（★ 用于「差异是已知且可接受」的情况）。

    ★ ★★ 参数怎么定的（★ 每篇都不一样、★ 所以做成参数、★ 不为每篇各写一份）：
      · `files`        —— 要比对的文件名列表（★ **只有生成器真的产出的文件才在里面**：
                          `make_note.py` 的 `ARCHIVE_FILES` 含 `文案.md`；
                          `_rake`／`_paper`／`_salt`／`_weld` ＝ `FILES + ["文案.md"]`；
                          ★ `_paperarmor`／`_npc` **不生成** `文案.md` ⇒ 不比对它（★ 那是对的）；
                          `_recruit` ＝ 单张 PNG）。
      · `diff_label`   —— 提示里说「PNG 不一致」还是「文件不一致」（★ `_paperarmor` 用 PNG）。
      · `next_gen`     —— 提示第 ② 条里指名用哪个生成器产新版（★ 不指名就写通用句）。
      · `warns_copy`   —— 要不要印「`--force-archive` 会整份覆盖留档的 文案.md」那行
                        （★ **只有真会覆盖 `文案.md` 的生成器才该印** ⇒ `_paperarmor` 不印）。

    ★ ★★ 不做「差异详情」是有意的：★ 原 8 份都只报文件名、★ 这里保持一致
      （★ 输出逐字节相同是验收判据、★ 改文案就得重采基线）。
    """
    if os.path.abspath(out) != os.path.abspath(out_default):
        return
    if "--force-archive" in sys.argv:
        return

    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="xhs_archive_probe_")
    try:
        generate_to(tmp)
        # ★ ★★ 2026-10-24（★ @小红书运营 修）：★ 差异要【分类】、★ 不能一律当成「不一致」
        #   · published_diffs ＝ **已发布的内容**真的变了（★ 写入会改掉玩家看到的文字/图）⇒ 必须拒
        #   · record_diffs    ＝ 只有【发布后人工追加的记录层】不同（★ 生成器产不出来）⇒ 也要拒
        #     （★ 写入会抹掉那层）★ 但【不能教人加 --force-archive】⇒ ★★ 那会连记录层一起抹
        published_diffs = []
        record_diffs = []
        for n in files:
            a = os.path.join(tmp, n)
            b = os.path.join(out, n)
            if not os.path.exists(a) or not os.path.exists(b):
                continue
            if open(a, 'rb').read() == open(b, 'rb').read():
                continue
            if n.endswith(".md"):
                try:
                    pa = _md_published(open(a, encoding="utf-8").read())
                    pb = _md_published(open(b, encoding="utf-8").read())
                except Exception:
                    pa = pb = None
                if pa is not None and pb is not None:
                    if pa == pb:
                        record_diffs.append(n)
                    else:
                        published_diffs.append(n)
                    continue
            published_diffs.append(n)
        if published_diffs:
            print("✗ 拒绝写入已发布留档目录（%s）：" % os.path.basename(out))
            print("   这次生成的结果与留档里【已发布的内容】不一致（%s）：%s"
                  % (diff_label, "、".join(published_diffs)))
            print("   ⇒ 写入会改掉玩家已经看到的文字/图 ⇒ 留档是已发布件，不能被静默改掉。")
            print("   ① 要复现已发布留档 → 先查清差异来源（本文件头部有说明）")
            if next_gen:
                print("   ② 要生成新版本 → 用 %s 并传新目录" % next_gen)
            else:
                print("   ② 要生成新版本 → 用另一个生成器并传新目录（别用本文件的默认目录）")
            print("   ③ 确认差异是已知且可接受 → 加 --force-archive 重跑")
            if warns_copy:
                print("      ⚠ --force-archive 会**整份覆盖**留档的 文案.md（含头部标记块与补注）")
            sys.exit(2)
        if record_diffs:
            print("✗ 拒绝写入已发布留档目录（%s）：" % os.path.basename(out))
            print("   这次生成的结果与留档【全文】不同、★ 但【已发布的内容】一致：%s"
                  % "、".join(record_diffs))
            print("   ⇒ 留档里还有【发布后人工追加的记录层】（★ 标记块／事实订正／已勾选的待核项）、")
            print("     ★ 生成器产不出来 ⇒ **写入会把那层抹掉** ⇒ 已拒写。")
            if next_gen:
                print("   ★ 要生成下一版 → 用 %s 并传新目录（★ 别用本文件的默认目录）" % next_gen)
            else:
                print("   ★ 要生成下一版 → 用另一个生成器并传新目录（★ 别用本文件的默认目录）")
            print("   ★ ★ 这里【不给 --force-archive 那条路】：★ 那会把记录层一起抹掉。")
            sys.exit(2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
