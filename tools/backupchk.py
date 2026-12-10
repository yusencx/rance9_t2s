# -*- coding: utf-8 -*-
import hashlib


def sh(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


pairs = [
    (r'<GAME_DIR>\Rance9.ain', r'<PROJECT_ROOT>\patch\original\Rance9.ain'),
    (r'<GAME_DIR>\Rance9Font.fnl', r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'),
]
lines = []
for g, b in pairs:
    hg, hb = sh(g), sh(b)
    lines.append('%s\n  game  =%s\n  backup=%s\n  same=%s' % (g.split('\\')[-1], hg[:24], hb[:24], hg == hb))
open(r'<PROJECT_ROOT>\work\dbg_backupchk.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('ok', flush=True)
