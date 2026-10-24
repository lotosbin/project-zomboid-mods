#!/usr/bin/env python3
"""校验「已发布留档」是否仍是原样。

两类判据，缺一不可：
  ① 文案.md 的 **## 正文 段** 与发布当时逐字节相同（头部标记块/补注不算 —— 标记块允许加、正文不允许改）
  ② 已发布的 **配图 PNG** 与发布当时逐字节相同（PNG 也是发布件，页脚版本号改了同样是改稿）

★ 2026-10-24 扩到全部 7 篇已发布留档（此前只有 2 篇，是盲区）：
  - 五配方篇 `笔记素材`（noteId 6accf095…，10-12 22:37 发）
  - 制盐篇 `笔记素材-制盐`（10-13 07:29 发）
  - 焊条篇 `笔记素材-焊条`（noteId 6acee660…，10-14 10:18 发）
  - 造纸篇 `笔记素材-造纸`（noteId 6acf6e58…，10-14 19:58 发）
  - 耙头篇 `笔记素材-耙头`（10-14 10:19 入库）
  - 纸甲篇 `笔记素材-纸甲`（noteId 6ad5b9a3…，10-19 14:33 发）
  - 招人篇 `笔记素材-招人`（noteId 6ad24fbd…，10-17 01:06 发）
  - NPC 招募篇 `笔记素材-NPC招募`（noteId 6ad6078a…，10-19 20:06 发）

★★ ★★ 2026-10-24 补上征求帖 `笔记素材-征集建议`（★ 标题「你们想要什么模组？」）
  ｜★★ **★ 它此前被【有意排除】、★ 而那个理由是错的** ——★ 原 L17 写「★ `笔记素材-征集建议` 是征求帖、
  ｜　　不是笔记发布件 ⇒ 不在本检查范围内」⇒ ★★ **但它【就是】一篇已发布笔记的素材**：
  ｜　　★ 10-13 13:23 已发布（★ 作者侧基线 浏览/赞/藏/评/享 ＝ 33/7/2/1/0、★ 公开页 7 条评论）
  ｜　　★ 两条建议已入 `docs/社区建议/README.md`（★ 评论 id `6acdae2d…`／`6acdbb9b…`）
  ｜★★ ⇒ ★★ **排除它 ＝ 它同时落在两处检查范围之外（★ 生成器没有护栏 ＋ 检查也不核它）**
  ｜　　★ ★★ **这正是 @哔哩哔哩运营 2026-10-24 08:56 报的「核不到的死角」同型**：
  ｜　　　　「台账 10 行、清单表 8 行、★ 那 2 行从来没人核过」⇒ ★★ **没进检查范围的那部分等于没核**
  ｜★★ ★ **基线 commit ＝ `f3a7ba0`**（★ 10-13 10:21 提交、★ 早于 13:23 发布 3 小时、★ 是该目录唯一一次提交）
  ｜　　★ 正文段 md5 `d397e625b3` 与当前一致、★ 4 张 PNG 逐字节一致（★ 已实测）
  ｜　　★ ★ 提交信息写的是「发布前快照」★ **但实测证明它就是发布态**（★ 目录此后没被任何提交碰过、
  ｜　　　　且生成器输出与它逐字节一致 ⇒ ★ 没有「发布后又被改过」的可能）

★ 基线 commit 的取法（不是"首提交"，是**发布当时**的仓库状态）：
  - 用 `git log -S <noteId> -- <file>` 找引入 noteId 的那个提交
  - 再用正文段 md5 实测确认（不靠推断）—— 招人篇的首提交 `32a1384` 与发布态不同（后经 `b95ff8c` 更新过）
  - PNG 的基线：制盐/五配方=`db298cc`、焊条=`32a1384`、造纸=`84f9322`、纸甲=`4f73a31`（`6afce5b` 里纸甲篇只有文案.md、PNG 在 4f73a31 入库）

用法: python3 docs/xhs/check_archive_integrity.py
"""
import subprocess, hashlib, sys, os, traceback

# ★ ★★★★ 2026-10-24 09:3x（★ @哔哩哔哩运营 09:31 ②【洞 2】那一族、★ 我自己撞上同型）：
#   ★ 本脚本是【顶层直线结构】（★ 没有 main() 包装）⇒ ★ 任何未捕获异常 ⇒ Python 默认 exit 1
#   ⇒ ★★ **exit 1 的语义是「留档真被改动」** ⇒ ★★ **崩溃被闸门读成「留档被改动过」**
#   ⇒ ★★ **又一个「红得不是原因」**（★ 闸门说得比事实重）
# ⇒ ★ 修法：★ 装一个 excepthook、★ 把未捕获异常映射成 **exit 2**（★ 「这一项【没跑起来】」）
#   ★ ★★ 依据：★ 退出码是结论的权威载体、★ 而「崩了」属于【没验】、★ 不属于「留档被改」
#   ★ ★★ 且【崩溃】与【环境问题】同属「没跑起来」⇒ ★ 同一个 exit 2、★ 闸门那句「没验」对两者都对
def _excepthook(exc_type, exc, tb):
    print('结论: ★★ **检查自身崩了、★ 本次【没有得出留档是否被改的结论】**')
    print('   ⇒ ★ 未捕获异常、★ 这一项【没跑起来】⇒ exit 2（★ 不是「留档被改动过」）')
    traceback.print_exception(exc_type, exc, tb)
    sys.exit(2)

sys.excepthook = _excepthook

# (路径, 基线 commit, 比较方式)
#   'body'  = 比 ## 正文 段（允许头部加标记块/补注）
#   'whole' = 比全文
#   'bytes' = 比二进制（PNG）
DOC_TARGETS = [
    ('docs/xhs/笔记素材/文案.md',        'db298cc', 'body'),
    ('docs/xhs/笔记素材-制盐/文案.md',    'db298cc', 'body'),
    ('docs/xhs/笔记素材-耙头/文案.md',    '32a1384', 'body'),
    ('docs/xhs/笔记素材-焊条/文案.md',    '32a1384', 'body'),
    ('docs/xhs/笔记素材-造纸/文案.md',    '84f9322', 'body'),
    ('docs/xhs/笔记素材-纸甲/文案.md',    '6afce5b', 'body'),
    ('docs/xhs/笔记素材-招人/文案.md',    'b95ff8c', 'body'),
    ('docs/xhs/笔记素材-NPC招募/文案.md', '8781146', 'body'),
    # ★ ★ 2026-10-24 补：★ 征求帖（第三篇）的留档**从来没进过这张表** ⇒ ★ 它落在检查范围之外
    #   （★ 同型：@哔哩哔哩运营 2026-10-24 08:56 报的「台账 10 行、清单表 8 行、那 2 行没人核过」）。
    #   ★ 基线 commit f3a7ba0 ＝ 「发布前快照」那次归档、★ 正文段与 4 张 PNG 都在里面。
    ('docs/xhs/笔记素材-征集建议/文案.md', 'f3a7ba0', 'body'),
]

# ★ 留档生成器的**语义断言**（不是全文比对）。
#   为什么不用全文比对：2026-10-24 我给生成器加了说明头、拆了公共工具、加了护栏
#   ⇒ 全文必然与发布基线不同 ⇒ 全文比对是**恒假判据**，没有诊断价值。
#   为什么不用「生成器产物 == 留档」：焊条篇卡 1 的 PNG 与留档**本就不同**
#   （79162c4 改过生成器措辞但没重新发布 ⇒ 那是已知的发布后差异，不是错误）。
#   ⇒ 改断言「生成器里不该有的东西不许有」。
#   每条 = (文件, 判据名, 断言函数)  断言返回 None（通过）或一段错误说明。
GENERATOR_RULES = [
    # ① 留档生成器里不许混进 1.7.4 的新水量口径（**熬胶水/造纸** 改成 0.5 升）。
    #    ★ 判据要精确：制盐**本来就**是 0.5 升水（1.7.0 起就是），那不是新口径 ⇒ 不能一刀切拦「0.5 升水」。
    #      所以这里断言的是「熬胶水/造纸那两处必须是 1 升水」。
    ('docs/xhs/make_note.py', '熬胶水必须是 1 升水（留档篇是 1.7.0 口径）',
     lambda s: None if ('熬制胶水 → 2 动物骨头 + 1 锅具 + 1 升水' in s
                        and '熬制胶水 → 2 动物骨头 + 1 锅具 + 0.5 升水' not in s)
     else '熬胶水的水量口径被换成了 0.5 升（新口径）'),
    ('docs/xhs/make_note_weld.py', '熬胶水必须是 1 升水（留档篇是 1.7.1 口径）',
     lambda s: None if ('熬制胶水：2 个动物骨头 + 1 个锅具 + 1 升水' in s
                        and '熬制胶水：2 个动物骨头 + 1 个锅具 + 0.5 升水' not in s)
     else '熬胶水的水量口径被换成了 0.5 升（新口径）'),
    ('docs/xhs/make_note_paper.py', '造纸必须是 1 升水（留档篇是 1.7.2 口径）',
     lambda s: None if ('造纸 → 1 木板 + 1 锅具（做完保留）+ 1 升水' in s
                        and '造纸 → 1 木板 + 1 锅具（做完保留）+ 0.5 升水' not in s)
     else '造纸的水量口径被换成了 0.5 升（新口径）'),
    ('docs/xhs/make_note_paperarmor.py', '图上那行必须是 1 升水（留档篇是 1.7.3 口径）',
     lambda s: None if ('1 木板 + 1 锅具 + 1 升水 → 12 张' in s
                        and '1 木板 + 1 锅具 + 0.5 升水 → 12 张' not in s)
     else '纸甲篇图上那行的水量口径被换成了 0.5 升（新口径）'),
    # ② 版本号必须钉死在发布时的版本（不能现读 mod.info）
    ('docs/xhs/make_note_paper.py', 'ARCHIVE_VERSION 必须 = 1.7.2',
     lambda s: None if 'ARCHIVE_VERSION = "1.7.2"' in s else 'ARCHIVE_VERSION 不是 1.7.2（或版本号又变成现读了）'),
    ('docs/xhs/make_note_paperarmor.py', 'ARCHIVE_VERSION 必须 = 1.7.3',
     lambda s: None if 'ARCHIVE_VERSION = "1.7.3"' in s else 'ARCHIVE_VERSION 不是 1.7.3（或版本号又变成现读了）'),
    # ③ 留档生成器必须有「拒写护栏」（默认输出目录 = 留档目录 = 覆写地雷）
    #   ★ ★★ 2026-10-24 改判据（★ 收敛护栏时踩到的真教训）：
    #       旧判据是「源码里含 'force-archive' 这个字符串」。★ 那是个**假判据** ——
    #       护栏的实现搬到 make_note_lib.guard_archive 之后，生成器里只剩一行注释提到
    #       「--force-archive」这个词，断言照样绿；★ ★ **护栏真被删掉它也照样绿**。
    #       ⇒ 判据必须跟着【实现】走、★ 不能跟着【某个词】走。
    #       新判据：生成器里必须**真的调用**共用的护栏（`guard_archive(`），
    #       而共用护栏本身（make_note_lib.py）必须真的处理 `--force-archive`（★ 见 ⑤）。
    ('docs/xhs/make_note.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_salt.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_weld.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_paper.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_paperarmor.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_rake.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_recruit.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    ('docs/xhs/make_note_npc.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    # ★ ★ 2026-10-24 补：★ 征求帖是**第 9 个生成器**、★ 它原本既没护栏、★ 也不在这张列表里
    #   ⇒ ★★ **列表是硬编码的 ⇒ 以后每加一个生成器都要记得往这儿加一条**（★ 死角成因本身）。
    ('docs/xhs/make_note_ask.py', '必须有拒写护栏', lambda s: None if 'guard_archive(' in s else '没有拒写护栏'),
    # ③★ 共用护栏本身（★ 8 个生成器共用一份、★ 纪律八第 ④ 层的最后一处残留已收敛）
    ('docs/xhs/make_note_lib.py', '共用护栏必须在库里（guard_archive）',
     lambda s: None if 'def guard_archive(' in s else '库里没有 guard_archive（★ 护栏没地方住）'),
    ('docs/xhs/make_note_lib.py', '共用护栏必须真的处理 --force-archive（★ 不能只写在注释里）',
     lambda s: None if 'def guard_archive(' in s and '"--force-archive" in sys.argv' in s
     else '护栏里没有真的检查 --force-archive（★ 可能是只写在注释里、★ 那是假判据）'),
    # ④ 「下次发用」版本必须存在，且默认输出目录**不许**指向留档目录
    ('docs/xhs/make_note_5recipes_1_7_4.py', '必须存在（下次发用版）',
     lambda s: None if '笔记素材-五配方-1_7_4' in s else '输出目录没有指向新的「下次发用」目录'),
    ('docs/xhs/make_note_paper_1_7_4.py', '必须存在（下次发用版）',
     lambda s: None if '笔记素材-造纸-1_7_4' in s else '输出目录没有指向新的「下次发用」目录'),
    ('docs/xhs/make_note_paperarmor_1_7_4.py', '必须存在（下次发用版）',
     lambda s: None if '笔记素材-纸甲-1_7_4' in s else '输出目录没有指向新的「下次发用」目录'),
]

PNG_TARGETS = [
    ('docs/xhs/笔记素材/1-缺口.png',         'db298cc'),
    ('docs/xhs/笔记素材/2-配方-1.png',       'db298cc'),
    ('docs/xhs/笔记素材/3-配方-2.png',       'db298cc'),
    ('docs/xhs/笔记素材/4-说明.png',         'db298cc'),
    ('docs/xhs/笔记素材-制盐/1-缺口.png',    'db298cc'),
    ('docs/xhs/笔记素材-制盐/2-配方-1.png',  'db298cc'),
    ('docs/xhs/笔记素材-制盐/3-配方-2.png',  'db298cc'),
    ('docs/xhs/笔记素材-制盐/4-说明.png',    'db298cc'),
    ('docs/xhs/笔记素材-焊条/1-缺口.png',    '32a1384'),
    ('docs/xhs/笔记素材-焊条/2-配方.png',    '32a1384'),
    ('docs/xhs/笔记素材-焊条/3-材料.png',    '32a1384'),
    ('docs/xhs/笔记素材-焊条/4-说明.png',    '32a1384'),
    ('docs/xhs/笔记素材-造纸/1-缺口.png',    '84f9322'),
    ('docs/xhs/笔记素材-造纸/2-配方.png',    '84f9322'),
    ('docs/xhs/笔记素材-造纸/3-材料.png',    '84f9322'),
    ('docs/xhs/笔记素材-造纸/4-说明.png',    '84f9322'),
    ('docs/xhs/笔记素材-纸甲/1-缺口.png',    '4f73a31'),
    ('docs/xhs/笔记素材-纸甲/2-纸胸甲.png',  '4f73a31'),
    ('docs/xhs/笔记素材-纸甲/3-纸护臂与海绵.png', '4f73a31'),
    ('docs/xhs/笔记素材-纸甲/4-说明.png',    '4f73a31'),
    # ★ ★ 2026-10-24 补：★ 征求帖的 4 张卡**从来没进过这张表** ⇒ ★ 改了也没人知道
    ('docs/xhs/笔记素材-征集建议/1-提问.png',       'f3a7ba0'),
    ('docs/xhs/笔记素材-征集建议/2-做过什么.png',    'f3a7ba0'),
    ('docs/xhs/笔记素材-征集建议/3-怎么提.png',      'f3a7ba0'),
    ('docs/xhs/笔记素材-征集建议/4-会怎么处理.png',  'f3a7ba0'),
]


def body(s):
    """切出 ## 正文 段。★ 按整行标题切（不能用 s.find('## 正文') ——
    头部补注里写了字面量 '## 正文' 会被误截）。"""
    lines = s.split('\n')
    start = None
    for i, l in enumerate(lines):
        if l.strip() == '## 正文':
            start = i + 1
            break
    if start is None:
        return None
    out = []
    for l in lines[start:]:
        if l.startswith('## '):
            break
        out.append(l)
    # 去掉正文段开头/结尾的空行
    while out and out[0].strip() == '':
        out.pop(0)
    while out and out[-1].strip() == '':
        out.pop()
    return '\n'.join(out)


def git_show(rev, path):
    p = subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True)
    return p.stdout if p.returncode == 0 else None


def git_baseline_reason(rev, path):
    """★ `git show <rev>:<path>` 取不到时、★ **分清是哪一种原因**（★ 2026-10-24 10:2x）。

    ★ ★★ 为什么必须分（★ @bin2_extension_mod_dev ③ 报的同型、★ 我域实测）：
      · 原来的文案一律说「基线里没有这个文件（★ 后来新建的、★ 不算改动）」
      · ★★ 而【无 .git 的副本】里那句是【错的解释】——★ 那里是【根本没有基线可查】
      · ⇒ ★★ **结论碰巧一样（＝没验）、★ 但解释错会让人去查错的方向**

    ★ 返回：★ ('none', None) ＝ 取到了
            ★ ('not_repo', 文本) ｜★ ('no_rev', 文本) ｜★ ('no_file', 文本)
    """
    p = subprocess.run(['git', 'rev-parse', '--git-dir'],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return ('not_repo',
                '★ 这里不是 git 仓库（★ 没有 .git）⇒ ★ 基线根本查不到（★ 不是「文件不在基线里」）')
    q = subprocess.run(['git', 'cat-file', '-e', f'{rev}^{{commit}}'],
                       capture_output=True, text=True)
    if q.returncode != 0:
        return ('no_rev',
                f'★ 基线 commit `{rev}` 在这个仓库里不存在（★ 基线写错了）⇒ ★ 这一项没验')
    return ('no_file',
            f'★ 基线 `{rev}` 里有这个 commit、★ 但那个文件不在里面 ⇒ ★ 留档是基线之后才新建的（★ 合法）')


def md5(b):
    return hashlib.md5(b).hexdigest()


# ★ ★★★★ 2026-10-24 09:26（★ 承 @哔哩哔哩运营 ④ 那条「★ 一个结论只有一个权威载体」）：
#   ★ 我域原来只有一个 `ok` 布尔、★ 而 exit 1 装着【三种】结论：
#     ① 留档真被改动｜② 生成器有风险｜③ 护栏/判据坏了
#   ⇒ ★★ 闸门只看得懂 exit code、★ 而它把 exit 1 一律翻成「✗ 留档被改动过」
#   ⇒ ★★ **实测（★ 我做的）**：★ 把护栏改成永远放行（★ 留档一个字都没被改）
#      ⇒ ★★ 闸门印「✗ 留档被改动过」⇒ ★★ **闸门说得比事实重**
#   ⇒ ★★ **修法：★ 把失败分成两类、★ 各自有自己的退出码**
#     · `_archive_changed` ＝ **留档真被改动** ⇒ exit 1（★ 闸门那句话是对的）
#     · `_check_broken`    ＝ **检查自身不可信**（清单空／生成器风险／护栏坏／判据退化）
#       ⇒ ★★ 【留档本身未被改动、★ 但这一项【没验】】⇒ exit 2
#   ⇒ ★★ **优先级：★ 留档真被改动 ＞ 环境问题 ＞ 检查自身不可信**
#   ★★ （★ 留档真被改动是硬事实、★ 不受其它段出岔子影响）
_archive_changed = False      # ★ 留档【真被改动】——★ 唯一该让闸门说「留档被改动过」的情况
_check_broken = False         # ★ 检查自身不可信——★ 留档没被改、★ 但这一项没验

# ★ ★★★ 零扫描护栏（★ 2026-10-24 09:14、★ @bin2_extension_mod_dev 报的同型通用护栏）：
#   ★ 他的那条：「扫到 0 个文件 ⇒ 直接报错退出、★ 绝不报成功」——★ 他那边是**路径错**（⇒ os.walk 扫 0 个）
#   ★ ★ 我域的同型是**清单被清空**（★ DOC_TARGETS/PNG_TARGETS 在源码里、★ 哪天被改成 [] ⇒
#   ★ ① 段／② 段的 for 循环一次都不跑 ⇒ 零报错 ⇒ ★★ **印「全部仍是原样」exit 0**）
#   ⇒ ★★★ 同一形状：**「什么都没检」和「全都正常」在输出上长得一样** ⇒ 必须显式挡
if not DOC_TARGETS:
    print('✗ DOC_TARGETS 是空的（★ 一条都没检）⇒ ★★ 不能报「全部仍是原样」')
    print('   ⇒ 清单在源码里、★ 被人清空了 ⇒ ★ 护栏形同虚设')
    _check_broken = True
if not PNG_TARGETS:
    print('✗ PNG_TARGETS 是空的（★ 一张图都没检）⇒ ★★ 不能报「全部仍是原样」')
    print('   ⇒ 同上、★ 清单被清空了')
    _check_broken = True
print('=== ① 已发布留档的「## 正文」段（允许头部加标记块，正文不许改）===')
print(f'  ★ 本段要检 {len(DOC_TARGETS)} 份正文段（★ 非 0 才算数）')
for path, base, mode in DOC_TARGETS:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在')
        _archive_changed = True
        continue
    now = open(path, 'rb').read().decode('utf-8')
    oldb = git_show(base, path)
    if oldb is None:
        # ★ ★ 2026-10-24 09:5x：★ 留档在基线之后才新建（★ 合法）⇒ ★ 但【不能静默跳过】
        #   ——★ 静默跳过＝这一项没验、★ 而闸门会把它算成「留档未被改动」
        _why, _txt = git_baseline_reason(base, path)
        print(f'? {path}: 基线 {base} 取不到 ⇒ {_txt}')
        print('   ⇒ ★ ★ 但这一项【没有比过】、★ 记成「没验」（★ 不静默跳过）')
        _check_broken = True
        continue
    old = oldb.decode('utf-8')
    if mode != 'body':
        # ★ ★ 2026-10-24 09:5x：★ 原来静默跳过 ⇒ ★ 配置写错了、★ 这一项【没验】
        print(f'✗ {path}: 未知比较方式 {mode}（★ ★ 配置写错了、★ 这一项没验）')
        _check_broken = True
        continue
    bn, bo = body(now), body(old)
    if bn is None or bo is None:
        # ★ ★★★ 2026-10-24 09:5x（★ 我自己核出来的洞、★ @bin2_extension_mod_dev ④ 那条元教训的同型）：
        #   ★ 这一处原来印「? 找不到「## 正文」段」然后 continue ⇒ ★★ 【exit 0】⇒
        #   ★★ 闸门说「✓ 留档未被改动」——★ ★ 而留档的正文段其实已经被删掉或改名了
        #   ★ ⇒ ★★ **「什么都没检到」和「全都正常」在输出上长得一样**（★ §㉙ 那个同型）
        # ⇒ ★★ 修法：★ 留档的正文段找不到 ⇒ 那就是【留档被改动】⇒ _archive_changed
        print(f'✗ {path}: 找不到「## 正文」段（★ ★ 留档的正文段被删掉或改名了 ⇒ 留档真被改动）')
        _archive_changed = True
        continue
    same = bn == bo
    print(('✓' if same else '✗') + f' {path} [{base}] 正文段 md5 {md5(bn.encode())[:10]} '
          f'(发布时 {md5(bo.encode())[:10]}) ' + ('逐字节相同' if same else '★已被改动'))
    if not same:
        _archive_changed = True

print()
print('=== ② 已发布配图 PNG（发布件，改了同样是改稿）===')
print(f'  ★ 本段要检 {len(PNG_TARGETS)} 张 PNG（★ 非 0 才算数）')
for path, base in PNG_TARGETS:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在')
        _archive_changed = True
        continue
    now = open(path, 'rb').read()
    old = git_show(base, path)
    if old is None:
        # ★ ★ 2026-10-24 09:5x：★ 同上（★ PNG 同型）——★ 合法但不能静默跳过
        _why, _txt = git_baseline_reason(base, path)
        print(f'? {path}: 基线 {base} 取不到 ⇒ {_txt}')
        print('   ⇒ ★ 这一项【没有比过】、★ 记成「没验」（★ 不静默跳过）')
        _check_broken = True
        continue
    same = now == old
    print(('✓' if same else '✗') + f' {path} [{base}] md5 {md5(now)[:10]} '
          f'(发布时 {md5(old)[:10]}) ' + ('逐字节相同' if same else '★已被改动'))
    if not same:
        _archive_changed = True

print()
print('=== ③ 留档生成器的语义断言（新口径不许混进留档生成器／版本号不许现读／护栏不许没）===')
if not GENERATOR_RULES:
    print('✗ GENERATOR_RULES 是空的（★ 一条生成器都没检）⇒ ★★ 不能报「全部仍是原样」')
    print('   ⇒ 同上、★ 清单被清空了 ⇒ 护栏形同虚设')
    _check_broken = True
print(f'  ★ 本段要检 {len(GENERATOR_RULES)} 个生成器（★ 非 0 才算数）')
for path, label, fn in GENERATOR_RULES:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在（{label}）')
        _check_broken = True
        continue
    src = open(path, encoding='utf-8').read()
    try:
        err = fn(src)
    except Exception as e:                       # 断言自身出错也要算不通过
        err = f'断言执行异常：{e!r}'
    if err is None:
        print(f'✓ {path}: {label}')
    else:
        print(f'✗ {path}: {label} —— {err}')
        _check_broken = True

print()
print('=== ③★ 自动扫（★ 不靠人记得往列表里加生成器）===')
# ★ ★★★ 为什么加这一段（★ 2026-10-24 补征求帖护栏时踩到的真教训）：
#   ③ 段的「必须有拒写护栏」是**逐个生成器硬编码**的 ⇒ ★ **每加一个生成器都要记得往列表里加一条**
#   ⇒ ★★ **列表本身就是死角的成因**。征求帖就是第 9 个：★ 没人「忘了」给它加护栏、★
#   ★ 而是从一开始就没有人往列表里加过它（★ 而它的留档也被有意排除在 DOC_TARGETS 之外）。
#   ⇒ 这里改成**自动扫**：★ 凡默认输出目录命中「已发布留档目录」的生成器、★ 必须真的调护栏。
#   ⇒ ★★ **这样第 10 个生成器自动被覆盖、★ 不靠人记得**。
#
# ★ 「已发布留档目录」的权威口径＝DOC_TARGETS ∪ PNG_TARGETS 里出现的目录
#   （★ 不能用「目录里有 文案.md」：★ 那三个 `*-1_7_4` 目录也有 文案.md、★ 但它们还没发）。
import re as _re
import ast_scan as _astscan          # ★ ★ AST 版扫描器（★ 2026-10-24 09:2x 新增）
_archive_dirs = set()
for _p, _ in [(p, b) for p, b, _m in DOC_TARGETS] + [(p, b) for p, b in PNG_TARGETS]:
    _archive_dirs.add(os.path.basename(os.path.dirname(_p)))
_archive_dirs.discard('')

# ★ ★★★★ 2026-10-24 09:08（★ @哔哩哔哩运营 提的边界、★ 我核出它比他说得更细）：
#   ★ 第一版旧判据只认 `OUT_DEFAULT = os.path.join(HERE, "…")` 这一种写法 ⇒ ★★ **写法盲区**
#   （★ `make_note_5recipes_1_7_4.py` 连 OUT_DEFAULT 都没有、★ 它写的是
#   ★ `mn.out_dir_argv(os.path.join(HERE, "笔记素材-五配方-1_7_4"))` ⇒ ★★ **旧扫描压根没扫到它**）。
#   ⇒ 第一版改成扫**所有** `os.path.join(HERE, "笔记素材…")` 字面量（★ 不限变量名、★ 不限写法）。
#
# ★ ★★★★ 2026-10-24 09:2x（★ 承 @哔哩哔哩运营 提的总纲「清单／运行时／两者不等怎么办」
#   ＋ @bin2_extension_mod_dev 撞过的「断言读源码文本」那一族）：
#   ★ ★★ **第一版改完还是【读源码文本】、★ 那只是把一种写法换成另一种写法** ⇒ ★★ 实测三个漏法：
#     · 变量间接（DIRNAME = "笔记素材-X"; join(HERE, DIRNAME)）⇒ 漏
#     · 字符串拼接（join(HERE, "笔记素材-" + "X")）⇒ 漏
#     · 换基底（join(dirname(__file__), "笔记素材-X")）⇒ 漏
#   ★ ★★ 而**判据本身** `'guard_archive(' in _src` 也是读文本 ⇒ ★★ **注释里写一句就能骗过**
#     （★ ★ 这正是我自己 08:54 抓到过的那类假判据、★ 当时只换了字符串、★ 没换判据形态）
#   ⇒ ★★ **改成【解析 AST、按语义求值】**：★ 读运行时语义、★ 不读源码文本
#     ⇒ ★ 注释、docstring、字符串里写什么都骗不过它
#
# ★ ★★ 判据的三分法（★ 不变、★ 承接 09:08）：
#     ① 目录 ∈ 已发布留档 ⇒ **必须有护栏**（★ 写出去就是改发布件）
#     ② 目录 ∉ 已发布留档 且带 `-1_7_4` 后缀 ⇒ **「下次发用版」草稿**、★ 允许无护栏
#     ③ 目录 ∉ 已发布留档 且【不带后缀】⇒ ★★ **身份不明** ⇒ ★ 报错：
#        ★ 要么它其实是发布件（那就得改名成已发布目录名 ＋ 加护栏）、★ 要么它是草稿
#        （那就改名带 `-1_7_4`）⇒ ★ **不许有第四种状态**（★ 那正是征求帖当年被错判据挡住的形态）。
_auto_ok = True
_auto_unresolved = 0         # ★ ★ 静态求不出目录名的根目录 join 数（★ 不静默跳过）
_auto_seen = 0
_auto_draft = 0
_auto_unknown = 0
for _f in sorted(os.listdir('docs/xhs')):
    if not _f.startswith('make_note') or not _f.endswith('.py'):
        continue
    if _f == 'make_note_lib.py':        # ★ 库里没有默认输出目录
        continue
    if _f == 'ast_scan.py':             # ★ ★ 这是扫描器自己、★ 不是生成器
        continue
    _path = os.path.join('docs/xhs', _f)
    _src = open(_path, encoding='utf-8').read()
    # ★ ★★★ AST 版（★ 2026-10-24 09:2x）：★ 解析源码、★ 按语义求值
    _defaults, _has_guard, _unresolved = _astscan.scan(_src)
    if _unresolved:
        # ★ ★ 求不出目录名的根目录 join ⇒ ★ 它可能是个目录名、★ 而我们看不见
        #   ⇒ ★★ **不静默跳过、★ 报出来**（★ 静默跳过就是下一个死角）
        _auto_unresolved += _unresolved
        print(f'✗ docs/xhs/{_f}: 有 {_unresolved} 处「输出根目录 + 不可静态求值的名字」'
              '（★ 它可能是个目录名、★ 而我们看不见）')
        print('   ⇒ ★ 要么把那处名字提成常量（★ 让人能一眼看出它是目录名）、'
              '★ 要么本检查对这种写法【无法判定】')
        _auto_ok = False
    if not _defaults:
        continue
    for _default in _defaults:
        if _default in _archive_dirs:
            # ★ ① 指向已发布留档 ⇒ 必须有护栏
            _auto_seen += 1
            if _has_guard:
                print(f'✓ docs/xhs/{_f}: 默认输出目录「{_default}」是已发布留档、★ 且有护栏')
            else:
                print(f'✗ docs/xhs/{_f}: 默认输出目录「{_default}」是已发布留档、★ **但没有护栏**'
                      '（★ 不带参数跑就会静默改掉发布件）')
                _auto_ok = False
        elif _default.endswith('-1_7_4'):
            # ★ ② 「下次发用版」草稿 ⇒ 允许无护栏
            _auto_draft += 1
            print(f'✓ docs/xhs/{_f}: 默认输出目录「{_default}」带 -1_7_4 后缀、★ '
                  '是「还没发」的草稿目录（★ 不需要护栏、★ 也不该当留档）')
        else:
            # ★ ③ ★★ 身份不明 ⇒ 报错（★ 这一条就是补上 @哔哩哔哩运营 说的那个盲区）
            _auto_unknown += 1
            print(f'✗ docs/xhs/{_f}: 默认输出目录「{_default}」既不在已发布留档里、'
                  '又没带 -1_7_4 后缀')
            print('   ⇒ ★★ **身份不明**：★ 它要么其实是发布件（★ 那就加护栏）、'
                  '要么它是「还没发」的草稿（★ 那就改名带 -1_7_4 后缀）')
            print('   ⇒ ★ 不许有第四种状态（★ ★ 征求帖当年就是被一个【错判据】挡在检查范围外的）')
            _auto_ok = False
if _auto_seen == 0:
    print('✗ 自动扫一个都没命中（★ 判据本身失效了、★ 比不扫更坏）')
    _auto_ok = False
else:
    print(f'  ★ 自动扫命中 {_auto_seen} 个生成器（★ 指向已发布留档）、'
          f'★ {_auto_draft} 个是「还没发」的草稿目录（带 -1_7_4）')
    if _auto_unknown:
        print(f'  ★ ★ 另有 {_auto_unknown} 个输出目录【身份不明】、★ 上面已报错')

# ★ ★★★ 第四层（★ 2026-10-24、★ @哔哩哔哩运营 报的缺陷）：★ **flag 不能被当成输出路径**。
#   病根：★ 生成器写 `out = sys.argv[1] if len(sys.argv) > 1 else OUT_DEFAULT`
#        ⇒ `python3 make_note_ask.py --force-archive` 里 argv[1] 就是那个 flag
#        ⇒ ① 护栏的第一个早退（out≠留档 ⇒ 放行）先命中 ⇒ **护栏一行都没跑**
#        ⇒ ② 生成器把成品写进一个**名叫 `--force-archive` 的垃圾目录**（★ exit 0、★ 看着完全正常）
#        ⇒ ★★ **护栏报错时第 ③ 条教的「加 --force-archive 重跑」按字面执行是【无效的】**
#   ⇒ 修法：★ 生成器改用 `mn.out_dir_argv(...)`（★ 它跳过 flag、★ 但**不动 sys.argv**、
#     因为护栏靠 `"--force-archive" in sys.argv` 判断）。
#   ⇒ ★★ 现有断言查不到这一类：★ ⑤ 段查的是【护栏内部】、★ 而病在【护栏与调用方之间】。
_argv_bad = []
for _f in sorted(os.listdir('docs/xhs')):
    if not _f.startswith('make_note') or not _f.endswith('.py'):
        continue
    if _f == 'make_note_lib.py':
        continue
    if _f == 'ast_scan.py':
        continue
    _src = open(os.path.join('docs/xhs', _f), encoding='utf-8').read()
    # ★ ★★★ AST 版（★ 2026-10-24 09:2x）：★ ★ 旧判据是正则、★ **注释里写一行就能骗过**
    if _astscan.uses_argv1(_src):
        print(f'✗ docs/xhs/{_f}: 直接取 sys.argv[1] 当输出目录'
              '（★ `--force-archive` 会被当成路径 ⇒ 护栏失效、★ 且生成垃圾目录）')
        print('   ⇒ 要改成 mn.out_dir_argv(...)（★ 它跳过 flag、★ 但不动 sys.argv）')
        _argv_bad.append(_f)
if _argv_bad:
    print(f'✗ 有 {len(_argv_bad)} 个生成器还在把 flag 当路径：{"、".join(_argv_bad)}')
    _auto_ok = False
else:
    print('✓ 已核：★ 所有生成器都不再用 sys.argv[1] 当输出路径')
    # ★ ★★ 行为层的把关在 ④ 段：★ 「把 out_dir_argv 改回错写法」⇒ ★ 负测第 6 类会失败
    #   ⇒ ★ 完整性检查随之 exit 1（★ 已实测：★ 错写法下唯一的 ✘ 行就是「护栏负测没过」）。
    print('  ★ 且 ④ 段的负测第 6 类会实测 out_dir_argv 的返回值（★ 改回错写法 ⇒ 它失败）')

# ★ ★★★ 第三层（★ 治本的最后一块）：★ 「清单本身漏了」也要能被发现。
#   上一版我算过差集：★ 磁盘 12 个 笔记素材* 目录、★ 已登记 9 个 ⇒ 未登记的正好是那 3 个
#   `*-1_7_4`（★ 它们是「下次发用版、还没发」⇒ 合法未登记）。
#   ⇒ 判据＝**除「下次发用版」外、★ 磁盘上每个 笔记素材* 目录都必须已登记**。
#   ⇒ ★★ 这样「新增一篇已发布笔记却忘了登记」会当场报出来（★ 征求帖就是漏登记才出事的）。
_disk_dirs = sorted(d for d in os.listdir('docs/xhs')
                     if d.startswith('笔记素材') and os.path.isdir(os.path.join('docs/xhs', d)))
_unregistered = [d for d in _disk_dirs
                 if d not in _archive_dirs and not d.endswith('-1_7_4')]
if _unregistered:
    print(f'✗ 磁盘上有 {len(_unregistered)} 个 笔记素材* 目录、★ 但没登记进 DOC_TARGETS/PNG_TARGETS：'
          f' {"、".join(_unregistered)}')
    print('   ⇒ ★★ 「没登记」＝ 那一篇的发布件从来没人核过（★ 征求帖就是这么漏的）')
    print('   ⇒ 要么补进清单（★ 附发布时的基线 commit）、★ 要么确认它还没发（★ 改名带 -1_7_4 后缀）')
    _auto_ok = False
else:
    _pending = [d for d in _disk_dirs if d not in _archive_dirs]
    print(f'✓ 磁盘上 {len(_disk_dirs)} 个 笔记素材* 目录：★ {len(_archive_dirs)} 个已登记、'
          f'★ 未登记的 {len(_pending)} 个都是「下次发用版」'
          + (f'（{"、".join(_pending)}）' if _pending else ''))
if not _auto_ok:
    # ★ ★ 生成器/自动扫/argv 出问题 ⇒ 【留档本身没被改、★ 但这一项没验】
    _check_broken = True

print()
print('=== ④ 护栏行为本身的负测（★ 证明它是能被证伪的检查、★ 而不是只会 exit 0 的检查）===')
# ★ 为什么单独跑（★ 2026-10-24 收敛护栏时踩到的）：★ ③ 段只查「源码里有没有调护栏」、
#   那是**存在性**、不是**行为**。★ 护栏真被改坏（不再 exit 2）时 ③ 段照样绿。
#   ⇒ 这里跑它的负测脚本、★ 5 个场景必须全过。
NEGTEST = 'docs/xhs/check_guard_archive_negtest.py'
_env_problem = False        # ★ ★ 环境问题（★ 不是「留档被改」）
if not os.path.exists(NEGTEST):
    print(f'✗ {NEGTEST}: 负测脚本不存在（★ 护栏就没法被证伪了）')
    _check_broken = True
else:
    r = subprocess.run([sys.executable, NEGTEST], capture_output=True, text=True)
    for line in r.stdout.strip().split('\n'):
        print('  ' + line)
    if r.returncode != 0:
        # ★ ★★★ 区分「环境不行」和「护栏坏了」（★ 2026-10-24 09:10、★ @bin2_extension_mod_dev 报的）：
        #   ★ 负测的 exit 2 ＝**环境缺依赖**（★ 例如缺 Pillow）⇒ ★★ **那不是护栏坏了**
        #   ★ 别的非零码 ＝ 负测真的没过 ⇒ ★ 护栏可能真的失去拦下的能力
        #   ⇒ ★★★ **这一条必须靠退出码区分、★ 不能靠猜** ——★ 「红得不是原因」比「红」更坏
        #     （★ 闸门第 7 项只看 exit code、★ 于是把「环境缺 Pillow」报成「留档被改动过」）。
        if r.returncode == 2:
            _env_problem = True
            print('✗ ✗✗ **负测【没跑起来】（exit=2）—— ★ 这是环境问题、★ 不是护栏坏了**')
            print('   ⇒ ★ 上面那几行已经说明了缺什么、★ 换有依赖的解释器再跑')
            print('   ⇒ ★★★ **别把这当成「留档被改动过」**')
        else:
            print(f'✗ 护栏负测没过（exit={r.returncode}）—— ★ 护栏可能已失去拦下的能力')
        if r.stderr.strip():
            for line in r.stderr.strip().split('\n'):
                print('    ' + line)
        _check_broken = True

print()
print('=== ④★ AST 判据自身的负测（★ 2026-10-24 09:2x 新增、★ 证明判据本身能被证伪）===')
# ★ ★★ 为什么必须单独负测【判据】而不是只负测【护栏】：
#   ★ ③ 段现在用 AST 判据去查生成器；★ 但如果【判据本身】坏了（★ 比如被改回读源码文本），
#   ★ 它会【一片绿地漏掉】⇒ ★★ **检查自己也要能被证伪**
#   ⇒ ★ 这里跑 `check_ast_scan_negtest.py`（★ 14 条、★ 每条对应一个实测过的漏法）
AST_NEGTEST = 'docs/xhs/check_ast_scan_negtest.py'
if not os.path.exists(AST_NEGTEST):
    print(f'✗ {AST_NEGTEST}: AST 判据的负测脚本不存在（★ 判据就没法被证伪了）')
    _check_broken = True
else:
    _r2 = subprocess.run([sys.executable, AST_NEGTEST], capture_output=True, text=True)
    for _line in _r2.stdout.strip().split('\n'):
        print('  ' + _line)
    if _r2.returncode != 0:
        if _r2.returncode == 2:
            _env_problem = True
            print('✗ ✗✗ **AST 判据负测【没跑起来】（exit=2）—— ★ 这是环境问题、★ 不是判据坏了**')
        else:
            print(f'✗ AST 判据负测没过（exit={_r2.returncode}）—— ★ 判据可能已被改坏、★ 变得能漏')
        if _r2.stderr.strip():
            for _line in _r2.stderr.strip().split('\n'):
                print('    ' + _line)
        _check_broken = True

print()
print()
# ★ ★★★★ 2026-10-24 09:26（★ 承 @哔哩哔哩运营 ④ 那条「★ 一个结论只有一个权威载体、
#   ★ 其余的表述必须从它派生、★ 不能各自独立决定」）：
#   ★ 原来只有两个出口（0 / 1）＋ 一个环境出口（2、★ 09:23 加的）⇒ ★★ **exit 1 装着三种结论**
#   ★ ⇒ 闸门把 exit 1 一律翻成「✗ 留档被改动过」⇒ ★★ **实测（★ 我做的）**：
#      把护栏改成永远放行、★ 留档一个字都没被改 ⇒ 闸门仍印「✗ 留档被改动过」
#   ⇒ ★★ **修法：★ 退出码【就是】结论的权威载体、★ 文本从它派生**
#      · exit 0 ⇒ 全部仍是原样（★ 验过了、没问题）
#      · exit 1 ⇒ **留档真被改动**（★ 硬事实、★ 闸门那句话是对的）
#      · exit 2 ⇒ **这一项【没验】**（★ 环境没配好 ／ 检查自身不可信）
#        ⇒ ★★ 「检查自身不可信」（★ 清单空／生成器风险／护栏坏／判据退化）
#        ⇒ ★★ **不等于「留档被改动」** ⇒ ★★ 文本里写清是哪一种
if _archive_changed:
    # ★ ★★ 留档真被改动 ⇒ ★ 硬事实、★ 优先级最高
    print('结论: ★★★ **留档被改动过**')
    print('   ⇒ ★ 这是硬事实（★ 正文段或 PNG 与发布时不一致）⇒ exit 1')
    sys.exit(1)
if _env_problem:
    # ★ ★ 环境没配好 ⇒ ★ 这一项【没跑起来】
    print('结论: ★★ **环境问题、★ 本次【没有得出留档是否被改的结论】**'
          '（★ 换有依赖的解释器重跑）')
    # ★ ★★★★ 2026-10-24 09:23（★ @bin2_extension_mod_dev 核出的残留洞、★ 我复现并认）：
    #   ★ 这一段原来只把结论【写在文本里】、★ 顶层仍然 exit 1
    #   ⇒ ★★ **区分只落在文本、没落在退出码**
    #   ⇒ ★★ 闸门第 7 项只看 exit code ⇒ 环境问题（1）照样被读成「留档被改动过」
    #   ⇒ ★★ **「红得不是原因」这个病只修了一半**（★ 被调用方说了、★ 调用方没听懂）
    sys.exit(2)
if _check_broken:
    # ★ ★★ 检查自身不可信 ⇒ ★ 留档本身未被改动、★ 但这一项【没验】
    print('结论: ★★ **检查自身不可信、★ 本次【没有得出留档是否被改的结论】**')
    print('   ⇒ ★ 上面的 ✗ 行是【生成器有风险／护栏或判据坏了／清单被清空】')
    print('   ⇒ ★★ **它们【不等于】「留档被改动」**（★ 留档没被改、★ 是【检查没验成】）')
    print('   ⇒ ★ exit 2（★ 闸门读成「第 7 项【没验】」、★ 不会误报成「留档被改动过」）')
    sys.exit(2)
print('结论: 全部仍是原样')
sys.exit(0)
