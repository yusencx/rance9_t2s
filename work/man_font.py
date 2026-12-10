# -*- coding: utf-8 -*-
"""Manual 版 fnl 里 0x8EA2/0x9849 画的是什么字？并查 Manual 的 ain 是否含标题人名。"""
import struct, zlib, sys, re
from PIL import Image
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ROOT = r'<PROJECT_ROOT>'
MAN = r'<GAME_DIR>\Manual'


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


def img(d, tab, idx, ng):
    if idx >= ng:
        return None
    w, dp, cs = struct.unpack_from('<HII', d, tab + idx * 10)
    if not cs:
        return None
    raw = zlib.decompress(d[dp:dp + cs])
    st = (w + 31) // 32 * 4
    h = len(raw) // st
    im = Image.new('L', (w, max(h, 1)), 0)
    px = im.load()
    for y in range(h):
        for x in range(w):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, h - 1 - y] = 255
    return im


sets = [
    ('日版原', load(ROOT + r'\patch\original\Rance9Font.fnl')),
    ('我们成品', load(ROOT + r'\release\Rance9Font.fnl')),
    ('Manual版', load(MAN + r'\Rance9Font.fnl')),
]
CODES = [('0x8EA2', 0x8EA2), ('0x9849', 0x9849)]
tiles = []
for label, (d, fl) in sets:
    fi = 42
    h, ng, tab = fl[fi]
    for cl, code in CODES:
        tiles.append((label + cl, img(d, tab, fnl_char_to_index(code), ng)))

CW = max(t[1].width for t in tiles if t[1])
CH = max(t[1].height for t in tiles if t[1])
out = Image.new('L', (CW * 6, CH), 40)
for k, (lab, im) in enumerate(tiles):
    if im:
        out.paste(im, (k * CW, 0))
out.save(ROOT + r'\work\man_cmp.png')
print('man_cmp.png', out.size, '(左3=日版原/我们成品/Manual版 的 0x8EA2，右3=同序的 0x9849)')

print()
print('=== Manual\\Rance9.ain 关键串 ===')
a = open(MAN + r'\Rance9.ain', 'rb').read()
print('ain head=%r size=%d' % (a[:4], len(a)))
try:
    pl = zlib.decompress(a[16:])
    for nd in ['基爾蒂', '基露蒂', '夏普', '親衛隊', '豆知識']:
        for e in ('cp932', 'gbk'):
            try:
                p = nd.encode(e)
            except Exception:
                continue
            n = pl.count(p)
            if n:
                print('  %s/%s -> %d' % (nd, e, n))
except Exception as ex:
    print('解压失败:', ex)
