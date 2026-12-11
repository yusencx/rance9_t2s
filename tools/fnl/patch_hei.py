# -*- coding: utf-8 -*-
"""外科手术 4: 为「嘿」补画字库（2026-12-11）。

替位码 0xEA7C（原字 黥，文本层零占用）——用于 耶黑黑 / 黑ーーー / 黑休黑休。
机制同 patch_ji_sui_qi.py: EOF 追加载荷 + 重指向 10B 记录；只改该码位 76 面。
"""
import hashlib
import io
import json
import mmap
import os
import shutil
import struct
import sys
import time
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image, ImageDraw, ImageFont

R = r'<PROJECT_ROOT>'
OUT = R + r'\patch\fixed\Rance9Font.fnl'
ORIG = R + r'\patch\original\Rance9Font.fnl'
BAK = R + r'\work\Rance9Font.prev_bahei.fnl'
EXPECT_SHA = '318F67366E16DFAA6251BB2C2D13A622E635040816A5AF3B9BDAE6463090918A'
TARGET = (0xEA7C, '嘿')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest().upper()


def main():
    t0 = time.time()
    cur = sha256(OUT)
    if cur != EXPECT_SHA:
        print('ABORT: OUT sha256 不符\n  expect %s\n  actual %s' % (EXPECT_SHA, cur))
        return 1
    print('OUT sha256 ok')
    if not os.path.exists(BAK):
        shutil.copyfile(OUT, BAK)
        print('backup ->', BAK)

    f = open(OUT, 'r+b')
    mm = mmap.mmap(f.fileno(), 0)
    filesize = len(mm)
    hdr_fs = struct.unpack_from('<I', mm, 8)[0]
    if hdr_fs != filesize:
        print('ABORT: header filesize %d != 实际 %d' % (hdr_fs, filesize))
        return 1
    faces = M.load_faces(mm)
    print('faces: %d, filesize: %d' % (len(faces), filesize))

    # 与 patch_ji_sui_qi 相同的面校准：爾(0x8EA2) 墨盒底边
    idx_er = fnl_char_to_index(0x8EA2)
    face_size, face_base = {}, {}
    for fi, face in enumerate(faces):
        H = face['height']
        w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx_er * 10)
        if dp == 0:
            continue
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        bb = M.ink_bbox_topdown(raw, w, H, stride)
        if not bb:
            continue
        th = bb[3] - bb[1]
        lo, hi = 8, H * 2
        while lo < hi:
            mid = (lo + hi + 1) // 2
            im = Image.new('L', (w, H), 0)
            ImageDraw.Draw(im).text((0, 0), '尔', font=ImageFont.truetype(M.SIMHEI, mid), fill=255)
            b2 = im.getbbox()
            hh = (b2[3] - b2[1]) if b2 else 0
            if hh <= th:
                lo = mid
            else:
                hi = mid - 1
        face_size[fi] = lo
        T = H * 3
        imT = Image.new('L', (w + 40, H * 6), 0)
        ImageDraw.Draw(imT).text((2, T), '尔', font=ImageFont.truetype(M.SIMHEI, lo),
                                 fill=255, anchor='ls')
        bT = imT.getbbox()
        face_base[fi] = (bb[3] - bT[3] + T) if bT else bb[3]
    print('calibrated faces: %d' % len(face_size))

    cal = {fi: (face_size[fi], face_base[fi]) for fi in face_size}
    tables = [face['table'] for face in faces]
    M._init_w(ORIG, tables, cal, faces)

    code, simp = TARGET
    idx = fnl_char_to_index(code)
    flist = []
    for fi, face in enumerate(faces):
        if fi not in face_size:
            continue
        w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
        if dp == 0 or w == 0:
            continue
        flist.append((fi, face['height'], w))
    if not flist:
        print('ABORT: 0x%04X 无可用面' % code)
        return 1
    _c, blobs = M._render_job((code, simp, flist))
    eof = filesize
    for fi, comp in blobs:
        rec = faces[fi]['table'] + idx * 10
        mm.resize(eof + len(comp))
        mm[eof:eof + len(comp)] = comp
        struct.pack_into('<II', mm, rec + 2, eof, len(comp))
        eof += len(comp)
    struct.pack_into('<I', mm, 8, eof)
    mm.flush(); mm.close(); f.close()

    h = sha256(OUT)
    print('DONE 0x%04X -> %s faces=%d size %d -> %d' % (code, simp, len(blobs), filesize, eof))
    print('new sha256:', h)
    json.dump({'code': '0x%04X' % code, 'target': simp, 'faces': len(blobs),
               'sha_before': EXPECT_SHA, 'sha_after': h,
               'size_before': filesize, 'size_after': eof},
              io.open(R + r'\work\fix_hei_report.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
