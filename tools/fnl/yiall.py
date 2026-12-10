# -*- coding: utf-8 -*-
"""全量扫: fixed里所有面的'一'(88EA)槽, 解压后墨行数, 找缩成线的面."""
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
idx = fnl_char_to_index(0x88EA)
rep = open(r'<PROJECT_ROOT>\work\dbg_yiall.txt', 'w', encoding='utf-8')
for fi, face in enumerate(faces):
    H, TAB = face['h'], face['table']
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    rows = 0
    for sr in range(H):
        if any(raw[sr * stride:(sr + 1) * stride]):
            rows += 1
    flag = '' if rows >= 4 else '  <-- THIN!'
    rep.write('face%d H=%d w=%d dc=%d inkrows=%d%s\n' % (fi, H, w, dc, rows, flag))
rep.close()
print('ok', flush=True)
