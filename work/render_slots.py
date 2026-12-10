# -*- coding: utf-8 -*-
"""render_slots.py —— 对比渲染: 哈尼喵原版 fnl vs 我们改后 fnl 的冲突槽字形."""
import struct, zlib, sys
from PIL import Image
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ORIG = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
OURS = r'<PROJECT_ROOT>\run\Rance9Font.fnl'
OUT = r'<PROJECT_ROOT>\work\conflict_slots.png'

SLOTS = [0xE0D1, 0xE2C1, 0xE3A9, 0xE3C1, 0xE495, 0xE4C1, 0xE597, 0xE5B3,
         0xE5C1, 0xE687, 0xE6BF, 0xE6C1, 0xE8B9, 0xE9C1]


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces


def render(mm, face, code):
    idx = fnl_char_to_index(code)
    if idx <= 0 or idx >= face['n']:
        return None
    w, dp, cs = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if cs == 0 or w == 0:
        return None
    try:
        raw = zlib.decompress(mm[dp:dp + cs])
    except Exception:
        return None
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


def run(path, tag, cell=72):
    mm = open(path, 'rb').read()
    faces = load_faces(mm)
    f = faces[0]   # face0 h=80
    # 裁掉上下空白并统一贴到 cell
    tiles = []
    for c in SLOTS:
        im = render(mm, f, c)
        if im is None:
            im = Image.new('L', (cell, f['height']), 255)
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        tiles.append(im)
    W = cell * len(tiles)
    H = cell
    sheet = Image.new('L', (W, H), 220)
    for i, im in enumerate(tiles):
        if im.width > cell:
            im = im.resize((cell, int(im.height * cell / im.width)))
        if im.height > cell:
            im = im.resize((int(im.width * cell / im.height), cell))
        sheet.paste(im, (i * cell + (cell - im.width) // 2,
                         (cell - im.height) // 2))
    return sheet


a = run(ORIG, 'orig')
b = run(OURS, 'ours')
gap = 24
W = max(a.width, b.width)
sheet = Image.new('L', (W, a.height + gap + b.height), 255)
sheet.paste(a, (0, 0))
sheet.paste(b, (0, a.height + gap))
sheet = sheet.resize((W * 2, sheet.height * 2), Image.NEAREST)
sheet.save(OUT)
print('slots order:', ' '.join('%04X' % c for c in SLOTS))
print('top row = 哈尼喵原版, bottom row = 我们改后')
print('saved', OUT)
