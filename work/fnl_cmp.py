# -*- coding: utf-8 -*-
"""渲染 fnl 字形对比：原版 vs 成品。看 0x8EA2(爾) 等码位到底被画成了什么字。"""
import io, os, struct, zlib
from PIL import Image

ROOT = r'<PROJECT_ROOT>'
sys_path = ROOT + r'\tools\fnl'
import sys
sys.path.insert(0, sys_path)
from fnl_index import fnl_char_to_index


def load(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'FNA\x00', d[:4]
    filesize = struct.unpack_from('<I', d, 8)[0]
    index_size = struct.unpack_from('<I', d, 12)[0]
    tex_start = 16 + index_size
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
    return d, tex_start, faces


def glyph_img(d, tex_start, tab, idx, ng):
    if idx >= ng:
        return None
    w, dpos, csz = struct.unpack_from('<HII', d, tab + idx * 10)
    if csz == 0:
        return None
    blob = d[dpos:dpos + csz]
    try:
        raw = zlib.decompress(blob)
    except zlib.error:
        raw = zlib.decompress(d[tex_start + dpos:tex_start + dpos + csz])
    stride = (w + 31) // 32 * 4
    h = len(raw) // stride if stride else 0
    im = Image.new('L', (w, max(h, 1)), 0)
    px = im.load()
    for y in range(h):
        for x in range(w):
            byte = raw[y * stride + x // 8]
            if byte >> (7 - (x % 8)) & 1:
                px[x, h - 1 - y] = 255
    return im


CODES = {'0x8AEE基': 0x8AEE, '0x8EA2爾': 0x8EA2, '0xE4DA蒂': 0xE4DA,
         '0x89C4夏': 0x89C4, '0x9561普': 0x9561, '0x9849露': 0x9849}

orig = load(ROOT + r'\patch\original\Rance9Font.fnl')
new = load(ROOT + r'\release\Rance9Font.fnl')

# 选一个较大的面：找 height=224 的面
def pick(fl):
    for i, (h, ng, tab) in enumerate(fl):
        if h == 224:
            return i, h, ng, tab
    return None
oi = pick(orig[2]); ni = pick(new[2])
print('orig face idx=%s h=%s ng=%s' % (oi[0], oi[1], oi[2]))
print('new  face idx=%s h=%s ng=%s' % (ni[0], ni[1], ni[2]))

tiles = []
for label, code in CODES.items():
    idx = fnl_char_to_index(code)
    a = glyph_img(orig[0], orig[1], oi[3], idx, oi[2])
    b = glyph_img(new[0], new[1], ni[3], idx, ni[2])
    print('%-10s index=%-6d orig=%s new=%s' % (label, idx,
          None if a is None else a.size, None if b is None else b.size))
    tiles.append((label, a, b))

CW = max([t[1].width if t[1] else 0 for t in tiles] + [t[2].width if t[2] else 0 for t in tiles] + [64])
CH = max([t[1].height if t[1] else 0 for t in tiles] + [t[2].height if t[2] else 0 for t in tiles] + [64])
out = Image.new('L', (CW * len(tiles), CH * 2), 40)
for k, (label, a, b) in enumerate(tiles):
    for row, img in ((0, a), (1, b)):
        if img is None:
            continue
        out.paste(img, (k * CW + (CW - img.width) // 2, row * CH + (CH - img.height) // 2))
out = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
out.save(ROOT + r'\work\fnl_cmp.png')
print('saved fnl_cmp.png', out.size)
print('列顺序:', list(CODES.keys()))
print('上排=原版，下排=成品')
