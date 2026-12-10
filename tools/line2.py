# -*- coding: utf-8 -*-
"""量化: 截图句'那就在脸上画点皱纹呗'在当前run fnl各面, 每字墨盒上下沿, 看是否同基线."""
import json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
FN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10


def box(fi, ch):
    face = faces[fi]; H, TAB = face['h'], face['table']
    if ch in slot:
        code = slot[ch]
    else:
        try:
            b = ch.encode('cp932')
        except Exception:
            return None
        code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    if idx >= face['n']:
        return None
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    if dp == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    y0, y1 = H, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v; b2 = 0
                while vv:
                    if vv & 0x80:
                        if ci * 8 + b2 < w:
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b2 += 1
    return (y0, y1)


rep = open(r'<PROJECT_ROOT>\work\dbg_line2.txt', 'w', encoding='utf-8')
line = '那就在脸上画点皱纹呗'
for fi in [20, 30, 50, 75]:
    bots = []
    rep.write('== face%d (H=%d) ==\n' % (fi, faces[fi]['h']))
    for ch in line:
        r = box(fi, ch)
        if r:
            bots.append(r[1])
            rep.write('%s %s\n' % (ch, r))
    if bots:
        rep.write('  bottom: min=%d max=%d spread=%d\n' % (min(bots), max(bots), max(bots) - min(bots)))
rep.close()
print('ok', flush=True)
