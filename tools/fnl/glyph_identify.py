# -*- coding: utf-8 -*-
"""识别: 原版 fnl 中某 SJIS 码的字形到底画的什么字.
方法: 取原版位图 -> 裁墨盒 -> 与候选字的 SimHei 渲染(同高归一)算相似度.
输出 work/glyph_identify.txt"""
import io, mmap, struct, sys, zlib
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

ORIG = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
FIXED = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
SIMHEI = r'C:\Windows\Fonts\simhei.ttf'
OUT = r'<PROJECT_ROOT>\work\glyph_identify.txt'

# 观察到的"假字" -> 我认为的真正意图候选
CASES = {
    '喀': ['喀', '卡', '咯', '嘎', '咖'],
    '雹': ['雹', '尔', '爾', '雨'],
    '涅': ['涅', '麗', '涅', '涅'],
    '鰛': ['鰛', '斯', '兹', '滋'],
    '菲': ['菲', '菲'],
    '奥': ['奥', '奧'],
    '哩': ['哩', '里', '理'],
    '阿': ['阿'],
    '瓦': ['瓦'],
}


def enc(c):
    try:
        return struct.unpack('>H', c.encode('cp932'))[0]
    except Exception:
        return None


def parse(fn):
    fh = open(fn, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return mm, faces


def get_bitmap(mm, face, idx):
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    if dc == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    H = face['h']
    stride = (w + 31) // 32 * 4
    im = Image.new('L', (w, H), 255)
    px = im.load()
    for r in range(H):
        row = raw[r * stride:(r + 1) * stride]
        for c in range(w):
            if (row[c // 8] >> (7 - (c % 8))) & 1:
                px[c, H - 1 - r] = 0
    return im


def norm(im, size=64):
    """裁墨盒 -> 等比缩放到 size 高 -> 居中到 size x size."""
    bb = im.point(lambda v: 255 - v).getbbox()
    if not bb:
        return None
    im = im.crop(bb)
    w, h = im.size
    s = size / max(w, h)
    im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    can = Image.new('L', (size, size), 255)
    can.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    return can


def render_ref(ch, size=64, px=200):
    f = ImageFont.truetype(SIMHEI, px)
    im = Image.new('L', (px * 2, px * 2), 255)
    d = ImageDraw.Draw(im)
    d.text((10, 10), ch, font=f, fill=0)
    return norm(im, size)


def sim(a, b):
    if a is None or b is None:
        return -1
    da = list(a.getdata())
    db = list(b.getdata())
    inter = sum(1 for x, y in zip(da, db) if x < 128 and y < 128)
    union = sum(1 for x, y in zip(da, db) if x < 128 or y < 128)
    return inter / union if union else 0


def identify(im):
    a = norm(im)
    scores = []
    for cand in set(sum(CASES.values(), [])):
        r = render_ref(cand)
        scores.append((sim(a, r), cand))
    scores.sort(reverse=True)
    return scores


o_mm, o_faces = parse(ORIG)
f_mm, f_faces = parse(FIXED)
rep = io.open(OUT, 'w', encoding='utf-8')
for ch, cands in CASES.items():
    code = enc(ch)
    if code is None:
        rep.write('%s: 无码\n' % ch)
        continue
    idx = fnl_char_to_index(code)
    rep.write('\n### 码字 "%s"  SJIS=%04X  index=%d\n' % (ch, code, idx))
    for fi in [0, 40, 75]:
        oi = get_bitmap(o_mm, o_faces[fi], idx)
        fi_im = get_bitmap(f_mm, f_faces[fi], idx)
        if oi is None:
            rep.write('  face%d: 空\n' % fi)
            continue
        a = norm(oi)
        sc = identify(oi)[:4]
        sc_fixed = identify(fi_im)[:3] if fi_im else []
        rep.write('  face%d 原版top: %s\n' % (fi, ', '.join('%s=%.2f' % (c, s) for s, c in sc)))
        rep.write('        补丁top: %s\n' % (', '.join('%s=%.2f' % (c, s) for s, c in sc_fixed)))
rep.close()
print('ok')
