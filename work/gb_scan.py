# -*- coding: utf-8 -*-
"""系统性排查: 部署文本里还残留多少"非通用简体"的日文异体字形。

筛子 = gb2312 可编码性(GB2312 覆盖 6763 个通用简体汉字)。
对每个"有 cp932 码、非替位槽、是汉字、且 gb2312 编不出"的码位 -> 嫌疑。
再对每个嫌疑字做字形比对(成品 fnl 画的 vs SimHei 渲染原字), 确认它确实没被换皮。
"""
import io
import json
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
raw = open(R + r'\release\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
codes = Counter()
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
            codes[(b << 8) | d[j + 1]] += 1; j += 2
        else:
            j += 1


def is_han(c):
    cp = ord(c)
    return (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF)


def gb(c):
    try:
        c.encode('gb2312')
        return True
    except Exception:
        return False


sus = []
for code, n in codes.items():
    if code in sinv:                  # 替位槽 -> 脚本无条件画简体
        continue
    b = bytes([code >> 8, code & 0xFF])
    try:
        x = b.decode('cp932')
    except Exception:
        continue
    if not is_han(x):
        continue
    if gb(x):
        continue                      # 通用简体字集内 -> 正常
    sus.append((n, code, x))
sus.sort(reverse=True)

# 成品字库: 该码位是否被"换皮"(即成品字形 != 原版字形)
fo = open(R + r'\patch\original\Rance9Font.fnl', 'rb')
mo = mmap.mmap(fo.fileno(), 0, access=mmap.ACCESS_READ)
fn = open(R + r'\patch\fixed\Rance9Font.fnl', 'rb')
mn = mmap.mmap(fn.fileno(), 0, access=mmap.ACCESS_READ)
faces_o = M.load_faces(mo)
faces_n = M.load_faces(mn)
FACE = 42


def glyph(mm, faces, code):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[FACE]['table'] + idx * 10)
    if cs == 0:
        return None
    try:
        raw2 = zlib.decompress(bytes(mm[dp:dp + cs]))
    except Exception:
        return None
    st = (w + 31) // 32 * 4
    H = faces[FACE]['height']
    im = Image.new('L', (w, H), 0)
    px = im.load()
    for y in range(H):
        for x in range(w):
            if raw2[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, H - 1 - y] = 255
    return im


def norm(im, S=96):
    bb = im.getbbox()
    return im.crop(bb).resize((S, S), Image.LANCZOS).point(lambda v: 255 if v > 100 else 0) if bb else None


def iou(a, b, S=96):
    if a is None or b is None:
        return -1
    pa, pb = a.load(), b.load()
    inter = uni = 0
    for y in range(S):
        for x in range(S):
            v1, v2 = pa[x, y] > 0, pb[x, y] > 0
            if v1 or v2:
                uni += 1
            if v1 and v2:
                inter += 1
    return inter / uni if uni else 0


out = io.open(R + r'\work\dbg_gb_suspects.txt', 'w', encoding='utf-8')
out.write('部署文本中「非 GB2312 通用简体」且有 cp932 码的汉字, 共 %d 个, 总出现 %d 次\n' %
          (len(sus), sum(x[0] for x in sus)))
out.write('列含义: 次数 码位 字 成品是否换皮(成品字形 vs SimHei原字)\n\n')
n_skin = n_noskin = 0
for n, code, x in sus:
    go = glyph(mo, faces_o, code)
    gn = glyph(mn, faces_n, code)
    changed = iou(norm(go), norm(gn)) < 0.97 if (go and gn) else True
    f = ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf', 200)
    bb = f.getbbox(x)
    if bb:
        im = Image.new('L', (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 0)
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), x, font=f, fill=255)
        ok = iou(norm(gn), norm(im)) > 0.85
    else:
        ok = False
    if changed:
        n_skin += 1
    else:
        n_noskin += 1
    out.write('%5d 0x%04X %s  换皮=%s  成品≈SimHei(原字)=%s\n' %
              (n, code, x, '是' if changed else '否', '是' if ok else '否'))
out.write('\n统计: 已换皮=%d  未换皮=%d\n' % (n_skin, n_noskin))
out.close()
print('suspects=%d 已换皮=%d 未换皮=%d' % (len(sus), n_skin, n_noskin))
