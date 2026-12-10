# -*- coding: utf-8 -*-
"""确认 0x81C6(♪) 0x8140(全角空格) 0x8145(・) 在原版各面是否有墨, run 是否一致."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
for code, name in [(0x8140, 'fullwidth-space'), (0x8145, 'nakaguro'), (0x81C6, 'note')]:
    print('== %04X %s ==' % (code, name), flush=True)
    for FN, tag in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                    ('<PROJECT_ROOT>/run/Rance9Font.fnl', 'run')]:
        fh = open(FN, 'rb')
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        pos = 16
        nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        ink = 0
        tot = 0
        idx = fnl_char_to_index(code)
        for _ in range(nr):
            nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
            for _ in range(nf):
                h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
                if idx < ng:
                    w, dp, dc = struct.unpack_from('<HII', mm, pos + idx * 10)
                    tot += 1
                    if dp != 0:
                        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
                        if any(raw):
                            ink += 1
                pos += ng * 10
        print('  %s: faces_with_ink=%d/%d' % (tag, ink, tot), flush=True)
        mm.close()
