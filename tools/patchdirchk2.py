# -*- coding: utf-8 -*-
"""终检整理后的补丁目录: 内容清单 + 与 release 哈希一致性 + 确认无探针DLL."""
import hashlib
import io
import os

D = r'<PROJECT_ROOT>\完整汉化补丁'
REL = r'<PROJECT_ROOT>\release'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


rep = io.open(r'<PROJECT_ROOT>\work\dbg_patchdir2.txt', 'w', encoding='utf-8')
rep.write('=== 补丁目录内容 ===\n')
for root, dirs, files in os.walk(D):
    for f in sorted(files):
        p = os.path.join(root, f)
        rel = os.path.relpath(p, D)
        rep.write('%-34s %12d  %s\n' % (rel, os.path.getsize(p), sha(p)[:16]))

rep.write('\n=== 与 release 一致性 ===\n')
for root, dirs, files in os.walk(REL):
    for f in sorted(files):
        pr = os.path.join(root, f)
        rel = os.path.relpath(pr, REL)
        pd = os.path.join(D, rel)
        if os.path.exists(pd):
            same = sha(pr) == sha(pd)
            rep.write('%-26s %s\n' % (rel, 'OK' if same else 'DIFF!'))
        else:
            rep.write('%-26s MISSING in patch dir!\n' % rel)

rep.write('\n=== 探针/中间产物残留检查 ===\n')
for bad in ['winmm.dll', 'winmm_orig.dll', 'Rance9.ain.new', 'Rance9.ain.surgeon', 'Rance9.ain.surgeon2']:
    p = os.path.join(D, bad)
    rep.write('%s in_top_level=%s\n' % (bad, os.path.exists(p)))
rep.close()
print('ok', flush=True)
