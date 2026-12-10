# -*- coding: utf-8 -*-
"""列出 .ex 中所有「◯◯的情報」按钮标签 —— 对应 31 张豆知識页的标题名。"""
import zlib, re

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


for tag, path in (('ORIG', ROOT + r'\patch\original\Rance9.ex'),
                  ('NEW', ROOT + r'\release\Rance9.ex')):
    plain = ex_decode(path)
    labs = []
    for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xfc][\x40-\xfc]){2,}', plain):
        try:
            s = m.group().decode('cp932')
        except Exception:
            continue
        if s.endswith('的情報') and len(s) <= 10:
            labs.append(s)
    uniq = []
    for s in labs:
        if s not in uniq:
            uniq.append(s)
    print('==== %s  情情報按钮= %d ====' % (tag, len(uniq)))
    for s in uniq:
        print('   %s' % s)
    print()
