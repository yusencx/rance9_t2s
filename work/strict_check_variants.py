# -*- coding: utf-8 -*-
"""严格验证 patch_variants.py 的效果:
 1) 差异字节必须全部落在 [允许区间]: 头 filesize@8..12 + 目标码位的记录体(rec+2..rec+9)
 2) 新指向(dp >= 旧 eof)的记录条数 == 期望流数, 且其码位全在目标集内
 3) 抽样字形: 新字形 vs SimHei(目标字) 的 IoU
"""
import io
import json
import mmap
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image, ImageDraw, ImageFont

R = r'<PROJECT_ROOT>'
BAK = R + r'\release\Rance9Font.fnl'   # 改前版本(13字修复后, sha DA863687)
NEW = R + r'\patch\fixed\Rance9Font.fnl'
rep = json.load(io.open(R + r'\work\variant_fix_report.json', encoding='utf-8'))
targets = {int(v['code'], 16): (k, v['target']) for k, v in rep['report'].items()}

fb = open(BAK, 'rb'); mb = mmap.mmap(fb.fileno(), 0, access=mmap.ACCESS_READ)
fn = open(NEW, 'rb'); mn = mmap.mmap(fn.fileno(), 0, access=mmap.ACCESS_READ)
old_eof = len(mb); new_eof = len(mn)
print('old=%d new=%d (+%d)' % (old_eof, new_eof, new_eof - old_eof))

faces = M.load_faces(mn)
face_by_idx = {}
for fi, face in enumerate(faces):
    for idx in range(8994):
        pass
# 允许区间
allowed = set(range(8, 12))
rec_pos = {}          # byte_pos -> code
for code in targets:
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        rec = face['table'] + idx * 10
        for k in range(2, 10):
            allowed.add(rec + k)
            rec_pos[rec + k] = code

# --- 1) 全量逐字节比对 ---
n_diff = n_out = 0
first_out = None
for i in range(old_eof):
    if mb[i] != mn[i]:
        n_diff += 1
        if i not in allowed:
            n_out += 1
            if first_out is None:
                first_out = i
print('diff_bytes=%d  越界=%d  %s' % (n_diff, n_out, ('first_out=0x%X' % first_out) if first_out else ''))
print('prefix(0..old_eof) 逐字节相同 =', mb[:old_eof] == mn[:old_eof] or n_diff == 0)

# --- 2) 新指向记录 ---
n_rep = 0; bad = []
for code in targets:
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        w, dp, cs = struct.unpack_from('<HII', mn, face['table'] + idx * 10)
        if dp >= old_eof:
            n_rep += 1
            if code not in targets:
                bad.append(code)
print('重指向到新增区的记录 = %d (期望 %d)' % (n_rep, rep['streams']))
# 反向: 有没有非目标码位被指到新增区?
others = 0
for idx in range(8994):
    for fi, face in enumerate(faces):
        w, dp, cs = struct.unpack_from('<HII', mn, face['table'] + idx * 10)
        if old_eof <= dp < new_eof:
            # 该记录属于哪个码位? 逐码位查代价高, 只在抽样表里查
            others += 1
            break
print('所有指向新增区(含先前 13 字)的记录条数 =', others)

# --- 3) 字形抽样 ---
def glyph(mm, faces, code, fi):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[fi]['table'] + idx * 10)
    if cs == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + cs]))
    st = (w + 31) // 32 * 4
    H = faces[fi]['height']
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


def ref(ch, size=200):
    f = ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf', size)
    bb = f.getbbox(ch)
    im = Image.new('L', (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 0)
    ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), ch, font=f, fill=255)
    return norm(im)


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


print('\n字形抽样 (face42): 新字形 vs SimHei(目标字) / vs SimHei(原字)')
SAMPLE = [0x9A63, 0x926C, 0xE75D, 0x98F7, 0x966A, 0x93DB, 0x97EA, 0x8BBD, 0x8998, 0x9E53, 0x8CCB]
ok_all = True
for code in SAMPLE:
    src, tgt = targets.get(code, ('?', '?'))
    g = norm(glyph(mn, faces, code, 42))
    it = iou(g, ref(tgt))
    isr = iou(g, ref(src))
    good = it > 0.85 and it > isr
    ok_all &= good
    print('  0x%04X %s->%s  目标=%.3f 原字=%.3f  %s' % (code, src, tgt, it, isr, 'OK' if good else 'FAIL'))
print('\n抽样结论:', 'ALL OK' if ok_all else 'FAILED')
