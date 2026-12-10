# -*- coding: utf-8 -*-
"""按引擎方式(整块下采样)渲染截图那几句, 直观核验对齐."""
import json, mmap, struct, sys, zlib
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


def cell(tab, H, ch):
    if ch in slot:
        code = slot[ch]
    else:
        try:
            b = ch.encode('cp932')
        except Exception:
            return None
        code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, tab + idx * 10)
    if dp == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('L', (stride * 8, H), 0)
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = raw[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 255
    return im


sents = ['一边按着帽沿一边发表感想。', '变装用的胡须。', '巴顿不用做任何手脚来着。']
fi, den = 50, 2
face = faces[fi]; H, TAB = face['h'], face['table']
rows = []
for s in sents:
    ims = []
    for ch in s:
        t = cell(TAB, H, ch)
        if t is None:
            continue
        bw, bh = t.width // den, t.height // den
        px = t.load()
        o = Image.new('L', (bw, bh))
        op = o.load()
        for i in range(bh):
            for j in range(bw):
                acc = 0
                for r in range(den):
                    for c in range(den):
                        acc += px[j * den + c, i * den + r]
                op[j, i] = acc // (den * den)
        ims.append(o)
    rows.append(ims)
W = max(sum(t.width + 1 for t in ims) for ims in rows)
Ht = sum(max(t.height for t in ims) for ims in rows)
out = Image.new('L', (W, Ht), 0)
y = 0
for ims in rows:
    x = 0
    for t in ims:
        out.paste(t, (x, y)); x += t.width + 1
    y += max(t.height for t in ims)
out.save(r'<PROJECT_ROOT>\work\dbg_sents.png')
print('saved %dx%d' % (W, Ht), flush=True)
