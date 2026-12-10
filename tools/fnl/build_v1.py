# -*- coding: utf-8 -*-
"""FNL builder v1: spec-correct repaint (libsys4/xsystem4 model).

File: header16 (FNA\\0, uk=0, filesize, index_size) + index block
  (nr_fonts, fonts[nr_faces, faces[height, uk, nr_glyphs, glyphs[10B]]])
Glyph record: u16 width, u32 data_pos, u32 data_compsize.
Lookup: index = fnl_char_to_index(SJIS-BE-code); bitmap 1-bit MSB-first,
  stride=(width+31)//32*4, bottom-up rows, zlib compressed.
Render sizes: font_fnl.c downscales fullsize by denominator 1..12 (not stored).

Rebuild (mugen-surgical): ORIG bytes base, EOF-append new streams, in-place
update of glyph records only + header filesize. No table resize.

Stage A (this script): mapping + calibration + single-code E2E test.
"""
import json
import mmap
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

from PIL import Image, ImageDraw, ImageFont

FNL_ORIG = '<GAME_DIR>/Rance9Font.fnl'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'


def load_faces(path):
    fh = open(path, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr_fonts = struct.unpack_from('<i', mm, pos)[0]
    pos += 4
    faces = []
    for _ in range(nr_fonts):
        nf = struct.unpack_from('<i', mm, pos)[0]
        pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos)
            pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng})
            pos += ng * 10
    return fh, mm, faces


def get_bitmap(mm, face, index):
    h = face['height']
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + index * 10)
    if dp == 0:
        return None, (w, 0, 0)
    comp = bytes(mm[dp:dp + dc])
    stride = (w + 31) // 32 * 4
    size = stride * h
    out = zlib.decompress(comp)
    assert len(out) == size, (len(out), size)
    return out, (w, dp, dc)


def ink_bbox_topdown(raw, W, H, stride):
    """raw bottom-up -> ink bbox in top-down coords (x0,y0,x1,y1 excl)."""
    xs, ys = [], []
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                for bit in range(8):
                    if v & (0x80 >> bit):
                        x = ci * 8 + bit
                        if x < W:
                            xs.append(x)
                            ys.append(tdr)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def render_1bit_topdown(ch, px, W, H):
    font = ImageFont.truetype(SIMHEI, px)
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).text((0, 0), ch, font=font, fill=255)
    return im


def ink_h(im):
    bbox = im.getbbox()
    return (bbox[3] - bbox[1]) if bbox else 0


if __name__ == '__main__':
    fh, mm, faces = load_faces(FNL_ORIG)
    print('faces:', len(faces), 'heights:', sorted(set(f['height'] for f in faces)))

    # mapping size
    used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))
    print('used CJK:', len(used['chars']))

    # reference: 爾 index + per-face ink heights (face0-2)
    idx = fnl_char_to_index(0x8EA2)
    for fi in range(3):
        raw, (w, dp, dc) = get_bitmap(mm, faces[fi], idx)
        stride = (w + 31) // 32 * 4
        bb = ink_bbox_topdown(raw, w, faces[fi]['height'], stride)
        print(f'face{fi} h={faces[fi]["height"]} w={w} inkbb={bb} inkh={bb[3]-bb[1] if bb else 0}')

    # calibrate SimHei size for face0 to match 爾 ink height (54, top-down)
    import opencc
    cc = opencc.OpenCC('t2s')
    simp = cc.convert('爾')
    print('爾 ->', ascii(simp))
    W, H = 60, 80
    target = 54
    lo, hi = 8, 200
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ink_h(render_1bit_topdown(simp, mid, W, H)) <= target:
            lo = mid
        else:
            hi = mid - 1
    print('face0 SimHei size for inkh=54:', lo,
          'actual:', ink_h(render_1bit_topdown(simp, lo, W, H)))
    # baseline: also match bbox top (orig y0=14)
    im = render_1bit_topdown(simp, lo, W, H)
    print('rendered bbox:', im.getbbox())
