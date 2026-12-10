# -*- coding: utf-8 -*-
"""render_check2.py —— 渲染新 fnl 的 14 旧槽(应恢复日语本义) + 14 新槽(应为简体字)."""
import struct, zlib, sys
from PIL import Image
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

OURS = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
OUT = r'<PROJECT_ROOT>\work\slot_check2.png'

OLD = [0xE0D1, 0xE2C1, 0xE3A9, 0xE3C1, 0xE495, 0xE4C1, 0xE597,
       0xE5B3, 0xE5C1, 0xE687, 0xE6BF, 0xE6C1, 0xE8B9, 0xE9C1]
NEW = [0xE042, 0xE044, 0xE046, 0xE048, 0xE04A, 0xE04B, 0xE04C,
       0xE04D, 0xE050, 0xE051, 0xE053, 0xE054, 0xE057, 0xE058]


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


mm = open(OURS, 'rb').read()
faces = load_faces(mm)
f = faces[0]
cell = 76


def row(codes):
    tiles = []
    for c in codes:
        im = render(mm, f, c) or Image.new('L', (cell, 80), 255)
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        if im.width > cell or im.height > cell:
            s = min(cell / im.width, cell / im.height)
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
        tiles.append(im)
    sh = Image.new('L', (cell * len(tiles), cell), 220)
    for i, im in enumerate(tiles):
        sh.paste(im, (i * cell + (cell - im.width) // 2, (cell - im.height) // 2))
    return sh


a = row(OLD)
b = row(NEW)
gap = 20
sheet = Image.new('L', (max(a.width, b.width), a.height + gap + b.height), 255)
sheet.paste(a, (0, 0))
sheet.paste(b, (0, a.height + gap))
sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
sheet.save(OUT)
print('上排=14旧槽(应回日语本义) 下排=14新槽(应=鱼辫谜读让蓝绪线纤畅涨涤尔劲)')
print('saved', OUT)
