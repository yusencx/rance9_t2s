# -*- coding: utf-8 -*-
"""把 CGEx.afa 里的 シス／まめ知識／ページ／チルディ.qnt 抽出来，看页标题是不是烤在图里。"""
import os, struct, zlib

GAME = r'<GAME_DIR>'
OUT = r'<PROJECT_ROOT>\work'
TARGET = 'シス／まめ知識／ページ／チルディ.qnt'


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
    return data, out


data, ents = members(os.path.join(GAME, 'Rance9CGEx.afa'))
for name, off, size in ents:
    if name == TARGET:
        blob = data[off:off + size]
        print('found %s  off=%d size=%d' % (name, off, size))
        print('head48 =', ' '.join('%02X' % c for c in blob[:48]))
        print('head48c =', repr(blob[:48].decode('cp932', 'replace')))
        p = os.path.join(OUT, 'mamek_chil.qnt')
        open(p, 'wb').write(blob)
        print('saved', p)
        # 尝试各种解压
        for wb in (15, -15, 31, 47):
            try:
                d = zlib.decompress(blob, wb)
                print('  zlib wbits=%d -> %d bytes  head=%s' % (wb, len(d), d[:24].hex()))
                open(os.path.join(OUT, 'mamek_chil.raw%d' % wb), 'wb').write(d)
            except Exception as e:
                print('  zlib wbits=%d fail %s' % (wb, e))
        # 跳过头部再试
        for skip in (8, 16, 24, 32, 40, 48, 64):
            try:
                d = zlib.decompress(blob[skip:])
                print('  skip=%d zlib -> %d bytes head=%s' % (skip, len(d), d[:24].hex()))
                open(os.path.join(OUT, 'mamek_chil.s%d' % skip), 'wb').write(d)
                break
            except Exception:
                pass
        break
else:
    print('未找到', TARGET)
    print([n for n, _, _ in ents if 'まめ' in n][:20])
