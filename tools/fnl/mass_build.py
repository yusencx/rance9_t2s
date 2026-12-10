# -*- coding: utf-8 -*-
"""FNL mass rebuild (background): repaint all used codes x 76 faces.

Mapping: OpenCC t2s per char + overrides (role names Rance10-CN style later;
v1 = pure t2s). Writes patch/fixed/Rance9Font.fnl + manifest.json + sha256.
mugen-surgical: ORIG bytes base, EOF appends, in-place 10B record updates.
11eyes-style: only used codes; report coverage.

Resume: manifest records done codes; rerun continues.
Perf: fonts cached per (face_height, size); threshold+glyph pack in PIL/numpy.
"""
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

    # sjis code -> simp (BE u16 code for index formula; LE bytes for nothing else)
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
        try:
            simp.encode('cp932')
            has_sjis = True
        except UnicodeEncodeError:
            has_sjis = False
        jobs.append((code, ch, simp, has_sjis))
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

    # per-face calibration with 爾->尔 (representative)
    idx_er = fnl_char_to_index(0x8EA2)
    face_size = {}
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
    print('calibrated faces:', len(face_size), flush=True)

    font_cache = {}

    def get_font(size):
        if size not in font_cache:
            font_cache[size] = ImageFont.truetype(SIMHEI, size)
        return font_cache[size]

    # has SimHei?
    def has_glyph(ch):
        im = Image.new('L', (64, 64), 0)
        ImageDraw.Draw(im).text((0, 0), ch, font=get_font(48), fill=255)
        return im.getbbox() is not None

    noglyph = [s for _, _, s, _ in jobs if not has_glyph(s)]
    print('simp missing in SimHei:', len(noglyph), ''.join(noglyph[:40]), flush=True)

    eof = len(mm)
    n_new = 0
    n_skip = 0
    for n, (code, ch, simp, has_sjis) in enumerate(jobs):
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
            th = bb[3] - bb[1]
            size = face_size[fi]
            im = Image.new('L', (w, H), 0)
            ImageDraw.Draw(im).text((0, 0), simp, font=get_font(size), fill=255)
            rbb = im.getbbox()
            if not rbb:
                continue
            # scale adjust if heights differ a lot (>15%): refit once
            rh = rbb[3] - rbb[1]
            if abs(rh - th) > max(3, th // 6):
                lo, hi = 8, H * 2
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    im2 = Image.new('L', (w, H), 0)
                    ImageDraw.Draw(im2).text((0, 0), simp, font=get_font(mid), fill=255)
                    b2 = im2.getbbox()
                    hh = (b2[3] - b2[1]) if b2 else 0
                    if hh <= th:
                        lo = mid
                    else:
                        hi = mid - 1
                im = Image.new('L', (w, H), 0)
                ImageDraw.Draw(im).text((0, 0), simp, font=get_font(lo), fill=255)
                rbb = im.getbbox()
            cell = Image.new('L', (w, H), 0)
            crop = im.crop(rbb)
            dx = bb[0]
            dy = bb[1]
            # clip overflow
            cw, chh = crop.size
            if dx + cw > w:
                crop = crop.crop((0, 0, w - dx, chh))
                cw = w - dx
            if dy + crop.size[1] > H:
                crop = crop.crop((0, 0, cw, H - dy))
            cell.paste(crop, (dx, dy))
            # pack bottom-up 1-bit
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
    # manifest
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
