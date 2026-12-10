# -*- coding: utf-8 -*-
"""验: 文本每个字在fixed fnl里的槽是否都被重画(dp >= orig_size = 新追加)."""
import io, json, mmap, struct, sys, zlib, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
ORIG = '<GAME_DIR>/Rance9Font.fnl'
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
osize = os.path.getsize(ORIG)
text = json.load(io.open(r'<PROJECT_ROOT>\work\text_chars.json', encoding='utf-8'))
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_paintcov.txt', 'w', encoding='utf-8')
nbad = 0
badlist = []
for ch in text:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) != 2:
        continue
    code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    face = faces[0]
    if idx >= face['n']:
        continue
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if dp < osize:
        nbad += 1
        if len(badlist) < 40:
            badlist.append(ch)
rep.write('text_cjk_checked_unpainted=%d\n' % nbad)
rep.write('unpainted=%s\n' % ''.join(badlist))
rep.close()
print('unpainted=%d' % nbad, flush=True)
