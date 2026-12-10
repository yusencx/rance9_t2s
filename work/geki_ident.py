# -*- coding: utf-8 -*-
"""决定性判定：release fnl 里 0x8C82 / 0x9756 / 0xE9CF 画的是哪个字？
用 SimHei 渲染候选字，与 fnl 位图做像素重叠度对比。"""
import struct, zlib, sys, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image, ImageDraw, ImageFont

ROOT = r'<PROJECT_ROOT>'
FACE = 42          # height=224 面
FONTS = [r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\simsun.ttc',
         r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\msjh.ttc']


def load(path):
    d = open(path, 'rb').read()
    p = 16
    nrf = struct.unpack_from('<I', d, p)[0]; p += 4
    faces = []
    for _ in range(nrf):
        nfa = struct.unpack_from('<I', d, p)[0]; p += 4
        for _ in range(nfa):
            h, uk, ng = struct.unpack_from('<III', d, p); p += 12
            t = p; p += ng * 10
            faces.append((h, ng, t))
    return d, faces


def fnl_img(d, fl, code, face=FACE):
    h, ng, t = fl[face]
    idx = fnl_char_to_index(code)
    if idx >= ng:
        return None
    w, dp, cs = struct.unpack_from('<HII', d, t + idx * 10)
    if not cs:
        return None
    raw = zlib.decompress(d[dp:dp + cs])
    st = (w + 31) // 32 * 4
    hh = len(raw) // st
    im = Image.new('L', (w, max(hh, 1)), 0)
    px = im.load()
    for y in range(hh):
        for x in range(w):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, hh - 1 - y] = 255
    return im


def render(ch, size, fontpath):
    f = ImageFont.truetype(fontpath, size)
    bbox = f.getbbox(ch)
    if bbox[2] - bbox[0] == 0:
        return None
    im = Image.new('L', (bbox[2] - bbox[0] + 8, bbox[3] - bbox[1] + 8), 0)
    ImageDraw.Draw(im).text((4 - bbox[0], 4 - bbox[1]), ch, font=f, fill=255)
    return im


def score(a, b):
    """归一化到同尺寸后算 IoU"""
    W, H = 160, 160
    A = a.resize((W, H), Image.LANCZOS).point(lambda v: 255 if v > 100 else 0)
    B = b.resize((W, H), Image.LANCZOS).point(lambda v: 255 if v > 100 else 0)
    pa, pb = A.load(), B.load()
    inter = union = 0
    for y in range(H):
        for x in range(W):
            u = pa[x, y] > 0 or pb[x, y] > 0
            i = pa[x, y] > 0 and pb[x, y] > 0
            if u:
                union += 1
            if i:
                inter += 1
    return inter / union if union else 0


od, of = load(ROOT + r'\patch\original\Rance9Font.fnl')
nd, nf = load(ROOT + r'\release\Rance9Font.fnl')
fp = [f for f in FONTS if os.path.exists(f)]
print('可用字体:', fp)

CASES = [(0x8C82, '撃', ['撃', '擊', '击']),
         (0x9756, '遊', ['遊', '游']),
         (0xE9CF, '槽', ['击', '擊', '撃'])]
for code, label, cands in CASES:
    o = fnl_img(od, of, code)
    n = fnl_img(nd, nf, code)
    print('--- 0x%04X (%s) ---' % (code, label))
    for src, img in (('原版', o), ('成品', n)):
        if img is None:
            print('  %s: 无字形' % src); continue
        best = []
        for ch in cands:
            for f in fp:
                for sz in (200, 210, 224, 240):
                    r = render(ch, sz, f)
                    if r is None:
                        continue
                    best.append((score(img, r), ch, os.path.basename(f), sz))
        best.sort(reverse=True)
        print('  %s(%dx%d) 最像: %s' % (src, img.width, img.height,
              ', '.join('%s@%s/%d=%.3f' % (b[1], b[2], b[3], b[0]) for b in best[:3])))
