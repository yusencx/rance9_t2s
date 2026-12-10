# -*- coding: utf-8 -*-
"""全量体检查: 新fnl每面, 每个已画槽墨盒中心y vs 同面基准(爾中心y), 找系统性下沉的字."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index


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


def cy(raw, W, H, stride):
    y0, y1 = H, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v
                b = 0
                while vv:
                    if vv & 0x80:
                        if ci * 8 + b < W:
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b += 1
    return None if y1 < 0 else (y0 + y1) / 2


FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
faces = load_faces(mm)
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
import opencc
cc = opencc.OpenCC('t2s')
codes = []
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        codes.append(((b[0] << 8) | b[1], cc.convert(ch)))
idx_er = fnl_char_to_index(0x8EA2)
rep = open(r'<PROJECT_ROOT>\work\dbg_sink.txt', 'w', encoding='utf-8')
for fi in [0, 30, 50, 75]:
    face = faces[fi]; H, TAB, N = face['h'], face['table'], face['n']
    w0, dp0, dc0 = struct.unpack_from('<HII', mm, TAB + idx_er * 10)
    r0 = zlib.decompress(bytes(mm[dp0:dp0 + dc0]))
    base_cy = cy(r0, w0, H, (w0 + 31) // 32 * 4)
    sinks = []
    for code, simp in codes:
        idx = fnl_char_to_index(code)
        if idx >= N:
            continue
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        if dp == 0:
            continue
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        c = cy(raw, w, H, (w + 31) // 32 * 4)
        if c is None:
            continue
        d = c - base_cy
        if d >= H * 0.06:
            sinks.append((simp, round(d, 1)))
    rep.write('face%d H=%d base_cy=%.1f sinks=%d e.g.%s\n' % (fi, H, base_cy, len(sinks), sinks[:15]))
rep.close()
print('ok', flush=True)
