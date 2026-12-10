# -*- coding: utf-8 -*-
"""确诊: [721]槽里'德'位实际字节是什么, 反查slotmap看哪个简体字占了ED9E."""
import io, json, struct, zlib
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
print('ED9E holder=%s' % inv.get(0xED9E), flush=True)
print('ED81 holder=%s' % inv.get(0xED81), flush=True)
print('E5A5 holder=%s' % inv.get(0xE5A5), flush=True)
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.surgeon', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
p = i + 8
slots = []
for _ in range(struct.unpack_from('<I', body, i + 4)[0]):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
start, ln = slots[721]
rawb = bytes(body[start:start + ln])
decb = dec(rawb)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_721bytes.txt', 'w', encoding='utf-8')
rep.write('len=%d hex=%s\n' % (ln, decb.hex()))
rep.write('text=%s\n' % decb.decode('cp932', errors='replace'))
rep.close()
print('ok', flush=True)
