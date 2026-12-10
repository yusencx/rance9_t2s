# -*- coding: utf-8 -*-
"""找SJIS真正零出现码段: 扫ain_body全部双字节码, 找连续10个零出现的高位汉字区码."""
import io, struct, zlib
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_zerocodes.txt', 'w', encoding='utf-8')
# 汉字区高位 0xE0-0xFC 找零出现
zeros = []
for c1 in range(0xE0, 0xFD):
    for c2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
        if c2 == 0x7F:
            continue
        code = (c1 << 8) | c2
        if cnt.get(code, 0) == 0:
            zeros.append(code)
rep.write('total_zero=%d\n' % len(zeros))
# 找连续10个的段
run = []
for c in zeros:
    if run and c == run[-1] + 1:
        run.append(c)
    else:
        if len(run) >= 10:
            rep.write('run %04X-%04X len=%d\n' % (run[0], run[-1], len(run)))
        run = [c]
if len(run) >= 10:
    rep.write('run %04X-%04X len=%d\n' % (run[0], run[-1], len(run)))
# 8140区出现次数(证伪)
for c in (0x8140, 0x8141, 0x8145, 0x8146, 0xB042):
    rep.write('%04X count=%d\n' % (c, cnt.get(c, 0)))
rep.close()
print('done', flush=True)
