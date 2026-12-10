# -*- coding: utf-8 -*-
"""直接读fixed文件的88EA face0记录: dp/dc/w, 解压看字节, 与原版比."""
import mmap, struct, os, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
idx = fnl_char_to_index(0x88EA)
rep = open(r'<PROJECT_ROOT>\work\dbg_88EAface0.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'fixed')]:
    size = os.path.getsize(FN)
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
    TAB = pos
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    rep.write('%s size=%d H=%d w=%d dp=%d dc=%d declen=%d stale=%s\n' % (
        name, size, h, w, dp, dc, len(raw), dp < 186700750))
    rep.write('  first16=%s\n' % raw[:16].hex())
    mm.close()
rep.close()
print('ok', flush=True)
