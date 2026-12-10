# -*- coding: utf-8 -*-
"""可视化: 取一句话, 在当前fixed fnl的若干面里, 按引擎方式(denominator块采样)渲染成一行,
直观看出对齐/大小问题."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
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


def cell(fi, ch):
    face = faces[fi]; H, TAB = face['h'], face['table']
    if ch in slot:
        code = slot[ch]
    else:
        b = ch.encode('cp932')
        code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    if dp == 0:
        return None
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


def downsample(im, den):
    W, H = im.size
    bw, bh = W // den, H // den
    out = Image.new('L', (bw, bh))
    src = im.convert('L')
    px = src.load(); op = out.load()
    for i in range(bh):
        for j in range(bw):
            acc = 0
            for r in range(den):
                for c in range(den):
                    acc += px[j * den + c, i * den + r]
            op[j, i] = acc // (den * den)
    return out


line = '怎样制作时使用了本身的毛发'
for fi, den in [(0, 2), (30, 4), (50, 4), (75, 6)]:
    tiles = [cell(fi, ch) for ch in line]
    ims = [downsample(t, den) for t in tiles if t]
    W = sum(t.width + 2 for t in ims)
    Hh = max(t.height for t in ims)
    strip = Image.new('L', (W, Hh), 0)
    x = 0
    for t in ims:
        strip.paste(t, (x, 0)); x += t.width + 2
    strip = strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST)
    strip.save(r'<PROJECT_ROOT>\work\dbg_line_face%d.png' % fi)
print('saved', flush=True)
