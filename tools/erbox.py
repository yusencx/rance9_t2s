# -*- coding: utf-8 -*-
"""量: 原版爾(0x8EA2) vs 新版尔(0x8EA2, 已换皮) 的墨盒, 看基线锚是否合理."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
idx = fnl_char_to_index(0x8EA2)
rep = open(r'<PROJECT_ROOT>\work\dbg_erbox.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/run/Rance9Font.fnl', 'new')]:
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
    for fi in [0, 20, 50, 75]:
        face = faces[fi]; H, TAB = face['h'], face['table']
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
        rep.write('%s face%d H=%d 爾box=(%d,%d,%d,%d) inkH=%d\n' % (name, fi, H, x0, y0, x1, y1, y1 - y0 + 1))
    mm.close()
rep.close()
print('ok', flush=True)
