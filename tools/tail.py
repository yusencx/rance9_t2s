# -*- coding: utf-8 -*-
"""尾部块 160500/174500 上下文 + ゛ orig/new 可视化."""
import io, json, mmap, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_tail.txt', 'w', encoding='utf-8')
rep.write('=== 160830-160860 ===\n')
for idx in range(160830, 160861):
    if idx in CUR:
        rep.write('[%d] SRC=%r CUR=%r\n' % (idx, SRC.get(idx, '')[:44], CUR[idx][:44]))
rep.write('\n=== 174820-174850 ===\n')
for idx in range(174820, 174851):
    if idx in CUR:
        rep.write('[%d] SRC=%r CUR=%r\n' % (idx, SRC.get(idx, '')[:44], CUR[idx][:44]))
rep.write('\n=== 174500-174520 ===\n')
for idx in range(174500, 174521):
    if idx in CUR:
        rep.write('[%d] SRC=%r CUR=%r\n' % (idx, SRC.get(idx, '')[:44], CUR[idx][:44]))
rep.close()

# ゛ orig vs new 渲染
tiles = []
for F, tag in [(r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl', 'orig'),
               (r'<PROJECT_ROOT>\run\Rance9Font.fnl', 'new')]:
    fh = open(F, 'rb')
    m = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    ps = 16
    nr = struct.unpack_from('<i', m, ps)[0]; ps += 4
    nf = struct.unpack_from('<i', m, ps)[0]; ps += 4
    h, uk, ng = struct.unpack_from('<iii', m, ps); ps += 12
    T = ps
    idx = fnl_char_to_index(0x814A)
    w, dp, dc = struct.unpack_from('<HII', m, T + idx * 10)
    raw = zlib.decompress(bytes(m[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('1', (stride * 8, h))
    px = im.load()
    for r in range(h):
        for ci in range(stride):
            v = raw[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (h - 1) - r] = 1
    tiles.append(im)
    m.close()
W = max(t.width for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 6), tiles[0].height + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 6), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_dakuten.png')
print('ok', flush=True)
