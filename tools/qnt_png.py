# -*- coding: utf-8 -*-
"""解码 QNT(24bpp) 为 PNG, 用于判断豆知识页文字是否烤进图片."""
import io, sys, zlib
from PIL import Image

SRC = sys.argv[1] if len(sys.argv) > 1 else r'<PROJECT_ROOT>\work\childi.qnt'
DST = sys.argv[2] if len(sys.argv) > 2 else r'<PROJECT_ROOT>\work\childi.png'

b = open(SRC, 'rb').read()
assert b[:3] == b'QNT', b[:3]

def gd(off):
    return int.from_bytes(b[off:off + 4], 'little')

if gd(4) == 0:
    hdr = 48
    x0, y0, w, h, bpp = gd(8), gd(12), gd(16), gd(20), gd(24)
    rsv, psz, asz = gd(28), gd(32), gd(36)
else:
    hdr = gd(8)
    x0, y0, w, h, bpp = gd(12), gd(16), gd(20), gd(24), gd(28)
    rsv, psz, asz = gd(32), gd(36), gd(40)

print('hdr=%d %dx%d bpp=%d pixel=%d alpha=%d' % (hdr, w, h, bpp, psz, asz))

# ---- pixel ----
pix = b[hdr:hdr + psz]
uc = ((w + 1) & ~1) * ((h + 1) & ~1) * 3
raw = zlib.decompressobj().decompress(pix)
print('pixel raw=%d need=%d' % (len(raw), uc))
raw = raw + b'\0' * (uc - len(raw))

pic = bytearray(w * h * 3)
j = 0
for i in (2, 1, 0):
    y = 0
    while y < h - 1:
        x = 0
        while x < w - 1:
            pic[(y * w + x) * 3 + i] = raw[j]
            pic[((y + 1) * w + x) * 3 + i] = raw[j + 1]
            pic[(y * w + x + 1) * 3 + i] = raw[j + 2]
            pic[((y + 1) * w + x + 1) * 3 + i] = raw[j + 3]
            j += 4
            x += 2
        if x != w:
            pic[(y * w + x) * 3 + i] = raw[j]
            pic[((y + 1) * w + x) * 3 + i] = raw[j + 1]
            j += 4
        y += 2
    if y != h:
        x = 0
        while x < w - 1:
            pic[(y * w + x) * 3 + i] = raw[j]
            pic[(y * w + x + 1) * 3 + i] = raw[j + 2]
            j += 4
            x += 2
        if x != w:
            pic[(y * w + x) * 3 + i] = raw[j]
            j += 4

for k in range(3):
    for x in range(1, w):
        pic[x * 3 + k] = (pic[(x - 1) * 3 + k] - pic[x * 3 + k]) & 0xFF
for y in range(1, h):
    for k in range(3):
        pic[(y * w) * 3 + k] = (pic[((y - 1) * w) * 3 + k] - pic[(y * w) * 3 + k]) & 0xFF
    for x in range(1, w):
        for k in range(3):
            py = pic[((y - 1) * w + x) * 3 + k]
            px = pic[(y * w + x - 1) * 3 + k]
            pic[(y * w + x) * 3 + k] = (((py + px) >> 1) - pic[(y * w + x) * 3 + k]) & 0xFF

im = Image.frombytes('RGB', (w, h), bytes(pic))
im.save(DST)
print('saved', DST)

# 另存上下翻转版, 便于判断方向
im.transpose(Image.FLIP_TOP_BOTTOM).save(DST.replace('.png', '_flip.png'))
print('saved flip')
