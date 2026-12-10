# -*- coding: utf-8 -*-
"""从部署ain取截图句, 用其真实字节码渲染, 看是否空白."""
import io, json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_findshot.txt', 'w', encoding='utf-8')
found = None
for idx in range(cnt):
    start, ln = slots[idx]
    if ln == 0 or ln > 120:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    if '违和感' in t2 or '风格' in t2:
        rep.write('[%d] %s\n  codes=%s\n' % (idx, t2, ''.join('%04X' % ((c.encode('cp932')[0] << 8) | c.encode('cp932')[1]) if ord(c) > 127 else '%02X' % ord(c) for c in t)))
        if found is None:
            found = (idx, t)
rep.close()
print('found=%s' % (found[0] if found else None), flush=True)
