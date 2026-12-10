# -*- coding: utf-8 -*-
"""标记槽字形绘制: 10个标记码槽(8140-8149)画目标简体形(里/露/琵/歌/席/莉/·/德/份/你).
复用 mass_build_baseline 的统一基线(face_size/face_base), 只画这10槽x76面."""
import json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image, ImageDraw, ImageFont

OUT = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'
markers = json.load(open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
# marker_map: "利>里": 0x8140 ... -> 反查目标字
pairs = []
for k, code in markers.items():
    a, b = k.split('>')
    pairs.append((code, b))
print('marker pairs n=', len(pairs), flush=True)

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
print('calibrated', len(face_size), flush=True)
fc = {}
def gf(s):
    return fc.setdefault(s, ImageFont.truetype(SIMHEI, s))
eof = len(mm); n_new = 0
for code, simp in pairs:
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        if fi not in face_size: continue
        H = face['height']
        rec = face['table'] + idx * 10
        w, dp, dc = struct.unpack_from('<HII', mm, rec)
        # 标记槽原字形可能是假名, 取其墨盒定宽; 若dp==0则借face0同宽? 跳过空槽, 用爾槽宽代替
        if dp == 0:
            w0, dp0, dc0 = struct.unpack_from('<HII', mm, face['table'] + idx_er * 10)
            w = w0
            struct.pack_into('<H', mm, rec, w)
            dp, dc = dp0, dc0
            raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        else:
            raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        bb = ink_bbox_topdown(raw, w, H, stride)
        if not bb:
            # 全空槽: 用爾槽墨盒
            w0, dp0, dc0 = struct.unpack_from('<HII', mm, face['table'] + idx_er * 10)
            raw0 = zlib.decompress(bytes(mm[dp0:dp0 + dc0]))
            s0 = (w0 + 31) // 32 * 4
            bb = ink_bbox_topdown(raw0, w0, H, s0)
            if not bb: continue
            bb = (0, bb[1], w, bb[3])
        size, base = face_size[fi], face_base[fi]
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), simp, font=gf(size), fill=255)
        rbb = im.getbbox()
        if not rbb: continue
        crop = im.crop(rbb); cw, chh = crop.size
        dx = bb[0]; dy = base - chh
        if dy < 0:
            crop = crop.crop((0, -dy, cw, chh)); chh = crop.size[1]; dy = 0
        if dx + cw > w:
            crop = crop.crop((0, 0, w - dx, chh)); cw = w - dx
        if dy + chh > H:
            crop = crop.crop((0, 0, cw, H - dy))
        cell = Image.new('L', (w, H), 0)
        cell.paste(crop, (dx, dy))
        px = cell.load()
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
struct.pack_into('<I', mm, 8, eof)
mm.flush()
import hashlib
h = hashlib.sha256(); mm.seek(0)
for off in range(0, eof, 1 << 20):
    h.update(mm[off:off + (1 << 20)])
json.dump({'source': 'Rance9Font.fnl', 'filesize': eof, 'sha256': h.hexdigest(),
           'codes': 3222, 'streams': 244872 + n_new, 'markers': len(pairs)},
          open('<PROJECT_ROOT>/patch/fixed/manifest.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
mm.close(); f.close()
print('DONE markers=%d streams=%d size=%d' % (len(pairs), n_new, eof), flush=True)
