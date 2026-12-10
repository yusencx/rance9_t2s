# -*- coding: utf-8 -*-
"""QNT 结构初探: dump 头 + 找可解压/可读文本."""
import io, struct, zlib

WORK = r'<PROJECT_ROOT>\work'
GAME = r'<GAME_DIR>'
rep = io.open(WORK + r'\dbg_qnt2.txt', 'w', encoding='utf-8')

# 取之前提取的 mame.flat 和 一个 qnt
for path in [WORK + r'\mame.flat', GAME + r'\Rance9CG.afa']:
    try:
        b = open(path, 'rb').read()
    except Exception as e:
        rep.write('%s: %s\n' % (path, e))
        continue
    rep.write('=== %s size=%d head=%r ===\n' % (path, len(b), b[:32]))
rep.close()
print('ok')
