# -*- coding: utf-8 -*-
"""验surgeon ain: 结构完整 + 抽20句解码看final是否落地(含人名/替罪羊字)."""
import io, json, struct, zlib
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
f = r'<PROJECT_ROOT>\run\Rance9.ain.surgeon'
raw = open(f, 'rb').read()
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_surgeon_verify.txt', 'w', encoding='utf-8')
rep.write('cnt=%d filelen=%d\n' % (cnt, len(raw)))
for idx in [598, 653, 713, 721, 749, 765, 1564, 2201, 2259, 3078, 59496, 62130, 71697, 76424, 79408, 24365, 32018, 43493, 60327, 69550]:
    start, ln = slots[idx]
    t = dec(bytes(body[start:start + ln])).decode('cp932', errors='replace')
    # 替罪羊槽原字还原成简体再显示
    t2 = ''.join(inv.get(c, c) for c in t)
    rep.write('[%d] %s\n' % (idx, t2))
rep.close()
print('ok cnt=%d' % cnt, flush=True)
