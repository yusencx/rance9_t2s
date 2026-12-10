# -*- coding: utf-8 -*-
"""读回 fixed fnl 里 10 个标记槽的字形, 渲染成 PNG 看实际画了什么字."""
import json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image

FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
markers = json.load(open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))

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

fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
faces = load_faces(mm)
print('faces', len(faces), flush=True)
face = faces[0]
H, TAB, N = face['height'], face['table'], face['n']
print('face0 H=%d N=%d' % (H, N), flush=True)
tiles = []
rep = open(r'<PROJECT_ROOT>\work\dbg_markercheck.txt', 'w', encoding='utf-8')
for k, code in markers.items():
    idx = fnl_char_to_index(code)
    inb = idx < N
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10) if inb else (0, 0, 0)
    rep.write('marker %s code=%04X idx=%d inbounds=%s w=%d dp=%d dc=%d\n' % (k, code, idx, inb, w, dp, dc))
    if not inb or dp == 0:
        tiles.append(None)
        continue
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('1', (stride * 8, H))
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = raw[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 1
    tiles.append(im)

cols = 10
W = max((t.width for t in tiles if t), default=64)
grid = Image.new('1', (cols * (W + 4), H + 8), 0)
for i, t in enumerate(tiles):
    if t:
        grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\marker_glyphs.png')
print('saved marker_glyphs.png', flush=True)
