# -*- coding: utf-8 -*-
"""AFA v2 解析(条目定长=表长/条目数) + 提取所有成员 + 搜索目标串."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_afa2.txt', 'w', encoding='utf-8')


def open_afa(path):
    data = open(path, 'rb').read()
    data_start = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    usz = struct.unpack_from('<I', data, 36)[0]
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    esize = len(tab) // nrf if nrf else 0
    entries = []
    for i in range(nrf):
        base = i * esize
        A = struct.unpack_from('<I', tab, base)[0]
        B = struct.unpack_from('<I', tab, base + 4)[0]
        name = tab[base + 8:base + 8 + B]
        tail = tab[base + 8 + B:base + esize]
        entries.append((A, B, name, tail))
    return data, data_start, nrf, esize, entries


for f in ['Rance9WA.afa', 'Rance9FlatEx.afa', 'Rance9追加Flat.afa', 'Rance9Flat.afa']:
    fp = os.path.join(GAME, f)
    data, ds, nrf, esize, entries = open_afa(fp)
    rep.write('=== %s === nrf=%d esize=%d data_start=%d\n' % (f, nrf, esize, ds))
    for A, B, name, tail in entries[:6]:
        try:
            nm = name.decode('cp932')
        except Exception:
            nm = repr(name)
        rep.write('  A=%d B=%d name=%r tail=%s\n' % (A, B, nm, tail.hex()))
    rep.write('\n')

# 提取 Rance9WA 全部成员并搜索
data, ds, nrf, esize, entries = open_afa(os.path.join(GAME, 'Rance9WA.afa'))
rep.write('=== Rance9WA 成员搜索 ===\n')
for A, B, name, tail in entries:
    try:
        nm = name[:A].decode('cp932')
    except Exception:
        nm = repr(name)
    # tail 16 bytes: 可能是 (unk, unk, off, size) 
    vals = struct.unpack_from('<IIII', tail) if len(tail) >= 16 else (0, 0, 0, 0)
    rep.write('  %s tail=%s\n' % (nm, vals))
rep.close()
print('ok', flush=True)
