# -*- coding: utf-8 -*-
"""别再假设：直接搜「基爾」两字节前缀（8A EE 8E A2）以及「爾蒂」，看有没有漏网的变体码。"""
import zlib, re, io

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


def scan(tag, plain):
    print('==== %s ====' % tag)
    for label, pat in [('基爾', b'\x8a\xee\x8e\xa2'), ('基露', b'\x8a\xee\x98\x49'),
                       ('爾蒂', b'\x8e\xa2\xe4\xda'), ('露蒂', b'\x98\x49\xe4\xda'),
                       ('基・', b'\x8a\xee\x81\x45'), ('爾・', b'\x8e\xa2\x81\x45')]:
        pos = [m.start() for m in re.finditer(re.escape(pat), plain)]
        if pos:
            print('  %-6s cnt=%d offs=%s' % (label, len(pos), pos[:20]))
        else:
            print('  %-6s cnt=0' % label)
    # 所有「基」开头、后接双字节的串，看看有没有别的组合
    print('  --- 所有含 基(8AEE) 的 3 字节序列 ---')
    seen = {}
    for m in re.finditer(b'\x8a\xee', plain):
        seg = plain[m.start():m.start() + 8]
        key = seg[:6].hex()
        seen[key] = seen.get(key, 0) + 1
    for k, v in sorted(seen.items(), key=lambda x: -x[1])[:20]:
        try:
            s = bytes.fromhex(k).decode('cp932', 'replace')
        except Exception:
            s = '?'
        print('    %s x%-5d %r' % (k, v, s))
    print()


scan('ORIGINAL', ex_decode(ROOT + r'\patch\original\Rance9.ex'))
scan('RELEASE', ex_decode(ROOT + r'\release\Rance9.ex'))
