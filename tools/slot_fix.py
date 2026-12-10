# -*- coding: utf-8 -*-
"""检查 滤/辑 当前分配码是否与其他用途冲突(build 的 paint 集); 冲突则重选."""
import io
import json
import struct
import zlib
import sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
text = json.load(io.open(r'<PROJECT_ROOT>\work\text_chars.json', encoding='utf-8'))
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))

# build 的 paint 集: used(假繁有码) + text(有码) + slotmap
paint_codes = set()
for ch in list(used) + list(text):
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        paint_codes.add((b[0] << 8) | b[1])
for c in slot.values():
    paint_codes.add(c)

# 当前 滤/辑 分配
rep = io.open(r'<PROJECT_ROOT>\work\dbg_slotconflict.txt', 'w', encoding='utf-8')
for ch in ['滤', '辑']:
    code = slot.get(ch)
    rep.write('%s = %04X  in_paint=%s\n' % (ch, code, code in paint_codes))

# 找真正空闲的码: 不在 paint_codes, 不在 slotmap, MSG1/NAME 零出现
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
ms = set()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        ms.update(dec(bytes(body[s:s + ln])).decode('cp932'))
    except Exception:
        pass
name_off = body.find(b'NAME')
q = name_off + 4
ns = set()
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            ns.update(body[q:e].decode('cp932'))
        except Exception:
            pass
    q = e + 1
corpus = ms | ns

free = []
for c1 in range(0xEA, 0x87, -1):
    if not (0x88 <= c1 <= 0x9F or 0xE0 <= c1 <= 0xEA):
        continue
    for c2 in range(0xFC, 0x7F, -1):
        if c2 == 0x7F or not ((0x40 <= c2 <= 0x7E) or (0x80 <= c2 <= 0xFC)):
            continue
        code = (c1 << 8) | c2
        if code in paint_codes:
            continue
        try:
            ch = struct.pack('>H', code).decode('cp932')
        except Exception:
            continue
        if ch in corpus:
            continue
        free.append(code)
rep.write('真正空闲候选=%d, 最高5: %s\n' % (len(free), ['%04X' % c for c in free[:5]]))
# 重选
for ch in ['滤', '辑']:
    code = free.pop(0)
    slot[ch] = code
    rep.write('reselected %s = %04X\n' % (ch, code))
json.dump(slot, io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', 'w', encoding='utf-8'), ensure_ascii=False)
rep.close()
print('ok', flush=True)
