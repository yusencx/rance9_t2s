# -*- coding: utf-8 -*-
"""核对所有相关文件的 大小/sha, 定位污染源."""
import hashlib
import io
import os

paths = [
    r'<GAME_DIR>/Rance9Font.fnl',
    r'<GAME_DIR>/Rance9.ain',
    r'<PROJECT_ROOT>/patch/original/Rance9Font.fnl',
    r'<PROJECT_ROOT>/patch/original/Rance9.ain',
    r'<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl',
    r'<PROJECT_ROOT>/run/Rance9Font.fnl',
    r'<PROJECT_ROOT>/run/Rance9.ain',
    r'<PROJECT_ROOT>/run/Rance9.ain.surgeon2',
    r'<PROJECT_ROOT>/run/Rance9.ain.named',
    r'<PROJECT_ROOT>/release/Rance9Font.fnl',
    r'<PROJECT_ROOT>/release/Rance9.ain',
]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


rep = io.open(r'<PROJECT_ROOT>\work\dbg_allfiles.txt', 'w', encoding='utf-8')
for p in paths:
    if os.path.exists(p):
        rep.write('%-58s %12d %s\n' % (p, os.path.getsize(p), sha(p)[:16]))
    else:
        rep.write('%-58s MISSING\n' % p)
# 检查 run 是否是 junction
rep.write('\nrun dir is junction: %s\n' % os.path.islink(r'<PROJECT_ROOT>\run'))
rep.write('run/Rance9Font.fnl realpath=%s\n' % os.path.realpath(r'<PROJECT_ROOT>\run\Rance9Font.fnl'))
rep.close()
print('ok', flush=True)
