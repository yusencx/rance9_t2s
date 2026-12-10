# -*- coding: utf-8 -*-
"""当前状态总览: 各关键文件的大小/sha, 判断是否自洽."""
import hashlib
import io
import os

paths = [
    ('真原版 fnl', r'<PROJECT_ROOT>/patch/original/Rance9Font.fnl'),
    ('真原版 ain', r'<PROJECT_ROOT>/patch/original/Rance9.ain'),
    ('fixed fnl  ', r'<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'),
    ('run fnl    ', r'<PROJECT_ROOT>/run/Rance9Font.fnl'),
    ('run ain    ', r'<PROJECT_ROOT>/run/Rance9.ain'),
    ('release fnl', r'<PROJECT_ROOT>/release/Rance9Font.fnl'),
    ('release ain', r'<PROJECT_ROOT>/release/Rance9.ain'),
    ('GAME fnl   ', r'<GAME_DIR>/Rance9Font.fnl'),
    ('GAME ain   ', r'<GAME_DIR>/Rance9.ain'),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


rep = io.open(r'<PROJECT_ROOT>\work\dbg_status.txt', 'w', encoding='utf-8')
for tag, p in paths:
    if os.path.exists(p):
        rep.write('%s %12d %s\n' % (tag, os.path.getsize(p), sha(p)[:16]))
    else:
        rep.write('%s MISSING\n' % tag)
rep.write('\nORIG fnl 应为 186700750 / 749b35d517945e29\n')
rep.close()
print('ok', flush=True)
