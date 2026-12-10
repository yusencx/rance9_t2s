# -*- coding: utf-8 -*-
"""量face0常用字: 原版盒 vs 新版盒(高/中心y), 看尺寸不均匀."""
import mmap, struct, sys, zlib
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


def box(mm, TAB, H, ch, slotmap=None):
    if slotmap and ch in slotmap:
        code = slotmap[ch]
    else:
        b = ch.encode('cp932')
        code = (b[0] << 8) | b[1]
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
                vv = v
                bb = 0
                while vv:
                    if vv & 0x80:
                        if ci * 8 + bb < w:
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; bb += 1
    return (w, None if y1 < 0 else (y1 - y0, (y0 + y1) / 2))


rep = open(r'<PROJECT_ROOT>\work\dbg_sizevar.txt', 'w', encoding='utf-8')
import json as _js
_sm = _js.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for FN, name in [('<GAME_DIR>/Rance9Font.fnl', 'orig'),
                 ('<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl', 'new')]:
    fh = open(FN, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    faces = load_faces(mm)
    face = faces[0]; H, TAB = face['h'], face['table']
    rep.write('== %s ==\n' % name)
    for ch in ['如', '果', '但', '是', '的', '一', '人', '在', '有', '爾']:
        try:
            w, bb = box(mm, TAB, H, ch, _sm if name == 'new' else None)
        except Exception:
            continue
        rep.write('%s w=%d box=%s\n' % (ch, w, bb))
    mm.close()
rep.close()
print('ok', flush=True)
