# -*- coding: utf-8 -*-
"""看fixed fnl里88EA槽: dp/dc指向哪, 解压后与原版比, 看写回是否成功."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
idx = fnl_char_to_index(0x88EA)
rep = open(r'<PROJECT_ROOT>\work\dbg_88EAptr.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'fixed')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    import os
    size = os.path.getsize(FN)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
    TAB = pos
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    inside = dp + dc <= size
    try:
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        okdec = True
    except Exception as e:
        okdec = False
    rep.write('%s size=%d w=%d dp=%d dc=%d inside=%s decomp=%s\n' % (name, size, w, dp, dc, inside, okdec))
    mm.close()
rep.close()
print('ok', flush=True)
