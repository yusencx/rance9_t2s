# -*- coding: utf-8 -*-
"""render_ex27.py —— 渲染原版 fnl 里 ex 这 27 个槽, 判定是"哈尼喵替位简体"还是"繁体本义"."""
import struct, zlib, sys
from PIL import Image
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ORIG = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
OUT = r'<PROJECT_ROOT>\work\ex27_new2.png'
CODES = [0x88C5, 0x8C9B, 0x8E82, 0x8E8F, 0x8ECC, 0x91DD, 0x92D0, 0x92F7,
         0x93BA, 0x94C4, 0x94CC, 0x94CD, 0x956D, 0x96E1, 0x96FC, 0x9774,
         0x9868, 0x9940, 0x995B, 0x9CF0, 0xE067, 0xE597, 0xE5B3, 0xE5C1,
         0xE64B, 0xE654, 0xE687]


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    fs = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            fs.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return fs


def render(mm, face, code):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if cs == 0 or w == 0:
        return None
    raw = zlib.decompress(mm[dp:dp + cs])
    h = face['height']
    stride = (w + 31) // 32 * 4
    im = Image.new('L', (w, h), 255)
    px = im.load()
    for y in range(h):
        base = (h - 1 - y) * stride
        for x in range(w):
            k = base + x // 8
            if k < len(raw) and raw[k] & (0x80 >> (x % 8)):
                px[x, y] = 0
    return im


mm = open(ORIG, 'rb').read()
f = load_faces(mm)[0]
cell = 72
tiles = []
for c in CODES:
    im = render(mm, f, c) or Image.new('L', (cell, 80), 230)
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if im.width > cell or im.height > cell:
        s = min(cell / im.width, cell / im.height)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
    tiles.append(im)

cols = 14
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('L', (cell * cols, cell * rows), 255)
for i, im in enumerate(tiles):
    r, cc = divmod(i, cols)
    sheet.paste(im, (cc * cell + (cell - im.width) // 2, r * cell + (cell - im.height) // 2))
sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
sheet.save(OUT)
for r in range(rows):
    print('row%d:' % r, ' '.join(
        '%04X=%s' % (CODES[r * cols + i], bytes([CODES[r * cols + i] >> 8, CODES[r * cols + i] & 0xFF]).decode('cp932', 'replace'))
        for i in range(cols) if r * cols + i < len(CODES)))
print('saved', OUT)
