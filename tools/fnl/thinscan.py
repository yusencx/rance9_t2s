# -*- coding: utf-8 -*-
"""全量扫run fnl: 所有done槽, 每面, 墨行<4的瘦字清单."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
FN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
import opencc
cc = opencc.OpenCC('t2s')
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
name_of = {}
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        name_of[(b[0] << 8) | b[1]] = '%s>%s' % (ch, cc.convert(ch))
for code, simp in inv.items():
    name_of[code] = 'scape>%s' % simp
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
st = json.load(open(r'<PROJECT_ROOT>\work\build_state.json', encoding='utf-8'))
rep = open(r'<PROJECT_ROOT>\work\dbg_thin.txt', 'w', encoding='utf-8')
n_thin = 0
for key in st['done']:
    code = int(key, 16)
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        if idx >= face['n']:
            continue
        H, TAB = face['h'], face['table']
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        if dp == 0:
            continue
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        rows = sum(1 for sr in range(H) if any(raw[sr * stride:(sr + 1) * stride]))
        if rows < 4:
            n_thin += 1
            if n_thin <= 30:
                rep.write('THIN %s face%d H=%d rows=%d\n' % (name_of.get(code, key), fi, H, rows))
rep.write('thin_total=%d\n' % n_thin)
rep.close()
print('thin=%d' % n_thin, flush=True)
