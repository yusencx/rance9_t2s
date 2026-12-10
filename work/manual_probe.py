# -*- coding: utf-8 -*-
"""(a) Manual 版 fnl 的字形是否未换皮?  (b) .ex 里有没有引用别处字库/字体的串?"""
import struct, zlib, sys, re
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ROOT = r'<PROJECT_ROOT>'
MAN = r'<GAME_DIR>\Manual\Rance9Font.fnl'


def load(path):
    d = open(path, 'rb').read()
    p = 16
    nrf = struct.unpack_from('<I', d, p)[0]; p += 4
    faces = []
    for _ in range(nrf):
        nfa = struct.unpack_from('<I', d, p)[0]; p += 4
        for _ in range(nfa):
            h, uk, ng = struct.unpack_from('<III', d, p); p += 12
            tab = p; p += ng * 10
            faces.append((h, ng, tab))
    return d, faces


def blob(d, tab, idx, ng):
    if idx >= ng:
        return None
    w, dp, cs = struct.unpack_from('<HII', d, tab + idx * 10)
    return zlib.decompress(d[dp:dp + cs]) if cs else None


try:
    md, mf = load(MAN)
    print('Manual fnl: %d faces, size=%d' % (len(mf), len(md)))
    od, of = load(ROOT + r'\patch\original\Rance9Font.fnl')
    for ch, code in [('爾', 0x8EA2), ('露', 0x9849), ('蒂', 0xE4DA), ('劍', 0x8C82)]:
        i = fnl_char_to_index(code)
        a = blob(od, of[42][2], i, of[42][1])
        b = blob(md, mf[42][2], i, mf[42][1])
        same = (a == b)
        print('  %s idx=%d  Manual==日本原版? %s' % (ch, i, same))
except Exception as e:
    print('Manual fnl 读取失败:', e)

print()
print('=== .ex 中的字体/字库引用 ===')
T = ROOT


def perm_table():
    t = bytearray(256)
    for i in range(256):
        v = i; k = bin(i).count('1')
        v = ((v << (8 - k)) | (v >> k)) & 0xFF if k % 2 == 0 else ((v >> (8 - k)) | (v << k)) & 0xFF
        t[i] = v
    return bytes(t)


d = open(ROOT + r'\patch\original\Rance9.ex', 'rb').read()
cs = int.from_bytes(d[24:28], 'little')
tab = perm_table()
plain = zlib.decompress(bytes(tab[b] for b in d[32:32 + cs]))
for kw in (b'.fnl', b'Font', b'font', b'.qnt', '豆知識'.encode('cp932'), '知識'.encode('cp932')):
    pos = [m.start() for m in re.finditer(re.escape(kw), plain)][:6]
    print('  %-12r -> %s' % (kw, pos))
# 标题所在的可读串上下文中找「繪」类字
for m in re.finditer(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc]){3,}', plain):
    try:
        s = m.group().decode('cp932')
    except Exception:
        continue
    if ('標' in s or '見出' in s or 'タイトル' in s) and len(s) < 40:
        print('   @%d %r' % (m.start(), s))
