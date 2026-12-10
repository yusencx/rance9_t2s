# -*- coding: utf-8 -*-
"""找出 run 里被重画(dp>=osize)但**不是汉字**的槽: 符号/标点/假名等.
这些本应保留原字形."""
import io, json, mmap, struct, zlib, os, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from collections import Counter

ORIG = '<GAME_DIR>/Rance9Font.fnl'
RUN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
osize = os.path.getsize(ORIG)
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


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


fh = open(RUN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
F = faces(mm)
face = F[0]
nonhan = []
# 遍历所有可能被重画的码: used+text+slot
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
text = json.load(io.open(r'<PROJECT_ROOT>\work\text_chars.json', encoding='utf-8'))
allc = set(used) | set(text) | set(slot.keys())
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
    if dp >= osize:  # 被重画
        cp = ord(ch)
        is_han = (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF)
        if not is_han:
            nonhan.append((ch, code))
mm.close(); fh.close()

rep = io.open(r'<PROJECT_ROOT>\work\dbg_nonhan.txt', 'w', encoding='utf-8')
rep.write('被重画的非汉字槽=%d\n' % len(nonhan))
for ch, code in nonhan:
    rep.write('U+%04X %r code=%04X\n' % (ord(ch), ch, code))
rep.close()
print('nonhan=%d' % len(nonhan), flush=True)
