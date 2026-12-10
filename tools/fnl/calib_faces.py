# -*- coding: utf-8 -*-
"""FNL mass rebuild (mugen-surgical + 11eyes-calibrated).

For each used SJIS code -> simp char (OpenCC t2s + overrides):
  index = fnl_char_to_index(code)
  for each of 76 faces: read orig glyph (w, dp, dc), ink bbox top-down,
  render SimHei at size matching ink height, translate to same bbox origin
  (x0, y0), pack 1-bit MSB-first bottom-up rows, zlib, EOF-append,
  update record (data_pos, data_compsize) in place. Header filesize update.
Skip: dp==0 (missing), simp missing from SimHei (keep orig).
Scale: 3222 codes x 76 faces = 245k renders. PIL ~1-2ms -> ~8min. Run in chunks
with progress + resumable manifest. Memory: stream output file, don't hold all.

Calibration: per-face scale factor from face height ratio? Better per-glyph fit
(ink height match) - but 245k binary searches too slow. Instead: calibrate ONCE
per face using 爾 (representative CJK): size_face s.t. inkh matches. Then reuse
s_face for all chars in that face. CJK ink heights vary little at same size.
Also x-position: center within orig bbox? Use same x0, but if rendered wider than
bbox, center-expand? Keep x0, clip if overflow (rare).

v1 validation first: 3 codes x 4 faces -> preview PNGs, then full run.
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


def load_faces(mm):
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
    return faces


def ink_bbox_topdown(raw, W, H, stride):
    x0, y0, x1, y1 = W, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                for bit in range(8):
                    if v & (0x80 >> bit):
                        x = ci * 8 + bit
                        if x < W:
                            if x < x0:
                                x0 = x
                            if x > x1:
                                x1 = x
                            if tdr < y0:
                                y0 = tdr
                            if tdr > y1:
                                y1 = tdr
    if x1 < 0:
        return None
    return (x0, y0, x1 + 1, y1 + 1)


def fit_size(ch, W, H, target_h):
    lo, hi = 8, max(8, H * 2)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        im = Image.new('L', (W, H), 0)
        ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(SIMHEI, mid), fill=255)
        bb = im.getbbox()
        hh = (bb[3] - bb[1]) if bb else 0
        if hh <= target_h:
            lo = mid
        else:
            hi = mid - 1
    return lo


if __name__ == '__main__':
    import opencc
    cc = opencc.OpenCC('t2s')
    fh = open(FNL_ORIG, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    faces = load_faces(mm)
    # calibrate per-face size with 爾->尔
    idx_er = fnl_char_to_index(0x8EA2)
    sizes = {}
    for fi in (0, 1, 2, 3):
        f = faces[fi]
        w, dp, dc = struct.unpack_from('<HII', mm, f['table'] + idx_er * 10)
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        bb = ink_bbox_topdown(raw, w, f['height'], stride)
        th = bb[3] - bb[1]
        s = fit_size('尔', w, f['height'], th)
        sizes[fi] = (s, bb, w)
        print(f'face{fi} h={f["height"]} w={w} inkh={th} -> SimHei {s}')
    # preview: render 尔 into face0 cell at same bbox origin, save PNG
    s, bb, w = sizes[0]
    H = faces[0]['height']
    stride = (w + 31) // 32 * 4
    im = Image.new('L', (w, H), 0)
    ImageDraw.Draw(im).text((0, 0), '尔', font=ImageFont.truetype(SIMHEI, s), fill=255)
    rbb = im.getbbox()
    print('rendered bbox:', rbb, 'target:', bb)
    cell = Image.new('1', (w, H), 0)
    cell.paste(im.crop(rbb).convert('1'), (bb[0], bb[1]))
    cell.resize((w * 4, H * 4), Image.NEAREST).save(r'<PROJECT_ROOT>\work\preview_er_simp.png')
    print('preview saved')
