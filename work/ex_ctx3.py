# -*- coding: utf-8 -*-
"""看 767006 / 851398 / 1687438 三处「爾・」的上下文 —— 是不是另一份人名记录。"""
import zlib

ROOT = r'<PROJECT_ROOT>'


def perm_table():
    t = bytearray(256)
    for i in range(256):
        v = i; k = bin(i).count('1')
        v = ((v << (8 - k)) | (v >> k)) & 0xFF if k % 2 == 0 else ((v >> (8 - k)) | (v << k)) & 0xFF
        t[i] = v
    return bytes(t)


d = open(ROOT + r'\release\Rance9.ex', 'rb').read()
cs = int.from_bytes(d[24:28], 'little')
tab = perm_table()
plain = zlib.decompress(bytes(tab[b] for b in d[32:32 + cs]))

for off in (761704, 767006 - 40, 848420, 851398 - 60, 1708216, 1687438 - 60):
    seg = plain[off:off + 200]
    print('---- @%d ----' % off)
    print('  ', repr(seg.decode('cp932', 'replace')))
    print()

print('=== 全部含 8145 且左右为汉字的短串 ===')
import re
seen = []
for m in re.finditer(b'\x81\x45', plain):
    a = m.start()
    seg = plain[max(0, a - 12):a + 14]
    try:
        s = seg.decode('cp932')
    except Exception:
        continue
    if re.search(r'[\u4e00-\u9fff]\u30fb[\u4e00-\u9fff]', s):
        seen.append((a, s))
for a, s in seen[:40]:
    print('  @%-9d %r' % (a, s))
print('  total=%d' % len(seen))
