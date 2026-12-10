# -*- coding: utf-8 -*-
"""验pass2: 头布局 + 抽查截图句([874]汉蒂/[弗里克句]/[1564]卡拉) + 全量结构."""
import io, struct, zlib
slot = __import__('json').load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
for f in [r'<PROJECT_ROOT>\patch\original\Rance9.ain',
          r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2']:
    raw = open(f, 'rb').read()
    rep = io.open(r'<PROJECT_ROOT>\work\dbg_pass2head.txt', 'a', encoding='utf-8') if f.endswith('2') else None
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
    if rep:
        rep.write('filelen=%d head=%s cnt=%d\n' % (len(raw), raw[:16].hex(), cnt))
        for idx in [595, 645, 874, 1521, 1557, 1564, 2201, 3078, 598, 653]:
            start, ln = slots[idx]
            t = dec(bytes(body[start:start + ln])).decode('cp932', errors='replace')
            t2 = ''.join(inv.get(c, c) for c in t)
            rep.write('[%d] %s\n' % (idx, t2))
        rep.close()
print('ok', flush=True)
