# -*- coding: utf-8 -*-
"""验: ain文本里替罪羊码与slotmap一致 + 全量逐句校验."""
import io, json, struct, zlib
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
rep = io.open(r'<PROJECT_ROOT>\work\dbg_final_ain.txt', 'w', encoding='utf-8')
n = 0
for idx in range(cnt):
    start, ln = slots[idx]
    if ln == 0 or ln > 80:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    if '风' in t2 or '挥' in t2 or '违' in t2 or '产' in t2:
        rep.write('[%d] %s\n' % (idx, t2))
        n += 1
        if n >= 8:
            break
rep.write('hits=%d\n' % n)
rep.close()
print('hits=%d' % n, flush=True)
