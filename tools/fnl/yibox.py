# -*- coding: utf-8 -*-
"""量原版 vs 新版 face0 一/的 墨盒 topdown 坐标."""
import mmap, struct, sys, zlib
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


def bbox_topdown(raw, W, H, stride):
    x0, y0, x1, y1 = W, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                b = 0
                vv = v
                while vv:
                    if vv & 0x80:
                        x = ci * 8 + b
                        if x < W:
                            x0 = min(x0, x); x1 = max(x1, x)
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b += 1
    return None if x1 < 0 else (x0, y0, x1 + 1, y1 + 1)


rep = open(r'<PROJECT_ROOT>\work\dbg_yibox.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'new')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    faces = load_faces(mm)
    for fi in [0, 10, 30, 50, 75]:
        face = faces[fi]; H, TAB = face['h'], face['table']
        for ch in ['一', '的', '爾']:
            b = ch.encode('cp932')
            code = (b[0] << 8) | b[1]
            idx = fnl_char_to_index(code)
            w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
            raw = zlib.decompress(bytes(mm[dp:dp + dc]))
            bb = bbox_topdown(raw, w, H, (w + 31) // 32 * 4)
            rep.write('%s face%d H=%d %s w=%d bbox=%s\n' % (name, fi, H, ch, w, bb))
    mm.close()
rep.close()
print('ok', flush=True)
