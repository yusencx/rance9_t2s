# -*- coding: utf-8 -*-
"""提取 AFA 成员, 解压(zlib/SWF), 搜索知识页文本."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_flat.txt', 'w', encoding='utf-8')

PATS = {}
for tg in ['喀拉', '夏普', '利薩斯', '基爾蒂', '親衛隊', '野心', '剣士', '劍士', '哩']:
    try:
        PATS[tg] = tg.encode('cp932')
    except Exception:
        pass


def open_afa(path):
    data = open(path, 'rb').read()
    data_start = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    esize = len(tab) // nrf if nrf else 0
    out = []
    for i in range(nrf):
        base = i * esize
        A = struct.unpack_from('<I', tab, base)[0]
        B = struct.unpack_from('<I', tab, base + 4)[0]
        name = tab[base + 8:base + 8 + B]
        tail = tab[base + 8 + B:base + esize]
        vals = struct.unpack_from('<IIII', tail)
        out.append((name[:A], vals[2], vals[3]))
    return data, data_start, out


for f in ['Rance9Flat.afa', 'Rance9FlatEx.afa', 'Rance9追加Flat.afa', 'Rance9WA.afa', 'Rance9BA.afa']:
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
        # 尝试 zlib
        variants = [blob]
        try:
            variants.append(zlib.decompress(blob))
        except Exception:
            pass
        hits = {}
        for tg, pat in PATS.items():
            c = sum(v.count(pat) for v in variants)
            if c:
                hits[tg] = c
        flag = ('HIT %s' % hits) if hits else ''
        head = blob[:4]
        rep.write('  %-52s off=%-10d size=%-8d head=%r %s\n' % (nm[:52], off, size, head, flag))
    rep.write('\n')
rep.close()
print('ok', flush=True)
