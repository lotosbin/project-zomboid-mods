#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成小红书笔记素材：NPC 招募扩展 0.5.2 —— 4 张图文卡（文案在同目录 文案.md）。

来源（都自己核过）：
  · `bin2_npc_extension/changelog.txt` 版本 0.5.2 段（右键「收编 <名字>」、半径＝沙盒 RecruitRadius、
    子菜单 `[bin2] NPC 招募` 上限 4 条、岗位取 DefaultMode、只服务 player 0、实现在公共层 Context.lua）
  · 模组自带 `Contents/mods/Bin2NPCExtension/42.21/media/lua/shared/Translate/CN/IG_UI.json`
    （`ContextRecruit`＝收编 %1、`ContextRecruitMenu`＝[bin2] NPC 招募、`TabHire`＝收编（附近）…）
  · `Translate/CN/Sandbox.json:20-21` 的 `AllowHostile`（敌对默认不出现）
  · `README.md` 依赖表与"尚未进游戏验证"状态行；离线测试数 48/48、48/48、51/51

★ 红线：正文与卡片都写「右键这条还没人在游戏里点过」；不写"实测可用"。
★ 发稿前置：远端 `GetPublishedFileDetails(3813914438)` 的 `time_updated` 变新（2026-10-09 13:09:25 之后）。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_note_lib as mn  # noqa: E402
from make_note_lib import (  # noqa: E402
    W, H, CARD, FG, DIM, ACCENT, ACCENT2, GOOD,
    font, wrap, paste_icon, new_card, footer,
)

OUT_DEFAULT = os.path.join(HERE, "笔记素材-NPC招募")
# ★★ 版本目录**不写死**（★ 10-24 纪律八）：★ 用引擎的选目录规则算、★ 与游戏加载的一致。
#    ★ NPC 扩展在**另一个仓内目录**下（★ 不是 bin2_b42/Contents/mods/）⇒ 传 mod_dir。
#    ★ 引擎规则本身通用（★ 只看目录名与游戏版本区间、★ 不管是哪个模组）⇒ 不为它另写一份。
#    ★ 当前算出来是 42.21、★ 行为与写死时完全一致。
MOD_INFO = os.path.join(HERE, "..", "..", "bin2_npc_extension",
                        "Contents", "mods", "Bin2NPCExtension",
                        mn.mod_version_dir("Bin2NPCExtension",
                                           "bin2_npc_extension/Contents/mods/Bin2NPCExtension"),
                        "mod.info")
CHANGELOG = os.path.join(HERE, "..", "..", "bin2_npc_extension", "changelog.txt")


def mod_version():
    for path in (MOD_INFO, os.path.join(os.path.dirname(MOD_INFO), "mod.info")):
        try:
            with open(path, encoding="utf-8") as f:
                m = re.search(r"^modversion=(.+)$", f.read(), re.M)
            if m:
                return m.group(1).strip()
        except OSError:
            continue
    try:
        with open(CHANGELOG, encoding="utf-8") as f:
            m = re.search(r"版本 ([\d.]+)", f.read())
        return m.group(1) if m else "?"
    except OSError:
        return "?"


VERSION = mod_version()
FILES = ["1-右键.png", "2-三条路.png", "3-口味与岗位.png", "4-边界.png"]


# ── 卡 1：右键收编（0.5.2 的新东西）─────────────────────────────
def card1(out):
    img, d = new_card()
    d.text((72, 92), "bin2 NPC 招募 · 0.5.2", font=font(36), fill=ACCENT2)
    d.text((72, 152), "对着 NPC 右键，就能收编", font=font(58, True), fill=FG)

    # 模拟右键菜单
    d.rounded_rectangle([(72, 280), (W - 72, 700)], radius=16, fill=(22, 25, 31))
    yy = 300
    for line, color, indent in [
        ("看向地面…", DIM, 0),
        ("[A-LIFE] 指挥这个人", DIM, 0),
        ("    跟随我", DIM, 1),
        ("    在这里待着", DIM, 1),
        ("[bin2] NPC 招募  >", ACCENT2, 0),   # 插在 [A-LIFE] 之后
        ("    收编 老王 (1 m)", (200, 206, 216), 1),
        ("    收编 小李 (3 m)", (200, 206, 216), 1),
        ("    收编 大刘 (5 m)", (200, 206, 216), 1),
    ]:
        d.text((112 + indent * 26, yy), line, font=font(34), fill=color)
        yy += 48

    d.text((72, 720), "条目插在 Project A-Life 自己的 [A-LIFE] 之后，不用滚到菜单最底下。", font=font(28), fill=DIM)
    d.text((72, 762), "半径＝沙盒「招募半径」（默认 6 格）；右键从点中的那格算，面板从脚下算。", font=font(27), fill=DIM)
    d.text((72, 806), "附近 1 人时直接一条「收编 <名字>」；2 人以上才收进子菜单（最多 4 条）。", font=font(26), fill=DIM)

    y = 890
    paste_icon(img, "Item_Money", (92, y), 66)
    for line in wrap(d, "已经雇着的人、被别人雇走的、已经是居民、前哨驻军都不会出现；"
                        "敌人默认也不出现（除非沙盒里把「允许招募敌对 NPC」打开）。", font(29), W - 230):
        d.text((186, y + 6), line, font=font(29), fill=(200, 206, 216))
        y += 42

    yy = 1150
    for line in wrap(d, "以前只有一条路：开面板 → 进「收编（附近）」页签 → 在列表里挑人 —— NPC 在走，可能已经出了半径。",
                     font(27), W - 160):
        d.text((72, yy), line, font=font(27), fill=DIM)
        yy += 38
    footer(d, f"实现：公共层 Context.lua（模组 {VERSION}）")
    img.save(os.path.join(out, FILES[0]))


# ── 卡 2：三条路 ───────────────────────────────────────────────
def card2(out):
    img, d = new_card()
    d.text((72, 92), "bin2 NPC 招募", font=font(36), fill=ACCENT2)
    d.text((72, 152), "招人一共三条路", font=font(62, True), fill=FG)

    y = 300
    blocks = [
        ("①  右键收编（0.5.2 新）", "对着身边的 NPC 右键 → 点「收编 <名字>」。最快，NPC 在走也来得及。", GOOD),
        ("②  面板收编（Ctrl+Alt+N）", "进「收编（附近）」页签会自动扫一遍（也可点「刷新」）→ 左侧选人 → 右下角「收编」。卡片上有阵营、距离、签约金。", ACCENT2),
        ("③  中介派遣（贵）", "直接在面板下单，让 A-Life 在你身边生成一名新的友好 NPC 交给你。", (200, 206, 216)),
    ]
    for title, body, color in blocks:
        lines = wrap(d, body, font(29), W - 200)
        h = 96 + 42 * len(lines)
        d.rounded_rectangle([(56, y), (W - 56, y + h)], radius=20, fill=CARD)
        d.text((92, y + 26), title, font=font(38, True), fill=color)
        yy = y + 78
        for line in lines:
            d.text((92, yy), line, font=font(29), fill=(214, 219, 228))
            yy += 42
        y += h + 26

    d.text((72, y + 10), "快捷键只注册了一个：Ctrl+Alt+N（不进游戏的按键绑定表）。", font=font(28), fill=DIM)
    d.text((72, y + 56), "价格一律服务端重算，客户端改不动；余额不足招不了，退款如实退回。", font=font(28), fill=DIM)
    footer(d, f"入口与译名：模组自带 IG_UI.json（{VERSION}）")
    img.save(os.path.join(out, FILES[1]))


# ── 卡 3：口味与岗位 ───────────────────────────────────────────
def card3(out):
    img, d = new_card()
    d.text((72, 92), "bin2 NPC 招募", font=font(36), fill=ACCENT2)
    d.text((72, 152), "钱从哪来，看你的存档", font=font(58, True), fill=FG)

    d.rounded_rectangle([(56, 276), (W - 56, 700)], radius=22, fill=CARD)
    d.text((92, 304), "一个工坊物品、四个模组：公共层 + 三个口味，按存档选一个", font=font(27), fill=DIM)
    rows = [
        ("配橙子社区经济", "用社区货币", ACCENT2),
        ("配 YeseMarket", "用金币", ACCENT2),
        ("什么都不装", "花原版钞票（Base.Money）", GOOD),
    ]
    yy = 366
    for left, right, color in rows:
        d.text((92, yy), left, font=font(34), fill=FG)
        d.text((560, yy + 4), right, font=font(30), fill=color)
        yy += 76
    d.text((92, 610), "三个口味共用同一份招募内核，各有各的名册但互相查重 ——", font=font(27), fill=DIM)
    d.text((92, 652), "同一个 NPC 不会被两边同时雇走。", font=font(27), fill=DIM)

    d.rounded_rectangle([(56, 736), (W - 56, 1120)], radius=22, fill=CARD)
    d.text((92, 764), "雇来之后", font=font(34, True), fill=ACCENT2)
    yy = 824
    for title, body in [
        ("三个岗位", "跟随 / 守卫 / 交给 Jeem 的居民系统当居民"),
        ("要续日薪", "欠薪会走人；名额有上限"),
        ("会清理", "死亡自动从名册里清掉"),
    ]:
        d.text((92, yy), title, font=font(32), fill=FG)
        d.text((300, yy + 4), body, font=font(29), fill=DIM)
        yy += 92

    footer(d, f"依赖均软挂接、缺了只降级：橙子 / YeseMarket / A-Life / Jeem · {VERSION}")
    img.save(os.path.join(out, FILES[2]))


# ── 卡 4：边界 ─────────────────────────────────────────────────
def card4(out):
    img, d = new_card()
    d.text((72, 92), "bin2 NPC 招募 · 说清边界", font=font(34), fill=ACCENT2)
    d.text((72, 152), "还没人在游戏里点过", font=font(58, True), fill=ACCENT)

    lines = [
        "0.5.2 的右键这一条，只过了离线测试：",
        "三套脚本 48/48、48/48、51/51，不需要开游戏。",
        "",
        "橙子口味早前跑通过基础流程；YeseMarket 和「原版钞票」",
        "两个口味还没进游戏验证过。",
        "",
        "居民会不会真去干基地的活，也没人确认过。",
    ]
    yy = 270
    for text in lines:
        if text:
            d.text((92, yy), text, font=font(31), fill=(214, 219, 228))
        yy += 46

    box_top = yy + 26
    checks = ["① 对着一个中立 NPC 右键 → 看 [A-LIFE] 下面有没有「收编 <名字>」",
              "② 点它 → 看钱扣没扣、人有没有按岗位动起来",
              "控制台里应该且只有一条 context menu entry installed",
              "出现两条、或两个子菜单 → 是我这边的问题，回来说一声"]
    box_bottom = box_top + 96 + 44 * len(checks)
    d.rounded_rectangle([(56, box_top), (W - 56, box_bottom)], radius=22, fill=CARD)
    d.text((92, box_top + 26), "你装上之后，两步就能验", font=font(34, True), fill=ACCENT2)
    yy = box_top + 86
    for line in checks:
        d.text((92, yy), line, font=font(29), fill=(200, 206, 216))
        yy += 44

    d.text((72, 960), "模组：NPC 招募扩展 · 工坊搜 bin2's B42 mods", font=font(31), fill=FG)
    d.text((72, 1010), "条目 3813914438 · 需要 Build 42.20 以上", font=font(29), fill=DIM)
    footer(d, f"版本 {VERSION} · 数据来源见 文案.md 的事实段")
    img.save(os.path.join(out, FILES[3]))


def _generate_to(out):
    card1(out)
    card2(out)
    card3(out)
    card4(out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT_DEFAULT
    os.makedirs(out, exist_ok=True)

    # ★★ 护栏（2026-10-24 加）：**默认输出目录就是已发布留档目录** ⇒ 不带参数跑会直接改发布件。
    #    规则：先生成到临时目录、与留档逐字节比；不一致就拒绝写（exit 2）。
    if os.path.abspath(out) == os.path.abspath(OUT_DEFAULT) and "--force-archive" not in sys.argv:
        import tempfile, shutil
        tmp = tempfile.mkdtemp(prefix="xhs_archive_probe_")
        try:
            _generate_to(tmp)
            diffs = [n for n in FILES
                     if os.path.exists(os.path.join(out, n))
                     and open(os.path.join(tmp, n), 'rb').read() != open(os.path.join(out, n), 'rb').read()]
            if diffs:
                print("✗ 拒绝写入已发布留档目录（%s）：" % os.path.basename(out))
                print("   这次生成的结果与留档里已发布的文件不一致：%s" % "、".join(diffs))
                print("   ⇒ 留档是已发布件，不能被静默改掉。")
                print("   ① 要复现已发布留档 → 先查清差异来源（本文件头部有说明）")
                print("   ② 要生成新版本 → 用另一个生成器并传新目录（别用本文件的默认目录）")
                print("   ③ 确认差异是已知且可接受 → 加 --force-archive 重跑")
                print("      ⚠ --force-archive 会**整份覆盖**留档的 文案.md（含头部标记块与补注）")
                sys.exit(2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    _generate_to(out)

    print(f"已生成 4 张到 {out}（模组版本 {VERSION}）")


if __name__ == "__main__":
    main()
