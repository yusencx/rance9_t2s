# -*- coding: utf-8 -*-
"""查 0x8145 在 run 里的 dp 是原区(osize内)还是新追加; 并列出被跳过的所有码."""
import io, json, mmap, struct, os, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
ORIG = '<GAME_DIR>/Rance9Font.fnl'
run = '<PROJECT_ROOT>/run/Rance9Font.fnl'
osize = os.path.getsize(ORIG)
rep = open(r'<PROJECT_ROOT>\work\dbg_8145b.txt', 'w', encoding='utf-8')
for FN, name in [(ORIG, 'orig'), (run, 'run')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
    TAB = pos
    idx = fnl_char_to_index(0x8145)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    rep.write('%s size=%d 8145 w=%d dp=%d dc=%d painted=%s\n' % (name, os.path.getsize(FN), w, dp, dc, dp >= osize))
    mm.close()
# 有没有别的槽被画成'・'的notdef? 检查skip列表
rep.close()
print('ok', flush=True)
