# -*- coding: utf-8 -*-
"""统一基线版 mass_build: 每面固定字号+固定基线(11eyes思路), 去掉逐字refit.
基线锚: 原字库代表字(爾)墨盒底边 = 新字墨盒底边 (bottom-aligned), 同面所有字同一字号.
x方向: 原墨盒左对齐, 溢出居中裁剪.
其余与 mass_build 一致(断点续跑/EOF追加/manifest)."""
import hashlib
import json
import mmap
import os
import struct
import sys
import time
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

from PIL import Image, ImageDraw, ImageFont

FNL_ORIG = '<GAME_DIR>/Rance9Font.fnl'
OUT = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
MANIFEST = '<PROJECT_ROOT>/patch/fixed/manifest.json'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'
STATE = '<PROJECT_ROOT>/work/build_state.json'


def load_faces(mm):
    pos = 16
    nr_fonts = struct.unpack_from('<i', mm, pos)[0]
    pos += 4
    faces = []
    for _ in range(nr_fonts):
        nf = struct.unpack_from('<i', mm, pos)[0]
        pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos)
            pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng})
            pos += ng * 10
    return faces


def ink_bbox_topdown(raw, W, H, stride):
    x0, y0, x1, y1 = W, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                b = 0
                vv = v
                while vv:
                    if vv & 0x80:
                        x = ci * 8 + b
                        if x < W:
                            if x < x0:
                                x0 = x
                            if x > x1:
                                x1 = x
                            if tdr < y0:
                                y0 = tdr
                            if tdr > y1:
                                y1 = tdr
                    vv = (vv << 1) & 0xFF
                    b += 1
    if x1 < 0:
        return None
    return (x0, y0, x1 + 1, y1 + 1)


def main():
    import opencc
    t0 = time.time()
    cc = opencc.OpenCC('t2s')
    used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
    overrides = {}
    if os.path.exists(r'<PROJECT_ROOT>\work\overrides.json'):
        overrides = json.load(open(r'<PROJECT_ROOT>\work\overrides.json', encoding='utf-8'))

    jobs = []
    for ch in used:
        try:
            b = ch.encode('cp932')
        except UnicodeEncodeError:
            continue
        if len(b) != 2:
            continue
        code = (b[0] << 8) | b[1]
        simp = overrides.get(ch, cc.convert(ch))
        if len(simp) != 1:
            continue
        jobs.append((code, ch, simp))
    print(f'jobs: {len(jobs)} (used {len(used)})', flush=True)

    state = {}
    if os.path.exists(STATE):
        state = json.load(open(STATE, encoding='utf-8'))
    done = set(state.get('done', []))
    print(f'resume: {len(done)} done', flush=True)

    if not os.path.exists(OUT):
        import shutil
        shutil.copyfile(FNL_ORIG, OUT)
        print('copied ORIG -> fixed', flush=True)

    f = open(OUT, 'r+b')
    mm = mmap.mmap(f.fileno(), 0)
    faces = load_faces(mm)
    print(f'faces: {len(faces)}', flush=True)

    # 统一基线校准: 每面以 爾->尔 定固定字号 + 底边锚
    idx_er = fnl_char_to_index(0x8EA2)
    face_size = {}
    face_base = {}
    for fi, face in enumerate(faces):
        H = face['height']
        w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx_er * 10)
        if dp == 0:
            continue
        raw = zlib.decompress(bytes(mm[dp:dp + dc]))
        stride = (w + 31) // 32 * 4
        bb = ink_bbox_topdown(raw, w, H, stride)
        if not bb:
            continue
        th = bb[3] - bb[1]
        lo, hi = 8, H * 2
        while lo < hi:
            mid = (lo + hi + 1) // 2
            im = Image.new('L', (w, H), 0)
            ImageDraw.Draw(im).text((0, 0), '尔', font=ImageFont.truetype(SIMHEI, mid), fill=255)
            b2 = im.getbbox()
            hh = (b2[3] - b2[1]) if b2 else 0
            if hh <= th:
                lo = mid
            else:
                hi = mid - 1
        face_size[fi] = lo
        face_base[fi] = bb[3]
    print('calibrated faces:', len(face_size), flush=True)

    font_cache = {}

    def get_font(size):
        if size not in font_cache:
            font_cache[size] = ImageFont.truetype(SIMHEI, size)
        return font_cache[size]

    def has_glyph(ch):
        im = Image.new('L', (64, 64), 0)
        ImageDraw.Draw(im).text((0, 0), ch, font=get_font(48), fill=255)
        return im.getbbox() is not None

    eof = len(mm)
    n_new = 0
    for n, (code, ch, simp) in enumerate(jobs):
        key = f'{code:04X}'
        if key in done:
            continue
        if not has_glyph(simp):
            done.add(key)
            continue
        idx = fnl_char_to_index(code)
        for fi, face in enumerate(faces):
            if fi not in face_size:
                continue
            H = face['height']
            rec = face['table'] + idx * 10
            w, dp, dc = struct.unpack_from('<HII', mm, rec)
            if dp == 0:
                continue
            raw = zlib.decompress(bytes(mm[dp:dp + dc]))
            stride = (w + 31) // 32 * 4
            bb = ink_bbox_topdown(raw, w, H, stride)
            if not bb:
                continue
            size = face_size[fi]
            base = face_base[fi]
            im = Image.new('L', (w, H), 0)
            ImageDraw.Draw(im).text((0, 0), simp, font=get_font(size), fill=255)
            rbb = im.getbbox()
            if not rbb:
                continue
            # 统一基线: 新字墨盒底边对齐到底边锚, x左对齐, 无逐字refit
            crop = im.crop(rbb)
            cw, chh = crop.size
            dx = bb[0]
            dy = base - chh
            if dy < 0:
                crop = crop.crop((0, -dy, cw, chh))
                chh = crop.size[1]
                dy = 0
            if dx + cw > w:
                crop = crop.crop((0, 0, w - dx, chh))
                cw = w - dx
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
            eof += len(comp)
            n_new += 1
        done.add(key)
        if (n + 1) % 100 == 0:
            struct.pack_into('<I', mm, 8, eof)
            mm.flush()
            json.dump({'done': sorted(done)}, open(STATE, 'w', encoding='utf-8'))
            dt = time.time() - t0
            print(f'progress {n + 1}/{len(jobs)} streams={n_new} eof={eof:#x} {dt:.0f}s', flush=True)
    struct.pack_into('<I', mm, 8, eof)
    mm.flush()
    json.dump({'done': sorted(done)}, open(STATE, 'w', encoding='utf-8'))
    h = hashlib.sha256()
    mm.seek(0)
    for off in range(0, eof, 1 << 20):
        h.update(mm[off:off + (1 << 20)])
    json.dump({'source': 'Rance9Font.fnl', 'filesize': eof, 'sha256': h.hexdigest(),
               'codes': len(done), 'streams': n_new},
              open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    mm.close()
    f.close()
    print(f'DONE codes={len(done)} streams={n_new} size={eof} time={time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
