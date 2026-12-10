# -*- coding: utf-8 -*-
"""全码段出现统计: 按首字节分桶, 看哪个区最空."""
import io, zlib
from collections import Counter
raw = open(r'<PROJECT_ROOT>\patch\original\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
cnt = Counter()
for i in range(len(body) - 1):
    b1 = body[i]
    if 0x81 <= b1 <= 0xFC:
        b2 = body[i + 1]
        if (0x40 <= b2 <= 0x7E) or (0x80 <= b2 <= 0xFC):
            if b2 == 0x7F:
                continue
            cnt[(b1 << 8) | b2] += 1
rep = io.open(r'<PROJECT_ROOT>\work\dbg_codezones.txt', 'w', encoding='utf-8')
# 每首字节: 出现过的码数/该区总码数
for c1 in range(0x81, 0xFD):
    total = 0
    used = 0
    zeros = []
    for c2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
        if c2 == 0x7F:
            continue
        total += 1
        code = (c1 << 8) | c2
        if cnt.get(code, 0) > 0:
            used += 1
        elif len(zeros) < 12:
            zeros.append('%04X' % code)
    rep.write('%02X used=%d/%d free=%d e.g.%s\n' % (c1, used, total, total - used, ','.join(zeros)))
rep.close()
print('done', flush=True)
