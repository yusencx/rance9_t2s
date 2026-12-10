# -*- coding: utf-8 -*-
"""验surgeon fnl里替罪羊槽: EDE3(让)/EDE2(你)/EDEE(军)/EDEF(战)/EDE1(份)画的什么."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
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
tiles = []
for code in [0xEDE3, 0xEDE2, 0xEDEE, 0xEDEF, 0xEDE1]:
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    print('code=%04X expect=%s w=%d dp=%d dc=%d' % (code, inv.get(code), w, dp, dc), flush=True)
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
grid = Image.new('1', (len(tiles) * (W + 4), H + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_scape5.png')
print('saved', flush=True)
