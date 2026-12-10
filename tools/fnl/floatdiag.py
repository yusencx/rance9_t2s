# -*- coding: utf-8 -*-
"""诊断: 从当前fixed fnl取一句话各字, 在若干面里的墨盒top/bottom, 看是否同基线."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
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


def bb(fi, ch):
    face = faces[fi]; H, TAB = face['h'], face['table']
    if ch in slot:
        code = slot[ch]
    else:
        b = ch.encode('cp932')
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
    return (y0, y1) if y1 >= 0 else None


rep = open(r'<PROJECT_ROOT>\work\dbg_float.txt', 'w', encoding='utf-8')
line = '怎样制作时使用了本身的毛发'
for fi in [0, 30, 50, 75]:
    rep.write('== face%d ==\n' % fi)
    for ch in line:
        r = bb(fi, ch)
        rep.write('%s %s\n' % (ch, r))
rep.close()
print('ok', flush=True)
