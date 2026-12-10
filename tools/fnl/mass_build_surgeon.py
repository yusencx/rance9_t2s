# -*- coding: utf-8 -*-
"""外科手术最终版 mass_build_surgeon: 从原版fnl全新重绘.
job1 常规槽: used_chars每个假繁字 -> OpenCC简体(1字), 同槽换皮(原逻辑).
job2 替罪羊槽: simp_slot_map 849简体字 -> 生僻真空位, 该槽原字生僻(文本零出现),
     直接画上简体字形(墨盒锚: 同面爾底边, x左对齐; 若原槽dp==0/空则跳过该面).
断点续跑 build_state.json. 输出 patch/fixed/Rance9Font.fnl + manifest."""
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

FNL_ORIG = '<PROJECT_ROOT>/patch/original/Rance9Font.fnl'
OUT = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
MANIFEST = '<PROJECT_ROOT>/patch/fixed/manifest.json'
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'
STATE = '<PROJECT_ROOT>/work/build_state.json'
SLOTMAP = '<PROJECT_ROOT>/work/simp_slot_map.json'

TEXTCHARS = '<PROJECT_ROOT>/work/text_chars.json'
# 补充绘制表: 只出现在 Rance9.ex(WORK/ex_official.py 解出)常量池、ain 正文未出现的繁体汉字.
# 格式 {原码hex: 简体字}. 这些字哈尼喵未当替位槽, 原版是繁体本义形 -> 需换皮.
EXTRA_PAINT = '<PROJECT_ROOT>/work/ex27_paint.json'

# 日文新字体补表. OpenCC 的 t2s 只做「繁体 -> 简体」, 不认「日文新字体 -> 简体」,
# 对这 13 个字原样返回, 于是它们从未进入 paint -> 字库保留日文形, 而文本层
# (char_map_v3) 要求显示简体 -> 游戏里出现「擊/姫/歩/晩/黒/毎/徳/増/気/発/単/労/応」.
# 仅当 cc.convert(ch) == ch (OpenCC 无操作) 时启用, 因此**不影响** OpenCC 能转的字.
# 建表依据 = work/char_map_v3.json 的显示标准 (同 work/glyph_mismatch2.py 的 out).
JA_SHINJITAI = {
    '姫': '姬', '撃': '击', '歩': '步', '晩': '晚', '黒': '黑', '毎': '每',
    '徳': '德', '増': '增', '気': '气', '発': '发', '単': '单', '労': '劳',
    '応': '应',
}

_FACE_SIZE = {}
_FACE_BASE = {}


def _render_job_v1(task):
    """顶层函数(可pickle): task=(simp, [(fi,H,w,size,base)...]) -> [(fi, comp)...]"""
    from PIL import Image, ImageDraw, ImageFont
    import zlib
    simp, flist = task
    out = []
    fc = {}
    for fi, H, w, size, base in flist:
        fnt = fc.get(size)
        if fnt is None:
            fnt = ImageFont.truetype(SIMHEI, size)
            fc[size] = fnt
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), simp, font=fnt, fill=255)
        rbb = im.getbbox()
        if not rbb:
            continue
        crop = im.crop(rbb)
        cw, chh = crop.size
        dx = max(1, (w - cw) // 2)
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
        stride = (w + 31) // 32 * 4
        buf = bytearray(stride * H)
        for tdr in range(H):
            sr = (H - 1) - tdr
            for x in range(w):
                if px[x, tdr]:
                    buf[sr * stride + x // 8] |= 0x80 >> (x % 8)
        out.append((fi, zlib.compress(bytes(buf), 9)))
    return out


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


_FACE = {}
_FC = {}


def _font(size):
    f = _FC.get(size)
    if f is None:
        f = ImageFont.truetype(SIMHEI, size)
        _FC[size] = f
    return f


def _ink_h(simp, w, H, size):
    im = Image.new('L', (w, H), 0)
    ImageDraw.Draw(im).text((0, 0), simp, font=_font(size), fill=255)
    bb = im.getbbox()
    return (im, bb, (bb[3] - bb[1]) if bb else 0)


def _render_job(task):
    """11eyes式统一基线(权威方案):
    同一面所有字用同一SimHei字号 + 同一基线, 用anchor='ls'(左+基线)直接画在cell上.
    cal[fi]=(size, base): size=该面校准字号, base=该面基线(top-down y).
    不看任何原槽字形 -> 不存在逐字抖动, 基线天然对齐."""
    import zlib as _z
    code, simp, flist = task
    from fnl_index import fnl_char_to_index as _idx
    from PIL import Image as _I, ImageDraw as _D
    idx = _idx(code)
    out = []
    for fi, H, w in flist:
        size, base = _FACE['cal'][fi]
        fnt = _font(size)
        im = _I.new('L', (w, H), 0)
        _D.Draw(im).text((1, base), simp, font=fnt, fill=255, anchor='ls')
        if im.getbbox() is None:
            continue
        px = im.load()
        stride = (w + 31) // 32 * 4
        buf = bytearray(stride * H)
        for tdr in range(H):
            sr = (H - 1) - tdr
            for x in range(w):
                if px[x, tdr]:
                    buf[sr * stride + x // 8] |= 0x80 >> (x % 8)
        out.append((fi, _z.compress(bytes(buf), 9)))
    return (code, out)


def _init_w(orig_path, tables, cal=None, faces=None):
    import mmap as _mm
    fh = open(orig_path, 'rb')
    _FACE['fh'] = fh
    _FACE['mm'] = _mm.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    _FACE['tables'] = tables
    if cal is not None:
        _FACE['cal'] = cal
    if faces is not None:
        _FACE['faces'] = faces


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
    slot = json.load(open(SLOTMAP, encoding='utf-8'))

    # paint map: code -> target glyph char. 只画**汉字**(CJK统一表意), 其余
    # (假名/标点/符号/数字/字母)一律保留原版日文字形——换皮只为把汉字的繁体形
    # 换成简体形; 重画标点/假名会改变字体风格与形状(曾导致 ゛ 变形、标点异样).
    def is_han(c):
        cp = ord(c)
        return (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF) or (0xF900 <= cp <= 0xFAFF)

    paint = {}
    # 1) used_chars(原始假繁) -> 简体 (皮肤; 未改写行仍显示原码时用)
    for ch in used:
        if not is_han(ch):
            continue
        try:
            b = ch.encode('cp932')
        except UnicodeEncodeError:
            continue
        if len(b) != 2:
            continue
        simp = cc.convert(ch)
        if simp == ch:                      # OpenCC 不转日文新字体 -> 查补表
            simp = JA_SHINJITAI.get(ch, ch)
        if len(simp) != 1 or not is_han(simp):
            continue
        paint[(b[0] << 8) | b[1]] = simp
    # 2) 部署文本里出现的每个汉字 -> 其自身(文本已是简体) ; 关键补齐
    n_text = 0
    if os.path.exists(TEXTCHARS):
        for ch in json.load(open(TEXTCHARS, encoding='utf-8')):
            if not is_han(ch):
                continue
            try:
                b = ch.encode('cp932')
            except UnicodeEncodeError:
                continue
            if len(b) != 2:
                continue
            code = (b[0] << 8) | b[1]
            if code not in paint:
                n_text += 1
            paint[code] = cc.convert(ch)
    # 3) 无码字 -> 替位槽: **无条件绘制**(替位槽存在的意义就是显示无码字;
    #    有些无码字是非汉字如中点 ·(U+00B7), 也必须画, 否则该槽保留原字形会显示错字)
    n_scape = 0
    for simp, code in slot.items():
        paint[code] = simp
        n_scape += 1
    # 2.6) Rance9.ex 常量池里的繁体汉字 -> 简体 (只读字的字形换皮, 文本一个字节都不改)
    n_extra = 0
    if os.path.exists(EXTRA_PAINT):
        for code_hex, simp in json.load(open(EXTRA_PAINT, encoding='utf-8')).items():
            if not is_han(simp):
                continue
            code = int(code_hex, 16)
            if code not in paint:
                n_extra += 1
            paint[code] = simp
    jobs = [(code, simp, 'paint') for code, simp in paint.items()]
    print(f'jobs: {len(jobs)} (used+text new={n_text}, extra={n_extra}, scape={n_scape})', flush=True)

    state = {}
    if os.path.exists(STATE):
        state = json.load(open(STATE, encoding='utf-8'))
    done = set(state.get('done', []))
    print(f'resume: {len(done)} done', flush=True)

    if not os.path.exists(OUT) or len(done) == 0:
        import shutil
        shutil.copyfile(FNL_ORIG, OUT)
        print('reset OUT <- ORIG (186700750)', flush=True)

    f = open(OUT, 'r+b')
    mm = mmap.mmap(f.fileno(), 0)
    faces = load_faces(mm)
    print(f'faces: {len(faces)}', flush=True)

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
        # 基线校准: 让 SimHei 的 '尔' 墨盒底边 == 原版 '爾' 墨盒底边(bb[3]).
        # 先在 y=T 基线处画 '尔' 得墨盒底 b, 则需 base = bb[3] - b + T.
        T = H * 3
        imT = Image.new('L', (w + 40, H * 6), 0)
        ImageDraw.Draw(imT).text((2, T), '尔', font=ImageFont.truetype(SIMHEI, lo), fill=255, anchor='ls')
        bT = imT.getbbox()
        face_base[fi] = (bb[3] - bT[3] + T) if bT else bb[3]
    print('calibrated faces:', len(face_size), flush=True)

    font_cache = {}

    def get_font(size):
        if size not in font_cache:
            font_cache[size] = ImageFont.truetype(SIMHEI, size)
        return font_cache[size]

    _notdef = {}

    def _notdef_ref(size):
        r = _notdef.get(size)
        if r is None:
            im = Image.new('L', (80, 80), 0)
            ImageDraw.Draw(im).text((0, 0), '\ue123', font=ImageFont.truetype(SIMHEI, size), fill=255)
            r = im.tobytes()
            _notdef[size] = r
        return r

    def has_glyph(ch):
        """11eyes式: 与 notdef(缺失字形, 私用区) 位图比对, 相同则视为缺字."""
        for size in (48, 40):
            im = Image.new('L', (80, 80), 0)
            ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(SIMHEI, size), fill=255)
            if im.getbbox() is None:
                return False
            if im.tobytes() == _notdef_ref(size):
                return False
        return True

    def paint(face, w, simp, size, base):
        H = face['height']
        im = Image.new('L', (w, H), 0)
        ImageDraw.Draw(im).text((0, 0), simp, font=get_font(size), fill=255)
        rbb = im.getbbox()
        if not rbb:
            return None
        crop = im.crop(rbb)
        cw, chh = crop.size
        dx = max(1, (w - cw) // 2)  # 水平居中(与引擎advance=w配合, 视觉居中)
        dy = base - chh  # 底边统一对齐到底边锚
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
        stride = (w + 31) // 32 * 4
        buf = bytearray(stride * H)
        for tdr in range(H):
            sr = (H - 1) - tdr
            for x in range(w):
                if px[x, tdr]:
                    buf[sr * stride + x // 8] |= 0x80 >> (x % 8)
        return zlib.compress(bytes(buf), 9)

    eof = len(mm)
    orig_size = __import__('os').path.getsize(FNL_ORIG)
    n_new = 0
    # 两阶段并行: 先纯计算所有字形(多进程, 无共享状态), 再单进程顺序写回.
    # 计算任务 = (code, simp, [(fi,H,w)...]) ; 结果 = (code, [(fi, comp)...])
    tasks = []
    for n, (code, simp, kind) in enumerate(jobs):
        key = f'{code:04X}'
        if key in done:
            continue
        if not has_glyph(simp):
            done.add(key)
            continue
        idx = fnl_char_to_index(code)
        flist = []
        for fi, face in enumerate(faces):
            if fi not in face_size:
                continue
            H = face['height']
            rec = face['table'] + idx * 10
            w, dp, dc = struct.unpack_from('<HII', mm, rec)
            if dp == 0 or w == 0:
                continue
            # 脏读保护: dp必须落在原文件区(<=orig_size), 否则该面记录已坏, 跳过不画
            # (坏因: 旧版mm.resize复用导致eof起点错位, 本版从原版全新重做则无此问题)
            if dp > orig_size:
                continue
            flist.append((fi, H, w))
        if flist:
            tasks.append((code, simp, flist))
    json.dump({'done': sorted(done)}, open(STATE, 'w', encoding='utf-8'))
    print(f'tasks: {len(tasks)} (skip-noglyph done={len(done)})', flush=True)

    import concurrent.futures as cf

    # 11eyes式统一基线: cal[fi]=(size, base). base 取该面爾字墨盒底边(汉字基线锚),
    # 同面所有字共用. 与任何具体槽无关, 全字库一致.
    cal = {fi: (face_size[fi], face_base[fi]) for fi in face_size}
    tables = [face['table'] for face in faces]
    ptasks = [(code, simp, [(fi, H, w) for fi, H, w in flist])
              for code, simp, flist in tasks]
    with cf.ProcessPoolExecutor(max_workers=8, initializer=_init_w,
                                initargs=(FNL_ORIG, tables, cal, faces)) as ex:
        for m, (code, blobs) in enumerate(ex.map(_render_job, ptasks, chunksize=8)):
            idx = fnl_char_to_index(code)
            for fi, comp in blobs:
                rec = faces[fi]['table'] + idx * 10
                mm.resize(eof + len(comp))
                mm[eof:eof + len(comp)] = comp
                struct.pack_into('<II', mm, rec + 2, eof, len(comp))
                eof += len(comp)
                n_new += 1
            done.add(f'{code:04X}')
            if (m + 1) % 100 == 0:
                struct.pack_into('<I', mm, 8, eof)
                mm.flush()
                json.dump({'done': sorted(done)}, open(STATE, 'w', encoding='utf-8'))
                dt = time.time() - t0
                print(f'progress {m + 1}/{len(tasks)} streams={n_new} eof={eof:#x} {dt:.0f}s', flush=True)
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
