# -*- coding: utf-8 -*-
"""查 躲(槽0xE2DC) / 值(槽0xE9E2) 在字库里到底画成了什么, 以及文本里用的是什么码。"""
import io
import json
import mmap
import os
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image, ImageDraw, ImageFont

R = r'<PROJECT_ROOT>'
FIX = R + r'\patch\fixed\Rance9Font.fnl'
ORIG = R + r'\patch\original\Rance9Font.fnl'
orig_size = os.path.getsize(ORIG)

SLOTS = [(0xE2DC, '躲'), (0xE9E2, '值'), (0xE75D, '躱'), (0x926C, '値')]


def open_mm(p):
    f = open(p, 'rb')
    return f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


fo, mo = open_mm(ORIG)
fn, mn = open_mm(FIX)
faces_o = M.load_faces(mo)
faces_n = M.load_faces(mn)


def glyph(mm, faces, code, fi=42):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[fi]['table'] + idx * 10)
    if cs == 0:
        return None, w, dp, cs
    try:
        raw = zlib.decompress(bytes(mm[dp:dp + cs]))
    except Exception as e:
        return None, w, dp, cs
    st = (w + 31) // 32 * 4
    H = faces[fi]['height']
    im = Image.new('L', (w, H), 0)
    px = im.load()
    for y in range(H):
        for x in range(w):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, H - 1 - y] = 255
    return im, w, dp, cs


print('%-6s %-4s | %-22s | %-22s' % ('码位', '字', '原版(face42)', '成品(face42)'))
for code, ch in SLOTS:
    g1, w1, d1, c1 = glyph(mo, faces_o, code)
    g2, w2, d2, c2 = glyph(mn, faces_n, code)
    def dsc(g, w, dp, cs):
        if cs == 0:
            return '空(cs=0)'
        if g is None:
            return '解压失败'
        bb = g.getbbox()
        return 'w=%d %s ink=%.0f 空墨盒' % (w, '新' if dp >= orig_size else '旧', g.histogram()[255]) if bb else 'w=%d %s 全空' % (w, '新' if dp >= orig_size else '旧')
    print('0x%04X %-4s | %-22s | %-22s' % (code, ch, dsc(g1, w1, d1, c1), dsc(g2, w2, d2, c2)))

# 76 面统计
print()
for code, ch in SLOTS:
    idx = fnl_char_to_index(code)
    for tag, mm, faces in (('原版', mo, faces_o), ('成品', mn, faces_n)):
        nempty = nnew = nold = 0
        for fa in faces:
            w, dp, cs = struct.unpack_from('<HII', mm, fa['table'] + idx * 10)
            if cs == 0:
                nempty += 1
            elif dp >= orig_size:
                nnew += 1
            else:
                nold += 1
        print('0x%04X %s %s: 空=%d 新画=%d 旧=%d' % (code, ch, tag, nempty, nnew, nold))

# --- 文本侧: 部署的 ain 里 躲/值 用的是什么码? ---
print('\n--- 部署 ain 里含 躲/值 的串 ---')
raw = open(R + r'\release\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))
hit = 0
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    d = dec(bytes(body[s:s + ln]))
    # 显示层重建
    disp = ''
    j = 0
    while j < len(d):
        b = d[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < len(d):
            code = (b << 8) | d[j + 1]; j += 2
            if code in sinv:
                disp += sinv[code]
            else:
                try:
                    disp += cm.get(bytes([b, d[j - 1]]).decode('cp932'), bytes([b, d[j - 1]]).decode('cp932'))
                except Exception:
                    disp += '?'
        else:
            j += 1
            disp += chr(b) if 32 <= b < 127 else '?'
    if '躲' in disp or '值' in disp:
        hit += 1
        if hit <= 4:
            print('  显示=%s' % disp[:40])
            print('    字节=%s' % d.hex())
print('命中 %d 条' % hit)
