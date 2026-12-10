# -*- coding: utf-8 -*-
"""渲染 fixed fnl 里 皮/古/利/希/卡拉 相关槽 + 几个常用字, 看看到底画成了什么."""
import mmap, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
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
chars = ['皮', '古', '利', '希', '喀', '拉', '的', '怎', '那', '分']
tiles = []
face = faces[0]; H, TAB, N = face['h'], face['table'], face['n']
for ch in chars:
    b = ch.encode('cp932')
    code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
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
    tiles.append((ch, code, im))
cols = len(tiles)
W = max(t.width for _, _, t in tiles)
grid = Image.new('1', (cols * (W + 4), H + 8), 0)
for i, (_, _, t) in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_slots.png')
rep = open(r'<PROJECT_ROOT>\work\dbg_slots.txt', 'w', encoding='utf-8')
for ch, code, _ in tiles:
    rep.write('%s code=%04X\n' % (ch, code))
rep.close()
print('saved', flush=True)
