# -*- coding: utf-8 -*-
"""AFA 顺序解析(变长条目) + 提取成员 + 搜索."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_flat2.txt', 'w', encoding='utf-8')

PATS = {}
for tg in ['喀拉', '夏普', '利薩斯', '基爾蒂', '親衛隊', '野心', '剣士', '哩', 'Knowledge']:
    try:
        PATS[tg] = tg.encode('cp932')
    except Exception:
        PATS[tg] = tg.encode('utf-8')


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


for f in ['Rance9Flat.afa', 'Rance9FlatEx.afa', 'Rance9追加Flat.afa']:
    fp = os.path.join(GAME, f)
    try:
        data, ds, ents = open_afa(fp)
    except Exception as e:
        rep.write('%s open err %s\n' % (f, e))
        continue
    rep.write('=== %s members=%d ===\n' % (f, len(ents)))
    for name, off, size in ents:
        try:
            nm = name.decode('cp932')
        except Exception:
            nm = repr(name)
        blob = data[ds + off:ds + off + size]
        variants = [blob]
        for dec in (zlib.decompress, lambda b: zlib.decompress(b[8:]) if b[:3] in (b'CWS',) else b''):
            try:
                variants.append(dec(blob))
            except Exception:
                pass
        # SWF CWS: 前8字节头 + zlib
        if blob[:3] == b'CWS':
            try:
                variants.append(blob[:8] + zlib.decompress(blob[8:]))
            except Exception:
                pass
        hits = {}
        for tg, pat in PATS.items():
            c = sum(v.count(pat) for v in variants)
            if c:
                hits[tg] = c
        rep.write('  %-48s off=%-9d size=%-8d head=%r %s\n' % (
            nm[:48], off, size, blob[:4], ('HIT %s' % hits) if hits else ''))
    rep.write('\n')
rep.close()
print('ok', flush=True)
