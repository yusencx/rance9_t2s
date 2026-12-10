# -*- coding: utf-8 -*-
"""用孤立字形 普/夏 识别标题字体与字号。"""
import zlib, os, glob
from PIL import Image, ImageDraw, ImageFont

W = r'<PROJECT_ROOT>\work'
blob = open(os.path.join(W, 'mamek_chil.qnt'), 'rb').read()
al = zlib.decompress(blob[172111:])
A = Image.frombytes('L', (728, 601), al).crop((0, 0, 727, 601))

# 块B: 夏 x470..499, 普 x500..529 ; 块A: ◇326..354, 基355..384, 爾385..414, 蒂415..443
GL = {'夏': (470, 499), '普': (500, 529), '基': (355, 384),
      '爾': (385, 414), '蒂': (415, 443)}

CJK = []
for pat in ('simsun*', 'sim*', 'msmincho*', 'ms*', 'mingliu*', 'ming*',
            'msjh*', 'msyh*', '*mincho*', '*ming*', '*song*', '*sun*',
            'batang*', 'gulim*', '*got*', 'yugoth*', 'meiryo*'):
    CJK += glob.glob(os.path.join(r'C:\Windows\Fonts', pat))
CJK = sorted({f for f in CJK if f.lower().endswith(('.ttf', '.ttc', '.otf'))})
print('候选字体 %d 个' % len(CJK))


def iou(i1, i2):
    Wd = max(i1.width, i2.width); Hd = max(i1.height, i2.height)
    p1, p2 = i1.load(), i2.load()
    inter = uni = 0
    for y in range(Hd):
        for x in range(Wd):
            v1 = p1[x, y] > 128 if x < i1.width and y < i1.height else False
            v2 = p2[x, y] > 128 if x < i2.width and y < i2.height else False
            if v1 or v2: uni += 1
            if v1 and v2: inter += 1
    return inter / uni if uni else 0.0


def tight(im):
    bb = im.getbbox()
    return im.crop(bb) if bb else im


for ch, (a, b) in [('普', GL['普']), ('夏', GL['夏'])]:
    tgt = tight(A.crop((a, 68, b + 1, 116)).point(lambda v: 255 if v > 200 else 0))
    best = []
    for fp in CJK:
        for size in range(30, 60, 1):
            try:
                f = ImageFont.truetype(fp, size)
            except Exception:
                continue
            bb = f.getbbox(ch)
            if not bb or bb[2] - bb[0] < 5:
                continue
            im = Image.new('L', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), 0)
            ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), ch, font=f, fill=255)
            best.append((iou(tgt, tight(im)), os.path.basename(fp), size))
    best.sort(reverse=True)
    print('\n%s 目标 %dx%d  前8:' % (ch, tgt.width, tgt.height))
    for s, n, sz in best[:8]:
        print('   %.3f  %-22s size=%d' % (s, n, sz))
