# -*- coding: utf-8 -*-
"""诊断三件套: 1) 卡拉在ain里到底是什么码; 2) _ 穿插来源(哪个槽画了下划线);
3) 上浮下沉: 对比同面内 几个常用字墨盒底边."""
import io, json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image

# 1. 卡拉码
for w in ['卡拉', '喀拉', '卡', '喀']:
    try:
        print(w, w.encode('cp932').hex())
    except Exception as e:
        print(w, 'NO-CP932')

# 2. _ 下划线槽: ASCII 0x5F 的字形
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
face = faces[0]; H, TAB, N = face['h'], face['table'], face['n']
tiles = []
for ch, name in [('_', 'underscore'), ('・', 'nakaguro-orig'), ('·', 'middle-dot-simp')]:
    b = ch.encode('cp932', errors='ignore')
    if len(b) != 1 and len(b) != 2:
        print(name, 'enc-len', len(b)); continue
    code = b[0] if len(b) == 1 else (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    print('%s code=%04X idx=%d w=%d dp=%d dc=%d' % (name, code, idx, w, dp, dc))
    if dp == 0:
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
    tiles.append((name, im))
W = max(t.width for _, t in tiles)
grid = Image.new('1', (len(tiles) * (W + 4), H + 8), 0)
for i, (_, t) in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 4, grid.height * 4), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_uscore.png')
print('saved dbg_uscore.png')
