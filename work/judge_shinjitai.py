# -*- coding: utf-8 -*-
"""判定式验证:
A) [0,old_eof) 区间逐字节比对(跳过 16B 文件头, 其中 @8=filesize 本应改变);
B) 每个码位: 新字形 vs SimHei(简体目标) / SimHei(日文原字) 的重合度必须"新→目标"胜出。
"""
import mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image, ImageDraw, ImageFont

FIX = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
BAK = r'<PROJECT_ROOT>\work\Rance9Font.prev13.fnl'
FACE = 42

TARGETS = [(int.from_bytes(s.encode('cp932'), 'big'), s, d)
           for s, d in sorted(M.JA_SHINJITAI.items())]


def face_cal(mm, faces):
    """复算该面字号/基线(与构建脚本同法), 用于渲染参照字形。"""
    idx_er = fnl_char_to_index(0x8EA2)
    H = faces[FACE]['height']
    w, dp, dc = struct.unpack_from('<HII', mm, faces[FACE]['table'] + idx_er * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    bb = M.ink_bbox_topdown(raw, w, H, (w + 31) // 32 * 4)
    th = bb[3] - bb[1]
    lo, hi = 8, H * 2
    while lo < hi:
        mid = (lo + hi + 1) // 2
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), '尔', font=ImageFont.truetype(M.SIMHEI, mid), fill=255)
        b2 = im.getbbox(); hh = (b2[3] - b2[1]) if b2 else 0
        if hh <= th: lo = mid
        else: hi = mid - 1
    T = H * 3
    imT = Image.new('L', (w + 40, H * 6), 0)
    ImageDraw.Draw(imT).text((2, T), '尔', font=ImageFont.truetype(M.SIMHEI, lo), fill=255, anchor='ls')
    bT = imT.getbbox()
    return lo, (bb[3] - bT[3] + T) if bT else bb[3]


def glyph(mm, faces, code):
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[FACE]['table'] + idx * 10)
    if not cs or dp == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + cs]))
    st = (w + 31) // 32 * 4
    H = faces[FACE]['height']
    im = Image.new('L', (w, H), 0); px = im.load()
    for y in range(H):
        for x in range(w):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, H - 1 - y] = 255
    return im


def iou(a, b):
    if a is None or b is None: return -1.0
    W = max(a.width, b.width); H = max(a.height, b.height)
    pa, pb = a.load(), b.load()
    inter = union = 0
    for y in range(H):
        for x in range(W):
            va = pa[x, y] if x < a.width and y < a.height else 0
            vb = pb[x, y] if x < b.width and y < b.height else 0
            if va or vb: union += 1
            if va and vb: inter += 1
    return inter / union if union else 0.0


def main():
    fmt = open(FIX, 'rb'); fm = mmap.mmap(fmt.fileno(), 0, access=mmap.ACCESS_READ)
    bmt = open(BAK, 'rb'); bm = mmap.mmap(bmt.fileno(), 0, access=mmap.ACCESS_READ)
    old_eof = len(bm)
    print('A) 前缀比对 (跳过头部16B)')
    n = 0; first = None
    for off in range(0, old_eof, 1 << 22):
        a = fm[off:off + (1 << 22)]; b = bm[off:off + (1 << 22)]
        if off == 0: a, b = a[16:], b[16:]
        if a != b:
            for i in range(min(len(a), len(b))):
                if a[i] != b[i]:
                    p = off + (16 if off == 0 else 0) + i
                    n += 1
                    if first is None:
                        first = p
                        print('   首次差异 @0x%X  old=%s new=%s' % (p, bm[p:p+8].hex(' '), fm[p:p+8].hex(' ')))
    print('   差异字节数 = %d  (old_eof=0x%X)' % (n, old_eof))
    print('   注: 差异应只落在 13 码位*76 面的记录项(每面 10B 内 @+2..+9) 与写坏的 header filesize')

    nf, bf = M.load_faces(fm), M.load_faces(bm)
    size, base = face_cal(bm, bf)
    H = bf[FACE]['height']
    W = max(struct.unpack_from('<H', bm, bf[FACE]['table'] + fnl_char_to_index(c) * 10)[0]
            for c, _, _ in TARGETS)
    print('\nB) 字形判定 (面%d H=%d size=%d base=%d W=%d)' % (FACE, H, size, base, W))
    print('   %-4s %-4s | 新vs目标 新vs原字 | 旧vs原字 旧vs目标 | 判定' % ('原字', '目标'))

    def ref(ch):
        im = Image.new('L', (W, H), 0)
        ImageDraw.Draw(im).text((1, base), ch, font=ImageFont.truetype(M.SIMHEI, size), fill=255, anchor='ls')
        return im

    allok = True
    for code, src, dst in TARGETS:
        new, old = glyph(fm, nf, code), glyph(bm, bf, code)
        rt, rs = ref(dst), ref(src)
        nn_t, nn_s = iou(new, rt), iou(new, rs)
        oo_s, oo_t = iou(old, rs), iou(old, rt)
        ok = (nn_t >= nn_s) and (oo_s >= oo_t)
        allok &= ok
        print('   %-4s %-4s |  %.3f   %.3f  |  %.3f   %.3f  | %s'
              % (src, dst, nn_t, nn_s, oo_s, oo_t, '✔' if ok else '✘'))
    print('\n=> 全部判定: %s' % ('通过 ✔' if allok else '存在异常 ✘'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
