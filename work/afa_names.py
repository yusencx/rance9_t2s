# -*- coding: utf-8 -*-
"""列出 CGEx.afa 里所有含「シス」「詳細」「知識」的成员名 —— 看豆知識页是不是一页一张图。"""
import os, struct, zlib

GAME = r'<GAME_DIR>'


def members(path):
    data = open(path, 'rb').read()
    ds = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    out = []
    p = 0
    for _ in range(nrf):
        A = struct.unpack_from('<I', tab, p)[0]
        B = struct.unpack_from('<I', tab, p + 4)[0]
        name = tab[p + 8:p + 8 + B][:A].decode('cp932', 'replace')
        q = p + 8 + B
        off, size = struct.unpack_from('<II', tab, q + 8)
        p = q + 16
        out.append((name, off + ds, size))
    return out


for fn in ['Rance9CGEx.afa', 'Rance9CG.afa', 'Rance9Flat.afa', 'Rance9FlatEx.afa', 'Rance9BA.afa']:
    fp = os.path.join(GAME, fn)
    print('#### %s ####' % fn, flush=True)
    try:
        ents = members(fp)
    except Exception as e:
        print('  err', e); continue
    kws = ['シス', '詳細', '知識', 'キャラ', '顔']
    hit = [e for e in ents if any(k in e[0] for k in kws)]
    print('  members=%d  keyword-hit=%d' % (len(ents), len(hit)))
    for name, off, size in hit[:120]:
        print('    %-52s %10d B' % (name, size))
    print()
