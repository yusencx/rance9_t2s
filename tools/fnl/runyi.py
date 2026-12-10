# -*- coding: utf-8 -*-
"""渲染run fnl里'一边按着'各字大面(face50/75)字形, 看一到底画成什么."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
FN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10


def code_of(ch):
    if ch in slot:
        return slot[ch]
    b = ch.encode('cp932')
    return (b[0] << 8) | b[1]


tiles = []
for fi in [50, 75]:
    face = faces[fi]; H, TAB = face['h'], face['table']
    for ch in ['一', '边', '按', '着']:
        idx = fnl_char_to_index(code_of(ch))
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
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
W = max(t.width for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 4), tiles[0].height + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((int(grid.width * 0.7), int(grid.height * 0.7)), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_run_yi.png')
print('saved', flush=True)
