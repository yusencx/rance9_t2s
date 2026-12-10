# -*- coding: utf-8 -*-
"""fixed 88EA face0 全片渲染(H=80全高), 看墨到底在哪几行."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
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
face = faces[0]; H, TAB = face['h'], face['table']
idx = fnl_char_to_index(0x88EA)
w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
raw = zlib.decompress(bytes(mm[dp:dp + dc]))
stride = (w + 31) // 32 * 4
rep = open(r'<PROJECT_ROOT>\work\dbg_yirows.txt', 'w', encoding='utf-8')
rep.write('w=%d dp=%d dc=%d\n' % (w, dp, dc))
for tdr in range(H):
    sr = (H - 1) - tdr
    row = raw[sr * stride:(sr + 1) * stride]
    if any(row):
        rep.write('row(topdown)%d nonzero\n' % tdr)
rep.close()
print('ok', flush=True)
