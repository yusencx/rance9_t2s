# -*- coding: utf-8 -*-
"""决定性判定: 成品字库里 0xE2DC/0xE9E2/0xE75D/0x926C 各画成了什么字;
并统计部署 ain 里这几个码各出现多少次。"""
import json
import io
import mmap
import os
import struct
import sys
import zlib
from collections import Counter

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image, ImageDraw, ImageFont

R = r'<PROJECT_ROOT>'
FIX = R + r'\patch\fixed\Rance9Font.fnl'
ORIG = R + r'\patch\original\Rance9Font.fnl'
FACE = 42
orig_size = os.path.getsize(ORIG)

CASES = [(0xE2DC, '躲槽', ['躲', '躱']),
         (0xE9E2, '值槽', ['值', '値']),
         (0xE75D, '躱', ['躱', '躲']),
         (0x926C, '値', ['値', '值'])]


def open_mm(p):
    f = open(p, 'rb')
    return f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


fo, mo = open_mm(ORIG)
fn, mn = open_mm(FIX)
fo2, fo_a = M.load_faces(mo), None
fn2 = M.load_faces(mn)
faces_o, faces_n = M.load_faces(mo), M.load_faces(mn)


def glyph(mm, faces, code):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[FACE]['table'] + idx * 10)
    if cs == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + cs]))
    st = (w + 31) // 32 * 4
    H = faces[FACE]['height']
    im = Image.new('L', (w, H), 0)
    px = im.load()
    for y in range(H):
        for x in range(w):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, H - 1 - y] = 255
    return im


def norm(im, S=96):
    bb = im.getbbox()
    if not bb:
        return None
    return im.crop(bb).resize((S, S), Image.LANCZOS).point(lambda v: 255 if v > 100 else 0)


def iou(a, b, S=96):
    if a is None or b is None:
        return -1
    pa, pb = a.load(), b.load()
    inter = uni = 0
    for y in range(S):
        for x in range(S):
            v1 = pa[x, y] > 0
            v2 = pb[x, y] > 0
            if v1 or v2:
                uni += 1
            if v1 and v2:
                inter += 1
    return inter / uni if uni else 0


def ref(ch, fontpath=r'C:\Windows\Fonts\simhei.ttf', size=200):
    f = ImageFont.truetype(fontpath, size)
    bb = f.getbbox(ch)
    if not bb:
        return None
    im = Image.new('L', (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 0)
    ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), ch, font=f, fill=255)
    return norm(im)


print('成品字库 face42 各码位画的是什么:')
print('%-8s %-6s %s' % ('码位', '备注', '候选 IoU (SimHei)'))
for code, label, cands in CASES:
    g = norm(glyph(mn, faces_n, code))
    o = norm(glyph(mo, faces_o, code))
    row = []
    for c in cands:
        r = ref(c)
        row.append('%s=%.3f' % (c, iou(g, r)))
    orow = []
    for c in cands:
        r = ref(c)
        orow.append('%s=%.3f' % (c, iou(o, r)))
    print('0x%04X %-6s 成品: %s   | 原版: %s' % (code, label, '  '.join(row), '  '.join(orow)))

# --- ain 侧: 各码出现次数 ---
print('\n部署 ain 中这些码的出现次数:')
raw = open(R + r'\release\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
codecnt = Counter()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    d = dec(bytes(body[s:s + ln]))
    j = 0
    while j < len(d):
        b = d[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < len(d):
            codecnt[(b << 8) | d[j + 1]] += 1; j += 2
        else:
            j += 1
for code, label, _c in CASES:
    b = bytes([code >> 8, code & 0xFF])
    try:
        src = b.decode('cp932')
    except Exception:
        src = '?'
    print('  0x%04X (%s / %s): %d 次' % (code, label, src, codecnt.get(code, 0)))
print('  MSG1 总条数 %d' % cnt)
