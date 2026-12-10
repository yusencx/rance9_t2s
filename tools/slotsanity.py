# -*- coding: utf-8 -*-
"""精查: slot_map 中 尔/卡/吧/对 的槽码; 部署文本 entry 的原始字节; 冲突检测."""
import io, json, struct, zlib
from collections import Counter

WORK = r'<PROJECT_ROOT>\work'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
# char -> code
for ch in '尔卡吧对萨兹斯特':
    print(ch, hex(slot[ch]) if ch in slot else None)
# code -> chars (detect duplicates)
c2c = {}
dup = 0
for ch, code in slot.items():
    if code in c2c:
        dup += 1
    c2c.setdefault(code, []).append(ch)
print('slots=%d  distinct_codes=%d  dup=%d' % (len(slot), len(c2c), dup))
for code in [0xE8B9, 0x9A5C, 0xE9DA, 0x9FB8, 0xE4C9]:
    print('code %04X -> %s' % (code, c2c.get(code)))
# 反转: 这些"假字"本身是否在 slot 里(被子?) 
for ch in '雹鰛喀涅菲':
    print('slot has %s ? %s' % (ch, hex(slot[ch]) if ch in slot else 'NO'))

rep = io.open(WORK + r'\dbg_slotconf.txt', 'w', encoding='utf-8')


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    if idx in (1105, 985, 1361, 2201, 2258):
        tb = dec(bytes(body[s:s + ln]))
        rep.write('[%d] bytes=%s\n' % (idx, tb.hex()))
        try:
            rep.write('      cp932=%r\n' % tb.decode('cp932'))
        except Exception as e:
            rep.write('      decode fail %s\n' % e)
rep.close()
print('ok')
