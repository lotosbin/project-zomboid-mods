#!/usr/bin/env python3
"""校验「已发布留档」是否仍是原样：把现在的「## 正文」段与发出时的 md5 比对。
用法: python3 docs/xhs/check_archive_integrity.py
基线 commit = 发出那天的仓库状态（76f0637~1 = 1.7.4 改动之前的稿源）。"""
import subprocess, hashlib, sys, os

BASE = '76f0637~1'
TARGETS = [
    ('docs/xhs/笔记素材-造纸/文案.md', '## 正文'),
    ('docs/xhs/笔记素材-焊条/文案.md', '## 正文'),
    ('docs/xhs/make_note_paper.py', None),   # 生成器本身: 全文比对
]
def body(s, marker):
    if marker is None: return s
    i = s.find(marker)
    if i < 0: return None
    j = s.find('\n## ', i + len(marker))
    return s[i:j if j > 0 else len(s)]
ok = True
for f, marker in TARGETS:
    if not os.path.exists(f):
        print(f'✗ {f}: 文件不存在'); ok = False; continue
    now = open(f, encoding='utf-8').read()
    p = subprocess.run(['git','show',f'{BASE}:{f}'], capture_output=True, text=True)
    if p.returncode != 0:
        print(f'? {f}: 基线 {BASE} 里没有这个文件(可能是后来新建的)'); continue
    bn, bo = body(now, marker), body(p.stdout, marker)
    same = (bn == bo)
    print(('✓' if same else '✗') + f' {f}: 正文段 md5 {hashlib.md5((bn or "").encode()).hexdigest()} '
          f'(发出时 {hashlib.md5((bo or "").encode()).hexdigest()}) '
          + ('逐字节相同' if same else '★已被改动'))
    ok = ok and same
print('\n结论:', '全部仍是原样' if ok else '★有留档被改动过')
sys.exit(0 if ok else 1)
