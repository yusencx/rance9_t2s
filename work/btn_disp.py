# -*- coding: utf-8 -*-
"""核对：按钮「阿爾喀涅茲的情報」的**显示形态**在原版/新版是否被改过。"""
import zlib, json, io

ROOT = r'<PROJECT_ROOT>'


def perm_table():
    t = bytearray(256)
    for i in range(256):
        v = i; k = bin(i).count('1')
        v = ((v << (8 - k)) | (v >> k)) & 0xFF if k % 2 == 0 else ((v >> (8 - k)) | (v << k)) & 0xFF
        t[i] = v
    return bytes(t)


def ex_decode(p):
    d = open(p, 'rb').read()
    cs = int.from_bytes(d[24:28], 'little')
    tab = perm_table()
    return zlib.decompress(bytes(tab[b] for b in d[32:32 + cs]))


slot = json.load(io.open(ROOT + r'\work\simp_slot_map.json', encoding='utf-8'))
slotinv = {c: ch for ch, c in slot.items()}
cmap = json.load(io.open(ROOT + r'\work\char_map_v3.json', encoding='utf-8'))


def disp(bs):
    out = []
    i = 0
    n = len(bs)
    while i < n:
        b0 = bs[i]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and i + 1 < n:
            code = (b0 << 8) | bs[i + 1]
            ch = bs[i:i + 2].decode('cp932')
            out.append(slotinv[code] if code in slotinv else cmap.get(ch, ch))
            i += 2
        else:
            out.append(chr(b0))
            i += 1
    return ''.join(out)


for tag, path in (('ORIG', ROOT + r'\patch\original\Rance9.ex'),
                  ('NEW', ROOT + r'\release\Rance9.ex')):
    plain = ex_decode(path)
    for nd in ('的情報',):
        for m in [x for x in __import__('re').finditer(nd.encode('cp932'), plain)]:
            a = max(0, m.start() - 40)
            seg = plain[a:m.start() + len(nd.encode('cp932'))]
            s = disp(seg)
            if '的情報' in s and any(k in s for k in ('喀', '卡', '阿', '皮', '琵')):
                print('%s @%-8d %s' % (tag, m.start(), repr(s)))
    print()
# 逐字显示对照
for ch in ('爾', '茲', '涅', '喀'):
    code = ch.encode('cp932')
    print('  %s cp932=%s -> display=%s' % (ch, code.hex(), disp(code)))
