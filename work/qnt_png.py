# -*- coding: utf-8 -*-
"""QNT v2 = [RGB 728x602 x3bpp][alpha 728x601]。合成 PNG 看页标题。"""
import struct, zlib, os
from PIL import Image

OUT = r'<PROJECT_ROOT>\work'
blob = open(os.path.join(OUT, 'mamek_chil.qnt'), 'rb').read()
w, h = 727, 601
PW, PH = 728, 602
rgb = zlib.decompress(blob[68:68 + 172043])
alpha = zlib.decompress(blob[172111:])
print('rgb=%d (expect %d)  alpha=%d (expect %d)' % (len(rgb), PW * PH * 3, len(alpha), PW * h))

r = Image.frombytes('RGB', (PW, PH), rgb[:PW * PH * 3])
a = Image.frombytes('L', (PW, 601), alpha[:PW * 601])
r = r.crop((0, 0, w, h))
a = a.crop((0, 0, w, h))
out = Image.merge('RGBA', (*r.split(), a))
out = out.transpose(Image.FLIP_TOP_BOTTOM)   # 若上下颠倒再翻
out.save(os.path.join(OUT, 'mamek_chil.png'))
print('saved mamek_chil.png', out.size)
# 也存一份不翻转的，便于判断朝向
out.transpose(Image.FLIP_TOP_BOTTOM).save(os.path.join(OUT, 'mamek_chil_nf.png'))
