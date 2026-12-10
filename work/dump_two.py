# -*- coding: utf-8 -*-
"""dump_two.py —— 字节级 dump 原版 ain 含 0xE597/0xE495 的条目."""
import io, struct, zlib

PATCH = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
REP = r'<PROJECT_ROOT>\work\dbg_dump_two.txt'
rep = io.open(REP, 'w', encoding='utf-8')

raw = open(PATCH, 'rb').read()
body = zlib.decompress(raw[16:])
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
o = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    o.append(body[p:p + ln]); p += ln


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


for target in (b'\xe5\x97', b'\xe4\x95'):
    rep.write('\n########## 含 %s 的条目 ##########\n' % target.hex())
    n = 0
    for i, t in enumerate(o):
        d = dec(t)
        if target in d:
            rep.write('\n[%d] raw = %s\n' % (i, t.hex()))
            rep.write('    dec = %s\n' % d.hex())
            rep.write('    txt = %r\n' % d.decode('cp932', 'replace'))
            # 逐字符定位
            rep.write('    逐2字节: ')
            for k in range(0, len(d) - 1, 2):
                pair = d[k:k + 2]
                try:
                    c = pair.decode('cp932')
                except Exception:
                    c = '?'
                mark = '<<<' if pair == target else ''
                rep.write('%s=%s%s ' % (pair.hex(), c, mark))
            rep.write('\n')
            n += 1
            if n >= 4:
                break
rep.close()
print('ok')
