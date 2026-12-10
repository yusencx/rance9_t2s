# -*- coding: utf-8 -*-
"""[3072]各字码 + 各字在fixed face0的盒, 看'其/中/某/个/平/凡'谁的盒异常."""
import io, mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
p = i + 8
slots = []
for _ in range(struct.unpack_from('<I', body, i + 4)[0]):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
start, ln = slots[3072]
t = dec(bytes(body[start:start + ln])).decode('cp932')
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
t2 = ''.join(inv.get(c, c) for c in t)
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
face = faces[0]; H, TAB = face['h'], face['table']
rep = io.open(r'<PROJECT_ROOT>\work\dbg_3072.txt', 'w', encoding='utf-8')
rep.write('t2=%s\n' % t2)


def code_of(ch):
    if ch in slot:
        return slot[ch]
    return (ch.encode('cp932')[0] << 8) | ch.encode('cp932')[1]


for c, disp in zip(t, t2):
    o = ord(c)
    if o < 128:
        rep.write('%s ascii\n' % disp)
        continue
    try:
        code = code_of(disp) if disp in slot or True else 0
        bb = c.encode('cp932')
        code = (bb[0] << 8) | bb[1]
    except Exception:
        rep.write('%s ???\n' % disp)
        continue
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    rawb = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    y0, y1 = H, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = rawb[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v; b2 = 0
                while vv:
                    if vv & 0x80:
                        if ci * 8 + b2 < w:
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b2 += 1
    rep.write('%s code=%04X boxh=%d cy=%.1f\n' % (disp, code, (y1 - y0) if y1 >= 0 else -1, (y0 + y1) / 2 if y1 >= 0 else -1))
rep.close()
print('ok', flush=True)
