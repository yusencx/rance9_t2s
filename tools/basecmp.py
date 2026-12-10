# -*- coding: utf-8 -*-
"""对比原版 vs 新版: 常用(有码繁体)字多字底边散布, 看新版是否明显更不齐."""
import mmap, struct, sys, zlib
import opencc
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
cc = opencc.OpenCC('s2t')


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


def bbox(mm, TAB, H, code, n):
    idx = fnl_char_to_index(code)
    if idx >= n:
        return None
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    if dp == 0:
        return None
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
    return (y0, y1)


# 用一批常用字(有繁体码), 对比两版底边散布
words = ['那就在脸上画点皱纹呗', '怎样制作时使用了本身的毛发', '如果没有其他的事情']
rep = open(r'<PROJECT_ROOT>\work\dbg_basecmp.txt', 'w', encoding='utf-8')
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/run/Rance9Font.fnl', 'new')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    faces = load_faces(mm)
    for fi in [20, 50]:
        face = faces[fi]; H, TAB, N = face['h'], face['table'], face['n']
        bots = []
        for w in words:
            for ch in w:
                t = cc.convert(ch)
                try:
                    b = t.encode('cp932')
                except Exception:
                    continue
                if len(b) != 2:
                    continue
                r = bbox(mm, TAB, H, (b[0] << 8) | b[1], N)
                if r and r[1] >= 0:
                    bots.append(r[1])
        if bots:
            bots.sort()
            n = len(bots)
            rep.write('%s face%d n=%d p05=%d med=%d p95=%d spread=%d\n' % (
                name, fi, n, bots[n // 20], bots[n // 2], bots[n * 19 // 20], bots[-1] - bots[0]))
    mm.close()
rep.close()
print('ok', flush=True)
