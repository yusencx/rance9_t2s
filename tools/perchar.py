# -*- coding: utf-8 -*-
"""逐字对比: 原版(繁体原形) vs 新版, 同槽位的墨盒 top/bottom/center/h.
若新版的 (top,bottom) 与原版接近(±2px), 说明排版对齐正确.
用繁体原形查原版, 用简体查新版(借壳槽同一index)."""
import mmap, struct, sys, zlib
import opencc
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
slot = __import__('json').load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
cc = opencc.OpenCC('s2t')


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces


def bbox(mm, TAB, H, code, N):
    from fnl_index import fnl_char_to_index as F
    idx = F(code)
    if idx >= N:
        return None
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    if dp == 0:
        return None
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    x0, y0, x1, y1 = w, H, -1, -1
    for sr in range(H):
        tdr = (H - 1) - sr
        row = raw[sr * stride:(sr + 1) * stride]
        for ci, v in enumerate(row):
            if v:
                vv = v; b2 = 0
                while vv:
                    if vv & 0x80:
                        x = ci * 8 + b2
                        if x < w:
                            x0 = min(x0, x); x1 = max(x1, x)
                            y0 = min(y0, tdr); y1 = max(y1, tdr)
                    vv = (vv << 1) & 0xFF; b2 += 1
    return (x0, y0, x1, y1) if y1 >= 0 else None


sent = '一边按着帽沿一边发表感想'
rep = open(r'<PROJECT_ROOT>\work\dbg_perchar.txt', 'w', encoding='utf-8')
for fi in [20, 50]:
    fho = open('<GAME_DIR>/Rance9Font.fnl', 'rb')
    fhn = open('<PROJECT_ROOT>/run/Rance9Font.fnl', 'rb')
    mmo = mmap.mmap(fho.fileno(), 0, access=mmap.ACCESS_READ)
    mmn = mmap.mmap(fhn.fileno(), 0, access=mmap.ACCESS_READ)
    fo = load_faces(mmo)[fi]
    fn = load_faces(mmn)[fi]
    rep.write('== face%d H=%d ==\n' % (fi, fo['h']))
    dbot = []
    for ch in sent:
        t = cc.convert(ch)
        try:
            b = t.encode('cp932')
        except Exception:
            rep.write('%s: no cp932 for %s -- skip\n' % (ch, t))
            continue
        code = (b[0] << 8) | b[1]
        ro = bbox(mmo, fo['table'], fo['h'], code, fo['n'])
        rn = bbox(mmn, fn['table'], fn['h'], code, fn['n'])
        if not ro or not rn:
            continue
        dbot.append(rn[3] - ro[3])
        rep.write('%s(%s) orig(t=%d,b=%d) new(t=%d,b=%d) d_top=%d d_bot=%d\n' % (
            ch, t, ro[1], ro[3], rn[1], rn[3], rn[1] - ro[1], rn[3] - ro[3]))
    if dbot:
        rep.write('  d_bot range=[%d,%d]\n' % (min(dbot), max(dbot)))
    mmo.close(); mmn.close()
rep.close()
print('ok', flush=True)
