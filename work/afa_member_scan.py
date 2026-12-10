# -*- coding: utf-8 -*-
"""解 afa 成员表，对每个成员尝试 zlib 解压后搜人名 —— 找「标题」的另一处来源。"""
import os, struct, zlib, sys

GAME = r'<GAME_DIR>'
PATS = ['基爾蒂', '基露蒂', '基爾蒂・夏普', '基露蒂・夏普', 'チルディ', '豆知識']
ENCS = ['cp932', 'utf-16-le', 'gbk', 'utf-8']
pats = []
for c in PATS:
    for e in ENCS:
        try:
            pats.append((c, e, c.encode(e)))
        except Exception:
            pass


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


TARGETS = ['Rance9WA.afa', 'Rance9FlatEx.afa', 'Rance9追加Flat.afa', 'Rance9CGEx.afa']
for fn in TARGETS:
    fp = os.path.join(GAME, fn)
    print('#### %s ####' % fn, flush=True)
    data, ents = members(fp)
    print('  members=%d' % len(ents), flush=True)
    nz = 0
    for i, (name, off, size) in enumerate(ents):
        blob = data[off:off + size]
        hits = []
        for c, e, pat in pats:
            if pat in blob:
                hits.append('%s/%s(raw)' % (c, e))
        if not hits and len(blob) > 8 and blob[0] == 0x78:
            for wbits in (15, -15):
                try:
                    dec = zlib.decompress(blob, wbits)
                except Exception:
                    continue
                nz += 1
                for c, e, pat in pats:
                    if pat in dec:
                        hits.append('%s/%s(zlib)' % (c, e))
                break
        if hits:
            print('   %-46s off=%-10d size=%-8d %s' % (name, off, size, hits))
    print('  zlib-ok members=%d' % nz, flush=True)
    print()
print('done')
