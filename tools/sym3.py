# -*- coding: utf-8 -*-
"""渲染 3 个保留原字形的符号, 确认显示正常(非方块)."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
tiles = []
labels = []
for FN, tag in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                ('<PROJECT_ROOT>/run/Rance9Font.fnl', 'run')]:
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
    face = faces[0]; H, TAB = face['h'], face['table']
    for code in [0x8140, 0x8145, 0x81C6]:
        idx = fnl_char_to_index(code)
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        if dp == 0:
            im = Image.new('1', (w, H), 0)
        else:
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
        labels.append('%s-%04X' % (tag, code))
    mm.close()
W = max(t.width for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 6), tiles[0].height + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 6), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_3sym.png')
print('saved ' + ' '.join(labels), flush=True)
