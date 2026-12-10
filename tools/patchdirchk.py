# -*- coding: utf-8 -*-
"""核查 '完整汉化补丁' 目录: 每个文件的大小/sha, 与 release/run/original 对比, 判断完整性与风险."""
import hashlib
import io
import os

D = r'<PROJECT_ROOT>\完整汉化补丁'
REL = r'<PROJECT_ROOT>\release'
RUN = r'<PROJECT_ROOT>\run'
ORIG = r'<PROJECT_ROOT>\patch\original'
GAME = r'<GAME_DIR>'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


refs = {}
for base, tag in [(REL, 'release'), (RUN, 'run'), (ORIG, 'patch/original'), (GAME, 'GAME')]:
    for name in ['Rance9.ain', 'Rance9Font.fnl']:
        p = os.path.join(base, name)
        if os.path.isfile(p):
            refs[sha(p)] = '%s/%s' % (tag, name)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_patchdir.txt', 'w', encoding='utf-8')
for f in sorted(os.listdir(D)):
    p = os.path.join(D, f)
    if not os.path.isfile(p):
        continue
    s = sha(p)
    rep.write('%-26s %-12d %s  -> %s\n' % (f, os.path.getsize(p), s[:16], refs.get(s, '(无匹配)')))
rep.close()
print('ok', flush=True)
