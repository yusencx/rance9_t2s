# -*- coding: utf-8 -*-
"""探针：豆知識「◇人名・姓」标题到底存在哪 —— .ex 原文 vs 新版，并输出上下文。"""
import io, re, sys, zlib

ROOT = r'<PROJECT_ROOT>'


def perm_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = bin(i).count('1')
        if tmp % 2 == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


def ex_decode(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'HEAD' and d[8:12] == b'EXTF', d[:16]
    csize = int.from_bytes(d[24:28], 'little')
    tab = perm_table()
    raw = bytes(tab[b] for b in d[32:32 + csize])
    return zlib.decompress(raw)


def dump(tag, data):
    s = data.decode('cp932', errors='replace')
    print('==== %s  len=%d ====' % (tag, len(data)))
    for needle in ('基爾蒂', '基露蒂', '夏普', '◇'):
        idxs = [m.start() for m in re.finditer(re.escape(needle), s)]
        print('  %-6s cnt=%d  offs=%s' % (needle, len(idxs), idxs[:20]))
    # 以「夏普」为中心打印上下文（按字符）
    for m in re.finditer('夏普', s):
        a = max(0, m.start() - 40)
        print('   ctx@%d: %s' % (m.start(), s[a:m.start() + 20].replace('\n', '\\n')))
    print()


orig = ex_decode(ROOT + r'\patch\original\Rance9.ex')
new = ex_decode(ROOT + r'\release\Rance9.ex')
dump('ORIGINAL Rance9.ex', orig)
dump('RELEASE  Rance9.ex', new)
