# -*- coding: utf-8 -*-
"""paint_markers v2: 标记槽独立渲染独立追加, 不改宽不借流.
每个标记槽用其原宽w渲染目标字(统一基线底边对齐), zlib后EOF追加, 记录指新流."""
import json, mmap, struct, sys, zlib, hashlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image, ImageDraw, ImageFont

OUT = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'
markers = json.load(open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
pairs = []
for k, code in markers.items():
    a, b = k.split('>')
    pairs.append((code, b))

def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces

def ink_bbox_topdown(raw, W, H, stride):
    x0, y0, x1, y1 = W, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                b = 0; vv = v
                while vv:
                    if vv & 0x80:
                        x = ci * 8 + b
                        if x < W:
                            x0 = min(x0, x); x1 = max(x1, x)
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b += 1
    return None if x1 < 0 else (x0, y0, x1 + 1, y1 + 1)

f = open(OUT, 'r+b')
mm = mmap.mmap(f.fileno(), 0)
faces = load_faces(mm)
idx_er = fnl_char_to_index(0x8EA2)
face_size, face_base = {}, {}
for fi, face in enumerate(faces):
    H = face['height']
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx_er * 10)
    if dp == 0: continue
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    bb = ink_bbox_topdown(raw, w, H, stride)
    if not bb: continue
    th = bb[3] - bb[1]
    lo, hi = 8, H * 2
    while lo < hi:
        mid = (lo + hi + 1) // 2
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), '尔', font=ImageFont.truetype(SIMHEI, mid), fill=255)
        b2 = im.getbbox(); hh = (b2[3] - b2[1]) if b2 else 0
        if hh <= th: lo = mid
        else: hi = mid - 1
    face_size[fi] = lo; face_base[fi] = bb[3]
fc = {}
def gf(s):
    return fc.setdefault(s, ImageFont.truetype(SIMHEI, s))
def has_glyph(ch):
    im = Image.new('L', (64, 64), 0)
    ImageDraw.Draw(im).text((0, 0), ch, font=gf(48), fill=255)
    return im.getbbox() is not None
eof = len(mm); n_new = 0
rep = open(r'<PROJECT_ROOT>\work\dbg_paint2.txt', 'w', encoding='utf-8')
for code, simp in pairs:
    if not has_glyph(simp):
        rep.write('%04X %s NO-GLYPH skip\n' % (code, simp))
        continue
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        if fi not in face_size: continue
        H = face['height']
        rec = face['table'] + idx * 10
        w, dp, dc = struct.unpack_from('<HII', mm, rec)
        if w == 0:
            rep.write('%04X face%d w=0 skip\n' % (code, fi))
            continue
        size, base = face_size[fi], face_base[fi]
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), simp, font=gf(size), fill=255)
        rbb = im.getbbox()
        if not rbb: continue
        crop = im.crop(rbb); cw, chh = crop.size
        # 左对齐+底边对齐(与mass_build_baseline一致)
        dx = bb[0]
        if dx + cw > w:
            crop = crop.crop((0, 0, w - dx, chh)); cw = w - dx
        dy = base - chh
        if dy < 0:
            crop = crop.crop((0, -dy, cw, chh)); chh = crop.size[1]; dy = 0
        if dy + chh > H:
            crop = crop.crop((0, 0, cw, H - dy))
        cell = Image.new('L', (w, H), 0)
        cell.paste(crop, (dx, dy))
        px = cell.load()
        stride = (w + 31) // 32 * 4
        buf = bytearray(stride * H)
        for tdr in range(H):
            sr = (H - 1) - tdr
            for x in range(w):
                if px[x, tdr]:
                    buf[sr * stride + x // 8] |= 0x80 >> (x % 8)
        comp = zlib.compress(bytes(buf), 9)
        mm.resize(eof + len(comp))
        mm[eof:eof + len(comp)] = comp
        struct.pack_into('<II', mm, rec + 2, eof, len(comp))
        eof += len(comp); n_new += 1
    rep.write('%04X %s done\n' % (code, simp))
struct.pack_into('<I', mm, 8, eof)
mm.flush()
h = hashlib.sha256(); mm.seek(0)
for off in range(0, eof, 1 << 20):
    h.update(mm[off:off + (1 << 20)])
json.dump({'source': 'Rance9Font.fnl', 'filesize': eof, 'sha256': h.hexdigest(),
           'codes': 3222, 'streams': 244872 + n_new, 'markers': len(pairs)},
          open('<PROJECT_ROOT>/patch/fixed/manifest.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
mm.close(); f.close()
rep.close()
print('DONE markers=%d streams=%d size=%d' % (len(pairs), n_new, eof), flush=True)
