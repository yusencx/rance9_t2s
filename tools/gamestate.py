# -*- coding: utf-8 -*-
import hashlib
import io
import os


def sh(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


g = r'<GAME_DIR>'
lines = []
lines.append('游戏目录 winmm.dll 存在: %s' % os.path.exists(os.path.join(g, 'winmm.dll')))
lines.append('游戏目录 Rance9.ain    : %s (原版 e5bfa381ef9a3443)' % sh(os.path.join(g, 'Rance9.ain'))[:16])
lines.append('游戏目录 Rance9Font.fnl: %s (原版 749b35d517945e29)' % sh(os.path.join(g, 'Rance9Font.fnl'))[:16])
io.open(r'<PROJECT_ROOT>\work\dbg_gamestate.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('ok', flush=True)
