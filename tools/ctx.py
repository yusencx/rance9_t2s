# -*- coding: utf-8 -*-
"""看索引 350-420 / 940-1000 上下文: 判断 がはは 这类是否对白; 并可视化゛."""
import io, json, mmap, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def load(path, rep_):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    E = {}
    for idx in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        s = p; p += ln
        if ln == 0:
            continue
        try:
            t = dec(bytes(body[s:s + ln])).decode('cp932')
        except Exception:
            continue
        E[idx] = ''.join(inv.get(c, c) for c in t) if rep_ else t
    return E


SRC = load(r'<PROJECT_ROOT>\patch\original\Rance9.ain', False)
CUR = load(r'<PROJECT_ROOT>\run\Rance9.ain', True)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_ctx.txt', 'w', encoding='utf-8')
rep.write('=== 索引 360-420 ===\n')
for idx in range(360, 421):
    if idx in CUR:
        rep.write('[%d] SRC=%r CUR=%r\n' % (idx, SRC.get(idx, '')[:50], CUR[idx][:50]))
rep.write('\n=== 索引 940-1000 ===\n')
for idx in range(940, 1001):
    if idx in CUR:
        rep.write('[%d] SRC=%r CUR=%r\n' % (idx, SRC.get(idx, '')[:50], CUR[idx][:50]))
rep.close()
print('ok', flush=True)
