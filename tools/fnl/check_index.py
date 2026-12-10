# -*- coding: utf-8 -*-
"""验index公式: 对used里几个字, 公式index vs 暴力验证(该index处原字形解码是否像该字).
暴力验证法: 取face0, 对字ch, 公式idx处字形渲染成图存档, 肉眼看.
同时验: 公式idx vs idx±1, 看邻槽是什么字(判断是否整体偏移)."""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
FN = '<GAME_DIR>/Rance9Font.fnl'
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
def glyph_img(idx):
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
    return im
tiles = []
labels = []
for ch in ['一', '的', '爾', 'あ']:
    b = ch.encode('cp932')
    code = (b[0] << 8) | b[1] if len(b) == 2 else b[0]
    idx = fnl_char_to_index(code)
    for d in (-1, 0, 1):
        tiles.append(glyph_img(idx + d))
        labels.append('%s%+d' % (ch, d))
W = max(t.width for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 4), H + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 2, grid.height * 2), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_indexcheck.png')
rep = open(r'<PROJECT_ROOT>\work\dbg_indexcheck.txt', 'w', encoding='utf-8')
for ch in ['一', '的', '爾', 'あ']:
    b = ch.encode('cp932')
    code = (b[0] << 8) | b[1] if len(b) == 2 else b[0]
    rep.write('%s code=%04X idx=%d\n' % (ch, code, fnl_char_to_index(code)))
rep.close()
print('saved', flush=True)
