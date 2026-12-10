# -*- coding: utf-8 -*-
"""渲染 run 里 [721]/[645] 整句(face50,den=2), 看中点是否显示为 ·."""
import io, json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln

FN = r'<PROJECT_ROOT>\run\Rance9Font.fnl'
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
fi, den = 50, 2
face = faces[fi]; H, TAB = face['h'], face['table']


def cell(code):
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    if dp == 0:
        return None
    rg = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('L', (stride * 8, H), 0)
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = rg[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 255
    return im


rows = []
for idx in [721, 1627, 1663]:
    start, ln = slots[idx]
    t = dec(bytes(body[start:start + ln])).decode('cp932')
    codes = []
    for c in t:
        o = ord(c)
        if o < 128:
            codes.append(o)
        else:
            bb = c.encode('cp932')
            codes.append((bb[0] << 8) | bb[1])
    ims = []
    for code in codes:
        if code < 128:
            continue
        cc2 = cell(code)
        if cc2 is None:
            continue
        bw, bh = cc2.width // den, cc2.height // den
        src = cc2.load()
        o2 = Image.new('L', (bw, bh))
        op = o2.load()
        for i3 in range(bh):
            for j3 in range(bw):
                acc = 0
                for r3 in range(den):
                    for c3 in range(den):
                        acc += src[j3 * den + c3, i3 * den + r3]
                op[j3, i3] = acc // (den * den)
        ims.append(o2)
    rows.append((''.join(inv.get(c, c) for c in t), ims))
    print('[%d] %s' % (idx, rows[-1][0]), flush=True)

W = max(sum(t.width + 1 for t in ims) for _, ims in rows)
Ht = sum(max((t.height for t in ims), default=0) for _, ims in rows)
out = Image.new('L', (W, Ht), 0)
y = 0
for _, ims in rows:
    x = 0
    for t in ims:
        out.paste(t, (x, y)); x += t.width + 1
    y += max((t.height for t in ims), default=0)
out.save(r'<PROJECT_ROOT>\work\dbg_dotsent.png')
print('saved', flush=True)
