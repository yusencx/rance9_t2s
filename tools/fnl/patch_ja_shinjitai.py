# -*- coding: utf-8 -*-
"""外科手术: 把 13 个「日文新字体」码位在**成品 fnl** 上重绘为简体字形。

背景
----
mass_build_surgeon.py 已修好根因(JAS_SHINJITAI 补表), 但成品 Rance9Font.fnl 已存在,
重跑会走"断点续跑"分支, 而该分支的脏读保护 `if dp > orig_size: continue`(orig_size =
原版 fnl 大小 186,700,750) 会把这 13 个槽全部跳过 —— 因为它们在成品里的字形载荷是上一轮
**追加到文件尾部**的(偏移 > orig_size), 于是 flist 为空, tasks=0, 等于什么都没做。

做法
----
直接在成品上追加新字形载荷并把 13 个码位的记录重新指向, 与 mass_build_surgeon.py 完全
相同的渲染路径(_init_w + _render_job, 同面同字号同基线 anchor='ls')。

安全性
------
只 append + 重指向 13*76 条记录 -> [0, eof_old) 区间逐字节不变, 未被重指向的槽仍指向
旧载荷, 因此不会影响任何已完成的字形。脚本自带 sha256 前置校验与备份。
"""
import hashlib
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

OUT = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
ORIG = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
BAK = r'<PROJECT_ROOT>\work\Rance9Font.prev13.fnl'
EXPECT_SHA = 'D3ABCB7D57C0E9A058CD9884D19723AA2E1070BA26900A0DF77E3A163BCB5CC1'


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
    print('OUT sha256 ok (%s)' % cur)

    if not os.path.exists(BAK):
        shutil.copyfile(OUT, BAK)
        print('backup ->', BAK)

    # --- 目标: 源字(码位来源) -> 简体字 ---
    targets = []
    for src, simp in sorted(M.JA_SHINJITAI.items()):
        code = int.from_bytes(src.encode('cp932'), 'big')
        targets.append((code, src, simp))
    print('targets:', ', '.join('%s(0x%04X)->%s' % (s, c, d) for c, s, d in targets))

    f = open(OUT, 'r+b')
    mm = mmap.mmap(f.fileno(), 0)
    filesize = len(mm)
    hdr_fs = struct.unpack_from('<I', mm, 8)[0]
    if hdr_fs != filesize:
        print('ABORT: header filesize %d != 实际 %d' % (hdr_fs, filesize))
        return 1
    faces = M.load_faces(mm)
    print('faces: %d, filesize: %d' % (len(faces), filesize))

    # --- 面校准(逐字与 mass_build_surgeon.main 相同) ---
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
    print('calibrated faces: %d  (%.0fs)' % (len(face_size), time.time() - t0))

    cal = {fi: (face_size[fi], face_base[fi]) for fi in face_size}
    tables = [face['table'] for face in faces]
    M._init_w(ORIG, tables, cal, faces)

    eof = filesize
    n_new = 0
    report = {}
    for code, src, simp in targets:
        idx = fnl_char_to_index(code)
        flist = []
        for fi, face in enumerate(faces):
            if fi not in face_size:
                continue
            w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
            if dp == 0 or w == 0:
                continue
            flist.append((fi, face['height'], w))   # 注意: 不做 dp>orig_size 保护(本意即重绘追加区)
        if not flist:
            print('  %s(0x%04X): 无可用面, 跳过' % (src, code))
            continue
        _c, blobs = M._render_job((code, simp, flist))
        for fi, comp in blobs:
            rec = faces[fi]['table'] + idx * 10
            mm.resize(eof + len(comp))
            mm[eof:eof + len(comp)] = comp
            struct.pack_into('<II', mm, rec + 2, eof, len(comp))
            eof += len(comp)
            n_new += 1
        report[src] = {'code': '0x%04X' % code, 'target': simp, 'faces': len(blobs)}
        print('  %s(0x%04X) -> %s : %d 面' % (src, code, simp, len(blobs)))

    struct.pack_into('<I', mm, 8, eof)
    mm.flush()
    mm.close()
    f.close()

    h = sha256(OUT)
    print('DONE streams=%d size %d -> %d  (%.0fs)' % (n_new, filesize, eof, time.time() - t0))
    print('new sha256:', h)
    json.dump(report, open(r'<PROJECT_ROOT>\work\ja_shinjitai_report.json', 'w',
                           encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
