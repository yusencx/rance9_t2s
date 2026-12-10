# -*- coding: utf-8 -*-
"""量 orig vs new face0/50 几个字墨盒(含x宽), 看宽度是否偏小."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces


def bb(mm, TAB, H, code):
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    x0, y0, x1, y1 = w, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v; b2 = 0
                while vv:
                    if vv & 0x80:
                        x = ci * 8 + b2
                        if x < w:
                            x0 = min(x0, x); x1 = max(x1, x)
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b2 += 1
    return (x0, y0, x1, y1, w)


rep = open(r'<PROJECT_ROOT>\work\dbg_width2.txt', 'w', encoding='utf-8')
for fi in [0, 50, 75]:
    for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                     ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'new')]:
        fh = open(FN, 'rb')
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        faces = load_faces(mm)
        face = faces[fi]; H, TAB = face['h'], face['table']
        rep.write('== %s face%d H=%d ==\n' % (name, fi, H))
        for ch in ['爾', '怎', '的', '一', '身']:
            b = ch.encode('cp932')
            r = bb(mm, TAB, H, (b[0] << 8) | b[1])
            rep.write('%s x0=%d y0=%d x1=%d y1=%d w=%d inkw=%d inkh=%d\n' % (
                ch, r[0], r[1], r[2], r[3], r[4], r[2] - r[0] + 1, r[3] - r[1] + 1))
        mm.close()
rep.close()
print('ok', flush=True)
