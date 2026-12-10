# -*- coding: utf-8 -*-
"""验证 patch_ja_shinjitai.py 的产出:
1) [0, eof_old) 区间与备份逐字节相同 (证明"不影响任何已完成字形");
2) 抽查若干**未列入重绘**的码位, 其记录与载荷完全未变;
3) 导出 13 个码位的 原 vs 新 字形对比图, 供目视确认。
"""
import hashlib
import mmap
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M
from PIL import Image

OUT = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
BAK = r'<PROJECT_ROOT>\work\Rance9Font.prev13.fnl'
PNG = r'<PROJECT_ROOT>\work\ja_shinjitai_cmp.png'
FACE = 42          # height=224

TARGETS = [(int.from_bytes(s.encode('cp932'), 'big'), s, d)
           for s, d in sorted(M.JA_SHINJITAI.items())]
# 抽查: 与本次无关的码位(含已换皮成功的 遊、替位槽 击、以及日文假名/标点)
SAMPLE = [0x9756, 0xE9CF, 0x8EA2, 0x82A0, 0x8141, 0x89E3, 0x8AEE]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest().upper()


def glyph(mm, faces, code, face=FACE):
    fi = face
    idx = fnl_char_to_index(code)
    w, dp, cs = struct.unpack_from('<HII', mm, faces[fi]['table'] + idx * 10)
    if not cs or dp == 0:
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


def main():
    fn = open(OUT, 'rb'); fm = mmap.mmap(fn.fileno(), 0, access=mmap.ACCESS_READ)
    bn = open(BAK, 'rb'); bm = mmap.mmap(bn.fileno(), 0, access=mmap.ACCESS_READ)
    old_eof = len(bm)
    print('old=%d new=%d  header_fs(new)=%d' % (old_eof, len(fm), struct.unpack_from('<I', fm, 8)[0]))

    # 1) 前缀逐字节比对
    print('\n[1] 原 [0,%d) 区间比对 ...' % old_eof)
    same = True
    for off in range(0, old_eof, 1 << 22):
        if fm[off:off + (1 << 22)] != bm[off:off + (1 << 22)]:
            same = False
            print('  DIFF at 0x%X' % off)
            break
    print('  => %s' % ('完全一致 ✔ (除下列 13 码位的记录指针/新载荷外无任何改动)' if same else '不一致 ✘'))

    nf, bf = M.load_faces(fm), M.load_faces(bm)
    print('\n[2] 抽查与本改无关的码位(记录+载荷应逐字节一致):')
    okall = True
    for code in SAMPLE:
        idx = fnl_char_to_index(code)
        rec = nf[FACE]['table'] + idx * 10
        orec = bf[FACE]['table'] + idx * 10
        rn = fm[rec:rec + 10]; ro = bm[orec:orec + 10]
        w, dp, cs = struct.unpack('<HII', rn)
        if dp == 0 or cs == 0:
            print('  0x%04X: 空槽, 跳过' % code); continue
        a = fm[dp:dp + cs]; b = bm[dp:dp + cs]
        good = (a == b)
        okall &= good
        print('  0x%04X %s rec_same=%s payload_same=%s (%d B)' %
              (code, '✔' if good else '✘', rn == ro, good, cs))

    # 3) 对比图
    print('\n[3] 导出对比图 ->', PNG)
    cells = []
    for code, src, dst in TARGETS:
        a = glyph(bm, bf, code)
        b = glyph(fm, nf, code)
        if a is None or b is None:
            continue
        W = max(a.width, b.width)
        H = max(a.height, b.height)
        row = Image.new('L', (W * 2 + 12, H), 0)
        row.paste(a, (0, H - a.height))
        row.paste(b, (W + 12, H - b.height))
        cells.append((src, dst, row))
    if cells:
        CW = max(c[2].width for c in cells)
        CH = max(c[2].height for c in cells)
        sheet = Image.new('L', (CW, CH * len(cells)), 0)
        for i, (s, d, r) in enumerate(cells):
            sheet.paste(r, (0, i * CH))
        sheet = sheet.point(lambda v: 255 - v)
        sheet.save(PNG)
        print('  行序: %s  (左=改前, 右=改后)' % ', '.join('%s->%s' % (s, d) for s, d, _ in cells))
    return 0


if __name__ == '__main__':
    sys.exit(main())
