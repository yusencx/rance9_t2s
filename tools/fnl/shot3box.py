# -*- coding: utf-8 -*-
"""渲染[3081][3082]每个码在fixed各大面的字形, 看哪个槽的字形尺寸/位置异常."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
codes = [0x99E8, 0xEDBB, 0x8143, 0xEDF1, 0x9573, 0x92F0, 0x8D87, 0xED9D, 0x9349, 0xEDF3, 0x8142,
         0xEDB2, 0x93BE, 0x94E4, 0x88C8, 0x914F, 0x8D58, 0x919C, 0x98A2, 0x926A, 0x906C, 0x97B9]
rep = open(r'<PROJECT_ROOT>\work\dbg_shot3box.txt', 'w', encoding='utf-8')
for fi in [50, 75]:
    face = faces[fi]; H, TAB = face['h'], face['table']
    rep.write('== face%d H=%d ==\n' % (fi, H))
    for code in codes:
        idx = fnl_char_to_index(code)
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        own = inv.get(code, '-')
        try:
            raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        except Exception:
            rep.write('%04X(%s) w=%d BADDEC\n' % (code, own, w))
            continue
        stride = (w + 31) // 32 * 4
        y0, y1 = H, -1
        for sr in range(H):
            tdr = (H - 1) - sr
            row = raw[sr * stride:(sr + 1) * stride]
            for ci, v in enumerate(row):
                if v:
                    vv = v; bb = 0
                    while vv:
                        if vv & 0x80:
                            if ci * 8 + bb < w:
                                y0 = min(y0, tdr); y1 = max(y1, tdr)
                        vv = (vv << 1) & 0xFF; bb += 1
        rep.write('%04X(%s) w=%d boxh=%d cy=%.1f\n' % (code, own, w, (y1 - y0) if y1 >= 0 else -1, (y0 + y1) / 2 if y1 >= 0 else -1))
rep.close()
print('ok', flush=True)
