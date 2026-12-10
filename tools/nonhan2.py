# -*- coding: utf-8 -*-
"""nonhan 需重算: 用新 fixed 文件比对(旧脚本读 run)."""
import io, json, mmap, struct, zlib, os, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ORIG = '<GAME_DIR>/Rance9Font.fnl'
FIX = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
osize = os.path.getsize(ORIG)


def faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    out = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            out.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return out


fh = open(FIX, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
face = faces(mm)[0]
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
text = json.load(io.open(r'<PROJECT_ROOT>\work\text_chars.json', encoding='utf-8'))
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
allc = set(used) | set(text) | set(slot.keys())
nonhan = []
han_painted = 0
for ch in sorted(allc):
    if ord(ch) < 0x80:
        continue
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) != 2:
        continue
    code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    if idx >= face['n']:
        continue
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if dp >= osize:
        cp = ord(ch)
        is_han = (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF)
        if is_han:
            han_painted += 1
        else:
            nonhan.append(ch)
mm.close(); fh.close()
rep = io.open(r'<PROJECT_ROOT>\work\dbg_nonhan2.txt', 'w', encoding='utf-8')
rep.write('汉字已画=%d  非汉字被画=%d\n' % (han_painted, len(nonhan)))
rep.write('非汉字: %s\n' % ''.join(nonhan))
rep.close()
print('han=%d nonhan=%d' % (han_painted, len(nonhan)), flush=True)
