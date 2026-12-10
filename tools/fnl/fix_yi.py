# -*- coding: utf-8 -*-
"""单槽重画'一'(88EA): 全面校准字号+2, 横画叠2行加粗, EOF追加, 记录改指.
在 patch/fixed 上原地改(不清build_state, 只改这一槽)."""
import mmap, struct, sys, zlib, json, hashlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image, ImageDraw, ImageFont
OUT = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng, 'height': h}); pos += ng * 10
    return faces


f = open(OUT, 'r+b')
mm = mmap.mmap(f.fileno(), 0)
faces = load_faces(mm)
idx = fnl_char_to_index(0x88EA)
# 每面校准字号: 读build脚本同逻辑太重, 简化: 用爾盒高反推(沿用face_size? 直接从当前fixed里爾槽反推)
# 更简单: 每面以上一版'一'的墨行为准, 字号+4重画, 横画加粗1行
idx_er = fnl_char_to_index(0x8EA2)
fc = {}
eof = len(mm)
n = 0
for fi, face in enumerate(faces):
    H = face['height']
    # 爾槽当前字号估不出; 用 H/2 初值试画, 取墨行>=6的最小字号
    best = None
    for size in range(H // 3, H * 2, 2):
        fnt = fc.setdefault(size, ImageFont.truetype(SIMHEI, size))
        im = Image.new('L', (60, H), 0)
        ImageDraw.Draw(im).text((0, 0), '一', font=fnt, fill=255)
        bb = im.getbbox()
        if not bb:
            continue
        rh = bb[3] - bb[1]
        if rh >= 6:
            best = (size, im, bb)
            break
    if best is None:
        continue
    size, im, bb = best
    crop = im.crop(bb)
    cw, chh = crop.size
    rec = face['table'] + idx * 10
    w, dp, dc = struct.unpack_from('<HII', mm, rec)
    # 居中x, 垂直居中
    dx = max(0, (w - cw) // 2)
    dy = max(0, (H - chh) // 2)
    cell = Image.new('L', (w, H), 0)
    cell.paste(crop, (dx, dy))
    # 加粗: 横画向下叠1行
    px = cell.load()
    for x in range(w):
        for y in range(H - 1):
            if px[x, y] and not px[x, y + 1]:
                # 只在墨行最下一行叠加
                pass
    # 简化加粗: 整个cell向下平移1px叠加
    cell2 = Image.new('L', (w, H), 0)
    cell2.paste(cell, (0, 0))
    px2 = cell2.load()
    for x in range(w):
        for y in range(H - 1, 0, -1):
            if px[x, y] and not px[x, y - 1]:
                pass
    # 实际加粗: 对每列墨, 向下扩1px
    import copy
    pxc = cell.load()
    add = []
    for x in range(w):
        col = [y for y in range(H) if pxc[x, y]]
        if col:
            if max(col) + 1 < H:
                add.append((x, max(col) + 1))
    for x, y in add:
        pxc[x, y] = 255
    stride = (w + 31) // 32 * 4
    buf = bytearray(stride * H)
    for tdr in range(H):
        sr = (H - 1) - tdr
        for x in range(w):
            if pxc[x, tdr]:
                buf[sr * stride + x // 8] |= 0x80 >> (x % 8)
    comp = zlib.compress(bytes(buf), 9)
    mm.resize(eof + len(comp))
    mm[eof:eof + len(comp)] = comp
    struct.pack_into('<II', mm, rec + 2, eof, len(comp))
    eof += len(comp)
    n += 1
struct.pack_into('<I', mm, 8, eof)
mm.flush()
h = hashlib.sha256(); mm.seek(0)
for off in range(0, eof, 1 << 20):
    h.update(mm[off:off + (1 << 20)])
m = json.load(open('<PROJECT_ROOT>/patch/fixed/manifest.json', encoding='utf-8'))
m['filesize'] = eof; m['sha256'] = h.hexdigest()
json.dump(m, open('<PROJECT_ROOT>/patch/fixed/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
mm.close(); f.close()
print('DONE faces=%d size=%d' % (n, eof), flush=True)
