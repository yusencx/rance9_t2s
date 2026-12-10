# -*- coding: utf-8 -*-
"""外科手术 2: 把 97 个「日文异体/新字体」码位在**成品 fnl** 上重绘为规范简体字形。

与 patch_ja_shinjitai.py 同一机制(追加载荷 + 重指向记录, 不做 dp>orig_size 保护),
只是目标表由 work/dbg_unfixed.txt(107 个非 GB2312 码位) 经 Override/Exclude 推导而来。

判定:
  目标 = OVERRIDE.get(字)  或  t2s(jp2t(字))      (OpenCC 两步链)
  目标 == 原字(OpenCC 无操作) 或 在 EXCLUDE 里 -> 跳过(保留原形)

安全性: 只 append + 重指向目标码位的记录 -> [0, eof_old) 逐字节不变。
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
from opencc import OpenCC
from PIL import Image, ImageDraw, ImageFont

R = r'<PROJECT_ROOT>'
OUT = R + r'\patch\fixed\Rance9Font.fnl'
ORIG = R + r'\patch\original\Rance9Font.fnl'
BAK = R + r'\work\Rance9Font.prev13.fnl'
EXPECT_SHA = 'DA863687885953F0A8677DCDA788B662A86850441FEF45BE87DA0133E0BF9AAF'

# 手写覆盖(OpenCC 两步链覆盖不到的, 以及会转错的)
OVERRIDE = {
    '喞': '唧', '値': '值', '偸': '偷', '頬': '颊', '呑': '吞', '隷': '隶',
    '躱': '躲', '汚': '污', '朶': '朵', '搾': '榨', '焔': '焰', '痺': '痹',
    '戸': '户', '妬': '妒', '倶': '俱', '喩': '喻', '閙': '闹', '砲': '炮',
    '駄': '驮', '姉': '姐', '娯': '娱', '鼈': '鳖', '劵': '券', '隣': '邻',
    '躙': '躏', '覊': '羁',
    '郷': '乡',          # t2s(jp2t) 给「鄕」(非简体), 必须纠正
}
# 保留原形: 日语国字 / 中文合法字 / 独立字
EXCLUDE = {'込', '働', '揃', '丼', '琲', '皀', '瞭', '薙', '襌', '戻'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest().upper()


def build_targets():
    jp2t, t2s = OpenCC('jp2t'), OpenCC('t2s')
    targets, kept = [], []
    rows = []
    for line in io.open(R + r'\work\dbg_unfixed.txt', encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) < 3:
            continue
        n, code, ch = int(parts[0]), int(parts[1], 16), parts[2]
        rows.append((n, code, ch))
    for n, code, ch in rows:
        if ch in EXCLUDE:
            kept.append((n, code, ch, 'EXCLUDE'))
            continue
        tgt = OVERRIDE.get(ch) or t2s.convert(jp2t.convert(ch))
        if tgt == ch or len(tgt) != 1:
            kept.append((n, code, ch, 'OpenCC无操作'))
            continue
        targets.append((n, code, ch, tgt))
    return targets, kept


def main():
    t0 = time.time()
    cur = sha256(OUT)
    if cur != EXPECT_SHA:
        print('ABORT: OUT sha256 不符\n  expect %s\n  actual %s' % (EXPECT_SHA, cur))
        return 1
    print('OUT sha256 ok')

    targets, kept = build_targets()
    log = io.open(R + r'\work\variant_fix_log.txt', 'w', encoding='utf-8')
    log.write('重绘 %d 个码位; 保留 %d 个\n\n【重绘】\n' % (len(targets), len(kept)))
    for n, code, ch, tgt in sorted(targets, key=lambda x: -x[0]):
        log.write('  %5d 0x%04X  %s -> %s\n' % (n, code, ch, tgt))
        f = ImageFont.truetype(M.SIMHEI, 200)
        if not f.getbbox(tgt):
            log.write('     !! SimHei 无此字\n')
    log.write('\n【保留】\n')
    for n, code, ch, why in kept:
        log.write('  %5d 0x%04X  %s  (%s)\n' % (n, code, ch, why))
    log.close()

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
    print('faces: %d, filesize: %d, targets: %d' % (len(faces), filesize, len(targets)))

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
    for n, code, src, simp in sorted(targets, key=lambda x: -x[0]):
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
        report[src] = {'code': '0x%04X' % code, 'target': simp, 'n': n, 'faces': len(blobs)}
        print('  %s(0x%04X) -> %s : %d 面  (%.0fs)' % (src, code, simp, len(blobs), time.time() - t0))

    struct.pack_into('<I', mm, 8, eof)
    mm.flush()
    mm.close()
    f.close()

    h = sha256(OUT)
    print('DONE streams=%d size %d -> %d  (%.0fs)' % (n_new, filesize, eof, time.time() - t0))
    print('new sha256:', h)
    json.dump({'report': report, 'kept': [[n, '0x%04X' % c, ch, w] for n, c, ch, w in kept],
               'sha_before': EXPECT_SHA, 'sha_after': h, 'streams': n_new},
              io.open(R + r'\work\variant_fix_report.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
