# -*- coding: utf-8 -*-
"""渲染截图那几行(face50,den=4), 看是否统一."""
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
fi = 50
face = faces[fi]; H, TAB = face['h'], face['table']


def cell(ch):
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


lines = ['唔呒但是你彻底的变成了一个', '风格的老练剑士哦', '就算挥动腰间的不如火', '也不会产生违和感了']
den = 4
strips = []
for line in lines:
    ims = []
    for ch in line:
        t = cell(ch)
        if t is None:
            continue
        W2, H2 = t.size
        bw, bh = W2 // den, H2 // den
        src = t.convert('L')
        px = src.load()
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
    strips.append(ims)
W = max(sum(t.width + 2 for t in ims) for ims in strips)
Htot = sum(max(t.height for t in ims) for ims in strips)
out = Image.new('L', (W, Htot), 0)
y = 0
for ims in strips:
    x = 0
    for t in ims:
        out.paste(t, (x, y)); x += t.width + 2
    y += max(t.height for t in ims)
out = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
out.save(r'<PROJECT_ROOT>\work\dbg_shotline.png')
print('saved', flush=True)
