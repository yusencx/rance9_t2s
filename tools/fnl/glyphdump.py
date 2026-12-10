# -*- coding: utf-8 -*-
"""导出指定 SJIS 码在 原版/补丁 fnl 各面的字形位图为 PNG, 用于目视对比."""
import io, mmap, struct, sys, zlib
from PIL import Image, ImageDraw
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ORIG = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
FIXED = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
OUT = r'<PROJECT_ROOT>\work\glyphdump_orig_vs_fixed.png'

# 待查码 (字符->SJIS码)
CHARS = ['喀', '哩', '阿', '雹', '涅', '鰛', '菲', '奥', '斯', '瓦']


def enc(c):
    try:
        b = c.encode('cp932')
        return struct.unpack('>H', b)[0]
    except Exception:
        return None


def parse(fn):
    fh = open(fn, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return mm, faces


def bitmap(mm, face, idx):
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if dc == 0:
        return None, w
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    return raw, w


o_mm, o_faces = parse(ORIG)
f_mm, f_faces = parse(FIXED)
FACE_IDX = [0, 20, 40, 60, 75]

SCALE = 2
PAD = 8
cell_h = 0
imgs = []  # (label, PIL.Image) rows
rows = []
for ch in CHARS:
    code = enc(ch)
    imgs_row = []
    for fi in FACE_IDX:
        for tag, mm, faces in [('O', o_mm, o_faces), ('F', f_mm, f_faces)]:
            face = faces[fi]
            idx = fnl_char_to_index(code)
            raw, w = bitmap(mm, face, idx)
            H = face['h']
            stride = (w + 31) // 32 * 4
            im = Image.new('L', (max(1, stride * 8), H), 255)
            if raw is not None:
                px = im.load()
                for r in range(H):
                    row = raw[r * stride:(r + 1) * stride]
                    for c in range(w):
                        byte = row[c // 8]
                        bit = (byte >> (7 - (c % 8))) & 1
                        if bit:
                            px[c, H - 1 - r] = 0
            im = im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)
            imgs_row.append(('%s f%d' % (tag, fi), im))
            cell_h = max(cell_h, im.height)
    rows.append((ch, code, imgs_row))

# 计算画布
gapx = 6
gapy = 22
col_w = []
for ch, code, imgs_row in rows:
    for i, (lab, im) in enumerate(imgs_row):
        while len(col_w) <= i:
            col_w.append(0)
        col_w[i] = max(col_w[i], im.width)
total_w = sum(col_w) + gapx * (len(col_w) - 1) + 2 * PAD
total_h = PAD + len(rows) * (cell_h + gapy) + PAD
canvas = Image.new('RGB', (total_w, total_h), (255, 255, 255))
dr = ImageDraw.Draw(canvas)
y = PAD
for ch, code, imgs_row in rows:
    x = PAD
    dr.text((x, y - 14), '%s U+%04X SJIS=%s' % (ch, ord(ch), hex(code) if code else 'NA'), fill=(200, 0, 0))
    y2 = y
    for i, (lab, im) in enumerate(imgs_row):
        dr.text((x, y2 - 12), lab, fill=(0, 0, 200))
        canvas.paste(im, (x, y2))
        x += col_w[i] + gapx
    y += cell_h + gapy
canvas.save(OUT)
print('saved', OUT, 'face heights', [o_faces[i]['h'] for i in FACE_IDX])
