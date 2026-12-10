# -*- coding: utf-8 -*-
"""查slotmap里'玛/实/内'的码, 以及ain[1663]原始字节."""
import io, json, struct, zlib
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for ch in ['玛', '实', '内', '亚', '风', '挥', '产', '违']:
    print(ch, hex(slot[ch]) if ch in slot else 'not-in-slot', flush=True)
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
p = i + 8
slots = []
for _ in range(struct.unpack_from('<I', body, i + 4)[0]):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
start, ln = slots[1663]
rawb = bytes(body[start:start + ln])
print('rawb hex=', rawb.hex(), flush=True)
print('decoded=', dec(rawb).hex(), flush=True)
print('text=', dec(rawb).decode('cp932', errors='replace'), flush=True)
