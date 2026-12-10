# -*- coding: utf-8 -*-
"""提取 'ページ送り.flat' 并搜索知识页文本."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
OUT = r'<PROJECT_ROOT>\work\mame.flat'


def open_afa(path):
    data = open(path, 'rb').read()
    data_start = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    out = []
    p = 0
    for i in range(nrf):
        A = struct.unpack_from('<I', tab, p)[0]
        B = struct.unpack_from('<I', tab, p + 4)[0]
        name = tab[p + 8:p + 8 + B]
        q = p + 8 + B
        vals = struct.unpack_from('<IIII', tab, q)
        p = q + 16
        out.append((name[:A], vals[2], vals[3]))
    return data, data_start, out


data, ds, ents = open_afa(os.path.join(GAME, 'Rance9Flat.afa'))
target = None
for name, off, size in ents:
    try:
        nm = name.decode('cp932')
    except Exception:
        continue
    if 'まめ知識' in nm and 'ページ送り' in nm:
        target = (nm, off, size)
        break
print('target=', target, flush=True)
nm, off, size = target
blob = data[ds + off:ds + off + size]
open(OUT, 'wb').write(blob)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_mame.txt', 'w', encoding='utf-8')
rep.write('file=%s size=%d head=%r\n' % (nm, size, blob[:16]))
# 搜索
for tg in ['喀拉', '夏普', '利薩斯', '基爾蒂', '親衛隊', '野心', '哩', '王國', '剣士']:
    try:
        pat = tg.encode('cp932')
    except Exception:
        continue
    poss = []
    s = 0
    while True:
        j = blob.find(pat, s)
        if j < 0:
            break
        poss.append(j)
        s = j + 1
    rep.write('%r : %d %s\n' % (tg, len(poss), poss[:8]))
    for j in poss[:3]:
        rep.write('    @%d %r\n' % (j, blob[max(0, j - 40):j + 60]))
rep.close()
print('ok', flush=True)
