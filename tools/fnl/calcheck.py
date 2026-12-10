# -*- coding: utf-8 -*-
"""验全局校准版: fixed里 一(88EA)/如(9440)/就(8FF1)/脸(E990) 各面墨行数."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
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
rep = open(r'<PROJECT_ROOT>\work\dbg_calcheck.txt', 'w', encoding='utf-8')
for code, tag in [(0x88EA, 'yi'), (0x9440, 'ru'), (0x8FF1, 'jiu'), (0xE990, 'lian')]:
    idx = fnl_char_to_index(code)
    rep.write('== %04X %s ==\n' % (code, tag))
    for fi, face in enumerate(faces):
        H, TAB = face['h'], face['table']
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        rows = sum(1 for sr in range(H) if any(raw[sr * stride:(sr + 1) * stride]))
        y0, y1 = H, -1
        for sr in range(H):
            tdr = (H - 1) - sr
            row = raw[sr * stride:(sr + 1) * stride]
            for ci, v in enumerate(row):
                if v:
                    vv = v; bb = 0
                    while vv:
                        if vv & 0x80:
                            if ci * 8 + bb < w:
                                y0 = min(y0, tdr); y1 = max(y1, tdr)
                        vv = (vv << 1) & 0xFF; bb += 1
        rep.write('face%d H=%d rows=%d cy=%.1f\n' % (fi, H, rows, (y0 + y1) / 2 if y1 >= 0 else -1))
rep.close()
print('ok', flush=True)
