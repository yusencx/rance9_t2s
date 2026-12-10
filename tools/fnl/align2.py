# -*- coding: utf-8 -*-
"""对比原版 vs 新版 face0: 随机常用字墨盒 top/bottom 分布, 看谁更齐."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces


def bbox(mm, TAB, H, code):
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    y0, y1 = H, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v; b2 = 0
                while vv:
                    if vv & 0x80:
                        if ci * 8 + b2 < w:
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b2 += 1
    return (y0, y1) if y1 >= 0 else None


rep = open(r'<PROJECT_ROOT>\work\dbg_align2.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'new')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    faces = load_faces(mm)
    face = faces[0]; H, TAB = face['h'], face['table']
    tops, bots = [], []
    n = 0
    for ch in used:
        try:
            b = ch.encode('cp932')
        except Exception:
            continue
        if len(b) != 2:
            continue
        r = bbox(mm, TAB, H, (b[0] << 8) | b[1])
        if r:
            tops.append(r[0]); bots.append(r[1]); n += 1
    tops.sort(); bots.sort()
    rep.write('== %s n=%d ==\n' % (name, n))
    rep.write('top  min=%d p10=%d med=%d p90=%d max=%d\n' % (tops[0], tops[n // 10], tops[n // 2], tops[n * 9 // 10], tops[-1]))
    rep.write('bot  min=%d p10=%d med=%d p90=%d max=%d\n' % (bots[0], bots[n // 10], bots[n // 2], bots[n * 9 // 10], bots[-1]))
    mm.close()
rep.close()
print('ok', flush=True)
