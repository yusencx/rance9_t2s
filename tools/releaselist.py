# -*- coding: utf-8 -*-
import os
import hashlib


def sh(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


lines = []
for a, b in [('run/Rance9.ain', 'release/Rance9.ain'),
             ('run/Rance9Font.fnl', 'release/Rance9Font.fnl')]:
    lines.append('%s == %s : %s' % (a, b, sh(a) == sh(b)))
lines.append('')
for root, dirs, files in os.walk('release'):
    for f in sorted(files):
        p = os.path.join(root, f)
        lines.append('%-44s %d' % (p, os.path.getsize(p)))
open(r'<PROJECT_ROOT>\work\dbg_releaselist.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('ok', flush=True)
