# -*- coding: utf-8 -*-
"""逐面核对：0x8EA2(爾) 等码位在 76 个面里，原版 vs 成品 是否都被重画。"""
import struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ROOT = r'<PROJECT_ROOT>'


def load(path):
    d = open(path, 'rb').read()
    index_size = struct.unpack_from('<I', d, 12)[0]
    p = 16
    nrf = struct.unpack_from('<I', d, p)[0]; p += 4
    faces = []
    for _ in range(nrf):
        nfa = struct.unpack_from('<I', d, p)[0]; p += 4
        for _ in range(nfa):
            height, uk, ng = struct.unpack_from('<III', d, p); p += 12
            tab = p
            p += ng * 10
            faces.append((height, ng, tab))
    return d, faces


def blob(d, tab, idx, ng):
    if idx >= ng:
        return None
    w, dpos, csz = struct.unpack_from('<HII', d, tab + idx * 10)
    if csz == 0:
        return None
    return zlib.decompress(d[dpos:dpos + csz])


o, of = load(ROOT + r'\patch\original\Rance9Font.fnl')
n, nf = load(ROOT + r'\release\Rance9Font.fnl')
print('faces: orig=%d new=%d' % (len(of), len(nf)))

CODES = [('基', 0x8AEE), ('爾', 0x8EA2), ('露', 0x9849), ('蒂', 0xE4DA),
         ('夏', 0x89C4), ('衛', 0x8971), ('隊', 0x91E0), ('滿', 0x96DE),
         ('進', 0x905B), ('與', 0x97E6), ('則', 0x91A5), ('為', 0x88D7),
         ('強', 0x8BCA), ('劍', 0x8C82), ('報', 0x95F1)]
for ch, code in CODES:
    idx = fnl_char_to_index(code)
    same = diff = 0
    for fi in range(len(of)):
        h1, ng1, t1 = of[fi]
        h2, ng2, t2 = nf[fi]
        a = blob(o, t1, idx, ng1)
        b = blob(n, t2, idx, ng2)
        if a == b:
            same += 1
        else:
            diff += 1
    print('  %s U+%04X idx=%-5d  图相同=%d 已重画=%d' % (ch, code, idx, same, diff))
