#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★ 闸门第 7 项的自测：★ 「两种红必须能分开」

★★ 背景（★ 2026-10-24 09:1x、★ @哔哩哔哩运营 报的）：
  ★ 闸门第 7 项调 `docs/xhs/check_archive_integrity.py` ⇒ 那条链上有子进程要 import PIL
  ★ ⇒ 而本机系统 `python3` **没有 Pillow** ⇒ 负测子进程全 exit 1
  ★ ⇒ 完整性检查把它记成「✗ 护栏负测没过」⇒ ★★ 闸门只看得懂 exit code
  ★ ⇒ ★★ **最后报成「留档被改动过」——★ 那是【红得不是原因】**

★★ 这份自测要证明的事（★ 三态、★ 缺一不可）：
  ★ **① 环境没配好** ⇒ 闸门报「环境未配好、★ 这一项【没验】」⇒ **绝不报「留档被改动过」**
  ★ **② 护栏真被改坏** ⇒ 闸门报「留档被改动过」⇒ **绝不报「环境未配好」**
  ★ **③ 一切正常**   ⇒ 闸门报「留档未被改动」

★★ 跑法（★ 本机三个解释器都没有 pytest、★ 所以这是 assert 脚本、★ 直接跑）：
    python3 mod_dependency_analyzer/tests/test_gate_item7_env.py

★★ ★★ 为什么断言【跑出来的东西】而不是【源码里有没有某个词】：
  ★ 「判据要跟着【实现】走、★ 不能跟着源码文本走」——★ 读源码文本会连注释一起读中。
"""
import os
import re
import subprocess
import sys

# ★ ★★ ROOT ＝ 本自测所在的那个仓库根（★ 不写死路径、★ 跟着 __file__ 走）
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GATE = os.path.join(ROOT, 'bin2_b42', 'tools', 'upload_selfcheck.sh')


def _has_git_baseline(root):
    """★ ★★ 这个副本里【能不能查到留档的发布基线】（★ ★★ 决定断言②能不能成立）

    ★ ★★ 背景（★ 2026-10-24 10:1x、★ ★★ 我自己踩的、★ 而且是 @小红书运营 09:51 那条同型）：
    ★   被调脚本 `docs/xhs/check_archive_integrity.py` 用 `git show <基线>:<仓库相对路径>` 查发布时的留档
    ★   ⇒ ★★ **副本里没有 .git（或不在 git 仓库里）⇒ 基线查不到**
    ★   ⇒ ★★ **它走的是【「基线里没有这个文件」那一支】⇒ exit 2（「没验」）**
    ★   ⇒ ★★ **而那不是「留档被改动」、★ 也不是「环境没配好」——★ 是我造的场景【根本没落在目标那一支】**
    ★   ⇒ ★★ 同一个坑让 @小红书运营 撞过一次（★ 她把文案拷到 /tmp、★ 测到的也是另一支）
    ★ ⇒ ★★ 所以断言②必须【先确认基线查得到】、★ 否则它测的是另一支、★ 是个假测
    """
    if not os.path.isdir(os.path.join(root, '.git')):
        return False
    try:
        r = subprocess.run(['git', 'rev-parse', '--git-dir'],
                           cwd=root, capture_output=True, text=True)
        return r.returncode == 0
    except OSError:
        return False


def _resolve_root_with_baseline():
    """★ ★★ 找一个【查得到发布基线】的根目录来跑断言②

    ★ ★★ 优先级：★ ① 本目录（★ 正常情况就是它）｜★ ② 真仓库的工作树（★ ★★ 本自测自己在副本里跑时）
    ★ ★★ ③ 实在没有 ⇒ 返回 None、★ 断言②【跳过而不是假红】（★ ★★ 判据必须能区分
    ★   「没验」与「失败」——★ ★★ 这正是本自测自己的主题）
    """
    if _has_git_baseline(ROOT):
        return ROOT
    # ★ ★★ 本自测跑在副本里（★ 例如 `git archive` 出来的）⇒ ★★ 去找真仓库
    try:
        r = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                           cwd=os.getcwd(), capture_output=True, text=True)
        top = r.stdout.strip()
        if r.returncode == 0 and top and _has_git_baseline(top):
            return top
    except OSError:
        pass
    return None

# ★ ★★ 用一个【空的 HOME】把 `~/.dsh/dsh-runtimes/*` 那个候选 glob 打空
#    ⇒ ★ 只剩 `which python3` 找出来的系统解释器 ⇒ ★ 它没有 Pillow ⇒ ★ 制造出「环境未配好」
EMPTY_HOME = os.path.join('/tmp', 'pzgate_emptyhome')


def run_gate(env_extra=None):
    """★ 跑闸门、★ 只取第 7 项那一段（★ 不看别的项、★ 免得别的域的红干扰）"""
    env = dict(os.environ)
    env['HOME'] = EMPTY_HOME
    env['PY'] = '/tmp/definitely-not-a-python'
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(['bash', GATE], cwd=ROOT, capture_output=True, text=True, env=env)
    out = r.stdout
    m = re.search(r'== 7\).*?(?== 8\)|\Z)', out, re.S)
    return (m.group(0) if m else out), r.returncode


def make_empty_home():
    os.makedirs(EMPTY_HOME, exist_ok=True)


# ★ ★★★ 两个【行为断言】的辅助函数（★ 2026-10-24 09:4x、★ @小红书运营 09:36 的纠正）
#   ★ ★★ 背景：★ 我上一版那条兜底断言读的是【闸门源码文本】、★ 而且绑死了变量名 `ARCHIVE_VERDICT`
#   ★   ＋ 一句措辞「没验」⇒ ★★ 兜底实现一换、★ 它就假红（★ 而行为其实是对的）
#   ★ ⇒ ★★ 改成【行为断言】：★ 造一个被调脚本、★ 跑真闸门、★ 看闸门【实际说了什么】
def _isolated_repo():
    """★ 用【只拷必要目录】的方式造一份【隔离副本】⇒ ★★ 主仓一个字节都不会被碰

    ★ ★★ 不用 `git archive`：★ 它要求 cwd 是 git 仓库、★ 而本自测自己就在副本里跑时没有 .git
    ★ ⇒ ★★ 改成只拷【闸门跑第 7 项真正需要的那些目录】
    """
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix='pzgate_iso_')
    # ★ 闸门第 7 项要：★ 闸门脚本 ＋ 共用模块 ＋ 被调脚本 ＋ 已发布留档（★ 它要比对那些文件）
    os.makedirs(os.path.join(d, 'bin2_b42', 'tools'), exist_ok=True)
    os.makedirs(os.path.join(d, 'docs', 'xhs'), exist_ok=True)
    for rel in ('bin2_b42/tools/upload_selfcheck.sh',
                'bin2_b42/tools/pz_gate_common.py'):
        shutil.copy(os.path.join(ROOT, rel), os.path.join(d, rel))
    # ★ 已发布留档目录（★ 整个拷、★ 因为被调脚本要逐个比对那些正文与图）
    src = os.path.join(ROOT, 'docs', 'xhs')
    for name in os.listdir(src):
        s = os.path.join(src, name)
        if os.path.isdir(s) and name.startswith('笔记素材'):
            shutil.copytree(s, os.path.join(d, 'docs', 'xhs', name))
    return d


def _run_gate_in(root, env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(['bash', os.path.join(root, 'bin2_b42', 'tools', 'upload_selfcheck.sh')],
                       cwd=root, capture_output=True, env=env)
    # ★ ★★ 闸门输出里可能有非 UTF-8 字节（★ 别项会读游戏 jar）⇒ ★★ 解码要容错、★ 别让自测自己崩
    out = r.stdout.decode('utf-8', errors='replace')
    m = re.search(r'== 7\).*?(?== 8\)|\Z)', out, re.S)
    return (m.group(0) if m else out), r.returncode


def _replace_archive_script(root, new_body):
    """★ 把隔离副本里的被调脚本整个换成给定的内容"""
    p = os.path.join(root, 'docs', 'xhs', 'check_archive_integrity.py')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(new_body)


def gate_says_not_verified_with_wording(wording):
    """★ ★★ 行为断言①：★ 换掉被调脚本的措辞、★ 闸门的判定必须【不受影响】

    ★ 造一个【印这句措辞、且 exit 2】的被调脚本
    ★ ⇒ ★★ 若闸门真按措辞判、★ 它会读成「留档被改动过」；★ 若闸门按退出码判、★ 它读成「没验」
    ★ ⇒ ★★ 判据＝【闸门实际说了什么】、★ 不是【源码里有没有某几个字】
    """
    root = _isolated_repo()
    try:
        _replace_archive_script(root, (
            "import sys\n"
            "print('结论: %s')\n"
            "sys.exit(2)\n" % wording
        ))
        seg, rc = _run_gate_in(root)
        reports_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg, re.M))
        says_not_verified = ('没验' in seg) or ('环境未配好' in seg)
        ok = says_not_verified and not reports_changed
        return ok, ('says_not_verified=%r reports_changed=%r rc=%r\n%s'
                    % (says_not_verified, reports_changed, rc, seg))
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def gate_says_not_verified_no_verdict_line():
    """★ ★★ 行为断言②：★ 被调脚本【exit 1 但不印「结论:」那一行】⇒ 闸门必须说「没验」

    ★ ★★ 这是「读不出来 ≠ 结论是被改动过」的兜底方向
    ★   （★ @哔哩哔哩运营 09:31 报的洞 2：★ 旧版落 else ⇒ 报「留档被改动过」）
    ★ ★★ exit 1 ＋ 无结论行 ⇒ 契约被破坏（★ 不知道是真失败还是脚本坏了）⇒ ★★ 记成「没验」
    """
    root = _isolated_repo()
    try:
        _replace_archive_script(root, (
            "import sys\n"
            "print('（★ 这个脚本故意不印「结论:」那一行）')\n"
            "sys.exit(1)\n"
        ))
        seg, rc = _run_gate_in(root)
        reports_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg, re.M))
        says_not_verified = ('没验' in seg) or ('环境未配好' in seg)
        ok = says_not_verified and not reports_changed
        return ok, ('says_not_verified=%r reports_changed=%r rc=%r\n%s'
                    % (says_not_verified, reports_changed, rc, seg))
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def gate_says_not_verified_unknown_exit():
    """★ ★★ 行为断言③：★ 退出码【既不是 0 也不是 1】（★ 例如脚本不存在时 bash 给 127）
    ★   ⇒ ★★ 闸门必须说「没验」、★ 绝不能说「留档被改动过」"""
    root = _isolated_repo()
    try:
        _replace_archive_script(root, (
            "import sys\n"
            "print('结论: 全部仍是原样')\n"
            "sys.exit(127)\n"
        ))
        seg, rc = _run_gate_in(root)
        reports_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg, re.M))
        says_not_verified = ('没验' in seg) or ('环境未配好' in seg)
        ok = says_not_verified and not reports_changed
        return ok, ('says_not_verified=%r reports_changed=%r rc=%r\n%s'
                    % (says_not_verified, reports_changed, rc, seg))
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def main():
    make_empty_home()
    results = []

    def check(name, cond, detail=''):
        results.append((name, bool(cond), detail))

    def skip(name, detail=''):
        """★ ★★★ 记成【没验】而不是【失败】

        ★ ★★ 为什么需要这个第三态（★ ★★ 这正是本自测自己的主题）：
        ★   「这条断言我没验成」和「这条断言验出了失败」【是两回事】⇒ ★★ 混在一起会假红
        ★ ★★ 而 @哔哩哔哩运营 09:31 那条架构纠正就是这个意思：
        ★   权威载体（退出码）要能区分「真失败」与「没验」⇒ ★★ **自测自己也得守同一条**
        ★ ⇒ ★★ 判据：**环境没配好 ⇒ 记「没验」**（★ 「没验」≠「结论是被改动过」）
        """
        results.append((name, None, detail))

    # ── ① 环境没配好 ⇒ 必须说「环境未配好」、且绝不说「留档被改动过」
    #    ★ ★★ 注意：★ 不能用「整段里有没有『留档被改动过』这几个字」当判据 ——
    #    ★ 因为那句提示语【本身】就写着「不是「留档被改动过」」⇒ ★ 字面匹配会假阳性。
    #    ★ ⇒ 判据改成【逐行、★ 且排除掉否定句】：★ 看有没有哪一行是【真的在报那个结论】。
    seg, rc = run_gate()
    check('① 环境没配好时闸门报了「环境未配好」',
          '环境未配好' in seg, seg)
    # ★ 真的在报「留档被改动过」的那一行 ⇒ 就是 `  ✗ 留档被改动过`（★ 带 ok/bad 的标记）
    reports_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg, re.M))
    check('① 环境没配好时【绝不】报「留档被改动过」（★ 排除否定句里的同几个字）',
          not reports_changed, seg)
    check('① 环境没配好时闸门整体 exit 非零（★ 跳过＝没验、★ 不能静默放过）',
          rc != 0, 'rc=%r' % rc)

    # ── ② 正常路径 ⇒ 必须说「留档未被改动」（★ 用真的解释器、★ 不打空 HOME）
    #    ★ ★★ 2026-10-24 10:1x 修（★ ★★ 我自己踩的坑、★ @小红书运营 09:51 那条同型）：
    #    ★   以前这里用 cwd=ROOT、★ 而 ROOT 可能是一个【没有 .git 的副本】
    #    ★   ⇒ ★★ 被调脚本 `git show <基线>:<路径>` 查不到 ⇒ ★★ 走「基线无文件」那一支 ⇒ exit 2
    #    ★   ⇒ ★★ 断言②就【假红】了（★ 而闸门其实是对的、★ 是我造的场景落在【另一支】上）
    #    ★ ⇒ ★★ 修法：★ 先找一个【查得到发布基线】的根来跑；★ 实在没有 ⇒ ★★ 记成【没验】而不是【失败】
    root2 = _resolve_root_with_baseline()
    if root2 is None:
        skip('② 一切正常时闸门报「留档未被改动」',
             '★ ★★ 本副本查不到发布基线（★ 没有 .git）⇒ ★★ 这一项【没验】、★ 不是【失败】'
             '（★ 判据必须能区分这两者——★ 这正是本自测自己的主题）')
        skip('② 一切正常时闸门第 7 项不报环境问题', '同上、★ 没跑')
    else:
        env = dict(os.environ)
        env.pop('HOME', None)
        r = subprocess.run(['bash', os.path.join(root2, 'bin2_b42', 'tools', 'upload_selfcheck.sh')],
                           cwd=root2, capture_output=True, text=True, env=env)
        m = re.search(r'== 7\).*?(?== 8\)|\Z)', r.stdout, re.S)
        good = m.group(0) if m else r.stdout
        check('② 一切正常时闸门报「留档未被改动」',
              '留档未被改动' in good, good)
        check('② 一切正常时闸门第 7 项不报环境问题',
              '环境未配好' not in good, good)

    # ── ③ 闸门第 7 项【必须显式选解释器】（★ 不许裸调 `python3`）
    src = open(GATE, encoding='utf-8').read()
    check('③ 第 7 项不是裸调 `python3 docs/xhs/check_archive_integrity.py`',
          not re.search(r'^\s*python3\s+docs/xhs/check_archive_integrity\.py', src, re.M),
          'found a bare python3 call')
    check('③ 第 7 项按 exit 2 判「环境未配好」（★ 判据是退出码、★ 不是猜）',
          'ARCHIVE_RC2" -eq 2' in src or 'ARCHIVE_RC" -eq 2' in src,
          'no exit-2 branch')

    # ── ③★ ★★ 同一个屏幕【不能同时印两个互相矛盾的结论】
    #   ★ ★★ 「一个结论只有一个权威载体、★ 其余表述必须从它派生」——
    #   ★   权威载体＝【退出码】；★ 文本只是从它派生的表述 ⇒ ★★ 两者不会不一致
    seg_c, _ = run_gate()
    has_env = ('没验' in seg_c) or ('环境未配好' in seg_c)
    has_changed = bool(re.search(r'^\s*[✗x]\s*留档被改动过\s*$', seg_c, re.M))
    check('③★ 同一屏上【不】同时出现「没验」和「✗ 留档被改动过」',
          not (has_env and has_changed), seg_c)

    # ── ③★★ 权威载体＝【退出码】⇒ ★★ 闸门【不】该按措辞判断
    #   ★ ★★ 理由（★ @哔哩哔哩运营 09:31）：★ 文本是【人读的】——★ 可以被改格式、★ 可以被漏印
    #   ★   ⇒ ★★ 拿它当权威、★ 闸门就会被措辞牵着走 ⇒ ★★ 退出码才是稳定的载体
    #   ★ ★★ 这条也必须做成【行为断言】：★ @小红书运营 09:36 指出、★ 我上一版那条
    #   ★   读的是闸门源码文本、★ 而且绑死了变量名和一句措辞 ⇒ ★★ 兜底实现一改、★ 它就假红
    #   ★ ⇒ ★★ 判据改成【实际行为】：★ 换掉被调脚本的措辞、★ 闸门的判定必须【不受影响】
    #   ★   （★ 这才是「闸门不认措辞」的真正含义）
    beh, beh_detail = gate_says_not_verified_with_wording('检查自身不可信、★ 本次【没有得出留档是否被改的结论】')
    check('③★★ 换掉被调脚本的措辞后闸门的判定【不受影响】（★ 闸门不认措辞）',
          beh, beh_detail)

    # ── ③★★★ 「结论行读不出来」时的兜底方向＝【报「没验」】、★ 不是【报「留档被改动过」】
    #   ★ ★★ 这条同样必须是【行为断言】⇒ ★★ 造一个【exit 1 但不印结论行】的被调脚本
    beh2, beh2_detail = gate_says_not_verified_no_verdict_line()
    check('③★★★ 「结论行读不出来」时闸门报的是【没验】而不是【留档被改动过】',
          beh2, beh2_detail)

    # ── ③★★★★ 退出码【既不是 0 也不是 1】（★ 例如脚本不存在时 bash 给 127）⇒ 也必须是「没验」
    beh3, beh3_detail = gate_says_not_verified_unknown_exit()
    check('③★★★★ 退出码是未知值（★ 127）时闸门报的是【没验】',
          beh3, beh3_detail)

    # ── ④ 共用模块的候选函数真在、★ 且真能选出带 Pillow 的解释器
    sys.path.insert(0, os.path.join(ROOT, 'bin2_b42', 'tools'))
    import pz_gate_common as C
    check('④ pz_gate_common 有 python_with_modules',
          hasattr(C, 'python_with_modules'), 'missing')
    if hasattr(C, 'python_with_modules'):
        py, err = C.python_with_modules(['PIL'])
        check('④ 正常环境下真能选出一个带 Pillow 的解释器',
              bool(py) and os.path.isfile(py), 'py=%r err=%r' % (py, err))

        # ★ ★★ 关键负测：★ 把候选全打空 ⇒ 必须返回 None（★ 而不是随便挑一个）
        env = dict(os.environ)
        env['HOME'] = EMPTY_HOME
        env['PY'] = '/tmp/definitely-not-a-python'
        old_env = os.environ.get('PATH')
        os.environ.clear()
        os.environ.update(env)
        try:
            py2, err2 = C.python_with_modules(['PIL'])
        finally:
            os.environ.clear()
            os.environ.update(dict(os.environ, PATH=old_env or '/usr/bin:/bin'))
        check('④ 候选全打空时必须返回 None（★ 不能挑一个解释器出来）',
              py2 is None, 'py=%r' % py2)
        check('④ 返回的错误说明里写清了缺什么',
              'PIL' in err2, 'err=%r' % err2)

    # ── 报告
    #    ★ ★★ 三态：★ ✓ 通过｜✗ 真失败｜★ 「没验」（★ ★★ 不是失败、★ 但也不算通过）
    print('★ 闸门第 7 项自测（★ 三态能不能分开）：')
    failed = 0
    not_verified = 0
    for name, okk, detail in results:
        if okk is None:
            mark = '○'
            not_verified += 1
        elif okk:
            mark = '✓'
        else:
            mark = '✗'
            failed += 1
        print('  %s %s' % (mark, name))
        if okk is not True:
            print('      ★ 详情：%s' % detail.strip()[:600])
    print()
    if failed:
        print('✗ %d/%d 个断言失败（★ 另有 %d 条【没验】）' % (failed, len(results), not_verified))
        return 1
    if not_verified:
        # ★ ★★ 「没验」⇒ exit 2（★ 与闸门同一条规矩：★ 「没验」≠「失败」）
        print('○ %d 条断言【没验】（★ 本次环境没配好、★ 没能验成）⇒ exit 2'
              % not_verified)
        return 2
    print('✓ 全部 %d 个断言通过' % len(results))
    return 0


if __name__ == '__main__':
    sys.exit(main())
