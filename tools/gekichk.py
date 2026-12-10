# -*- coding: utf-8 -*-
"""确认: (A)原版MSG1是否含 撃 (B)NAME段里 纯'出撃'/'攻撃' 等短标签是否存在
(C)UI文本块(对话外)在NAME段的分布."""
import io
import struct
import zlib

import json
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))


def load(path):
    raw = open(path, 'rb').read()
    return zlib.decompress(raw[16:])


body_o = load(r'<PROJECT_ROOT>\patch\original\Rance9.ain')
body_c = load(r'<PROJECT_ROOT>\run\Rance9.ain')

rep = io.open(r'<PROJECT_ROOT>\work\dbg_geki.txt', 'w', encoding='utf-8')


def msg1_range(b):
    i = b.find(b'MSG1')
    n = struct.unpack_from('<I', b, i + 4)[0]
    p = i + 8
    for _ in range(n):
        ln = struct.unpack_from('<I', b, p)[0]; p += 4 + ln
    return i, p


for tag, b in [('ORIG', body_o), ('CUR', body_c)]:
    a, z = msg1_range(b)
    pat = '撃'.encode('cp932')
    cnt = b[a:z].count(pat)
    rep.write('%s MSG1 内 撃 = %d\n' % (tag, cnt))

# NAME 段里精确等于某串的标签
name_off = body_c.find(b'NAME')
q = name_off + 4
exact = []
while q < len(body_c):
    e = body_c.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            s = body_c[q:e].decode('cp932')
        except Exception:
            s = None
        if s:
            exact.append((q, s))
    q = e + 1
rep.write('\nNAME 段总串=%d\n' % len(exact))
rep.write('\n=== NAME 段里含 撃 的串 ===\n')
for off, s in exact:
    if '撃' in s:
        rep.write('@%d %r\n' % (off, s))
rep.close()
print('ok', flush=True)
