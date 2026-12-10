# -*- coding: utf-8 -*-
"""找ain里'汉蒂?卡拉'条目, 打印分隔符真实码 + 渲染其字形."""
import io, json, mmap, struct, sys, zlib, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
rep = io.open(r'<PROJECT_ROOT>\work\dbg_dotentry.txt', 'w', encoding='utf-8')
for idx in range(cnt):
    start, ln = slots[idx]
    if ln == 0 or ln > 80:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    if '卡拉' in t2 and ('蒂' in t2 or '蒂' in t2):
        codes = []
        for c in t:
            o = ord(c)
            if o < 128:
                codes.append('%02X' % o)
            else:
                bb = c.encode('cp932')
                codes.append('%04X' % ((bb[0] << 8) | bb[1]))
        rep.write('[%d] %s\n  %s\n' % (idx, t2, ' '.join(codes)))
rep.close()

# 渲染 0x8145 在 face0 与 face50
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
idx = fnl_char_to_index(0x8145)
tiles = []
for fi in [0, 30, 50, 75]:
    face = faces[fi]; H, TAB = face['h'], face['table']
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    rawg = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('1', (stride * 8, H))
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = rawg[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 1
    tiles.append(im)
W = max(t.width for t in tiles)
Hh = max(t.height for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 4), Hh + 8), 0)
for i2, t in enumerate(tiles):
    grid.paste(t, (i2 * (W + 4), 4))
grid = grid.resize((grid.width * 2, grid.height * 2), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_dot.png')
print('ok', flush=True)
