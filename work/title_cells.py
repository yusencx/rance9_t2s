# -*- coding: utf-8 -*-
"""定位豆知識页标题的字形单元, 并识别字体/字号(用未改的 基/蒂/夏/普 做参照)。"""
import struct, zlib, os, sys
from PIL import Image, ImageDraw, ImageFont

W = r'<PROJECT_ROOT>\work'
blob = open(os.path.join(W, 'mamek_chil.qnt'), 'rb').read()
IW, IH = 727, 601
rgb = zlib.decompress(blob[68:172111])
al = zlib.decompress(blob[172111:])
A = Image.frombytes('L', (728, 601), al).crop((0, 0, IW, IH))
px = A.load()

# 标题带
Y0, Y1 = 30, 115
# 连通域(简单扫线: 按列求"是否有着色像素", 再合并相邻列)
colmask = []
for x in range(IW):
    n = sum(1 for y in range(Y0, Y1) if px[x, y] > 200)
    colmask.append(n)
runs = []
s = None
for x in range(IW + 1):
    on = x < IW and colmask[x] > 0
    if on and s is None:
        s = x
    elif not on and s is not None:
        runs.append((s, x - 1)); s = None
# 合并间距 < 6 的段(同一字的笔画间隙)
merged = []
for a, b in runs:
    if merged and a - merged[-1][1] <= 6:
        merged[-1] = (merged[-1][0], b)
    else:
        merged.append((a, b))
print('列段(合并后):')
cells = []
for a, b in merged:
    ys = [y for y in range(Y0, Y1) for x in range(a, b + 1) if px[x, y] > 200]
    if not ys:
        continue
    t, bo = min(ys), max(ys)
    w = b - a + 1
    cells.append((a, b, t, bo))
    print('  x %3d..%3d (w=%3d)  y %3d..%3d (h=%3d)' % (a, b, w, t, bo, bo - t + 1))

open(os.path.join(W, 'dbg_title_cells.txt'), 'w', encoding='utf-8').write(
    '\n'.join('%d %d %d %d' % c for c in cells))

# 用「基」等已知字识别字体: 取宽度最大的几个方框字形逐个试
FONTS = [r'C:\Windows\Fonts\simsun.ttc', r'C:\Windows\Fonts\msmincho.ttc',
         r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf',
         r'C:\Windows\Fonts\msjh.ttc', r'C:\Windows\Fonts\mingliu.ttc',
         r'C:\Windows\Fonts\batang.ttc', r'C:\Windows\Fonts\gulim.ttc']
FONTS = [f for f in FONTS if os.path.exists(f)]
print('\n可用字体:', [os.path.basename(f) for f in FONTS])


def cell_img(c):
    a, b, t, bo = c
    return A.crop((a, t, b + 1, bo + 1))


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
    return inter / uni if uni else 0


def ref(ch, size, fp):
    f = ImageFont.truetype(fp, size)
    bb = f.getbbox(ch)
    im = Image.new('L', (bb[2] - bb[0] + 6, bb[3] - bb[1] + 6), 0)
    ImageDraw.Draw(im).text((3 - bb[0], 3 - bb[1]), ch, font=f, fill=255)
    return im


# 假设从右往左/从左往右的字符序列, 找出 5 个"汉字"单元(排除 ◇ 与 ・)
# 先按宽度筛: 汉字单元大致等宽且较高
print('\n候选字符单元(font match):')
KNOWN = '基爾蒂夏普'
for c in cells:
    im = cell_img(c)
    if im.width < 40 or im.height < 40:
        print('  x%3d..%3d  跳过(过小 %dx%d)' % (c[0], c[1], im.width, im.height))
        continue
    best = []
    for ch in KNOWN:
        for fp in FONTS:
            for size in range(int(im.height * 0.9), int(im.height * 1.35), 3):
                try:
                    r = ref(ch, size, fp)
                except Exception:
                    continue
                best.append((iou(im, r), ch, os.path.basename(fp), size))
    best.sort(reverse=True)
    print('  x%3d..%3d %dx%d -> %s' % (c[0], c[1], im.width, im.height,
          ', '.join('%s@%s/%d=%.3f' % b for b in best[:3])))
