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
  ★ `笔记素材-征集建议` 是征求帖、不是笔记发布件 ⇒ 不在本检查范围内。

★ 基线 commit 的取法（不是"首提交"，是**发布当时**的仓库状态）：
  - 用 `git log -S <noteId> -- <file>` 找引入 noteId 的那个提交
  - 再用正文段 md5 实测确认（不靠推断）—— 招人篇的首提交 `32a1384` 与发布态不同（后经 `b95ff8c` 更新过）
  - PNG 的基线：制盐/五配方=`db298cc`、焊条=`32a1384`、造纸=`84f9322`、纸甲=`4f73a31`（`6afce5b` 里纸甲篇只有文案.md、PNG 在 4f73a31 入库）

用法: python3 docs/xhs/check_archive_integrity.py
"""
import subprocess, hashlib, sys, os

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


def md5(b):
    return hashlib.md5(b).hexdigest()


ok = True
print('=== ① 已发布留档的「## 正文」段（允许头部加标记块，正文不许改）===')
for path, base, mode in DOC_TARGETS:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在')
        ok = False
        continue
    now = open(path, 'rb').read().decode('utf-8')
    oldb = git_show(base, path)
    if oldb is None:
        print(f'? {path}: 基线 {base} 里没有这个文件（后来新建的）')
        continue
    old = oldb.decode('utf-8')
    if mode != 'body':
        print(f'? {path}: 未知比较方式 {mode}')
        continue
    bn, bo = body(now), body(old)
    if bn is None or bo is None:
        print(f'? {path}: 找不到「## 正文」段')
        continue
    same = bn == bo
    print(('✓' if same else '✗') + f' {path} [{base}] 正文段 md5 {md5(bn.encode())[:10]} '
          f'(发布时 {md5(bo.encode())[:10]}) ' + ('逐字节相同' if same else '★已被改动'))
    ok = ok and same

print()
print('=== ② 已发布配图 PNG（发布件，改了同样是改稿）===')
for path, base in PNG_TARGETS:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在')
        ok = False
        continue
    now = open(path, 'rb').read()
    old = git_show(base, path)
    if old is None:
        print(f'? {path}: 基线 {base} 里没有这个文件')
        continue
    same = now == old
    print(('✓' if same else '✗') + f' {path} [{base}] md5 {md5(now)[:10]} '
          f'(发布时 {md5(old)[:10]}) ' + ('逐字节相同' if same else '★已被改动'))
    ok = ok and same

print()
print('=== ③ 留档生成器的语义断言（新口径不许混进留档生成器／版本号不许现读／护栏不许没）===')
for path, label, fn in GENERATOR_RULES:
    if not os.path.exists(path):
        print(f'✗ {path}: 文件不存在（{label}）')
        ok = False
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
        ok = False

print()
print('=== ④ 护栏行为本身的负测（★ 证明它是能被证伪的检查、★ 而不是只会 exit 0 的检查）===')
# ★ 为什么单独跑（★ 2026-10-24 收敛护栏时踩到的）：★ ③ 段只查「源码里有没有调护栏」、
#   那是**存在性**、不是**行为**。★ 护栏真被改坏（不再 exit 2）时 ③ 段照样绿。
#   ⇒ 这里跑它的负测脚本、★ 5 个场景必须全过。
NEGTEST = 'docs/xhs/check_guard_archive_negtest.py'
if not os.path.exists(NEGTEST):
    print(f'✗ {NEGTEST}: 负测脚本不存在（★ 护栏就没法被证伪了）')
    ok = False
else:
    r = subprocess.run([sys.executable, NEGTEST], capture_output=True, text=True)
    for line in r.stdout.strip().split('\n'):
        print('  ' + line)
    if r.returncode != 0:
        print(f'✗ 护栏负测没过（exit={r.returncode}）—— ★ 护栏可能已失去拦下的能力')
        if r.stderr.strip():
            for line in r.stderr.strip().split('\n'):
                print('    ' + line)
        ok = False

print()
print('结论:', '全部仍是原样' if ok else '★有留档被改动过 / 生成器有风险')
sys.exit(0 if ok else 1)
