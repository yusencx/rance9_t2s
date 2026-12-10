# -*- coding: utf-8 -*-
"""复核2: 解析所有 AFA -> 枚举成员 -> 找 .flat -> 判 SWF -> 列 tag + 搜知识页关键词."""
import io, os, struct, zlib, re
from collections import Counter

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_recon2.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')
def hx(b, n=48):
    return ' '.join('%02X' % c for c in b[:n])


def open_afa(path):
    data = open(path, 'rb').read()
    data_start = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    out = []
    p = 0
    for i in range(nrf):
        A = struct.unpack_from('<I', tab, p)[0]
        B = struct.unpack_from('<I', tab, p + 4)[0]
        name = tab[p + 8:p + 8 + B]
        q = p + 8 + B
        vals = struct.unpack_from('<IIII', tab, q)
        p = q + 16
        out.append((name[:A], vals))
    return data, data_start, out


def maybe_unz(b):
    if b[:2] == b'\x78':
        try:
            return zlib.decompress(b), True
        except Exception:
            try:
                return zlib.decompressobj().decompress(b), True
            except Exception:
                pass
    return b, False


TAGS = {0: 'End', 10: 'DefineFont', 11: 'DefineText', 20: 'DefineBitsLossless',
        21: 'DefineBitsJPEG2', 33: 'DefineText2', 36: 'DefineBitsLossless2',
        37: 'DefineEditText', 48: 'DefineFont2', 75: 'DefineFont3',
        34: 'DefineButton2', 39: 'DefineSprite', 43: 'FrameLabel', 9: 'SetBackgroundColor'}


def swf_tags(body, label, detail=False):
    p = 0
    nbits = body[0] >> 3
    p = 1 + (5 + 4 * nbits + 7) // 8 + 4
    seen = Counter()
    texts = []
    fonts = []
    while p + 2 <= len(body):
        code = body[p] | (body[p + 1] << 6)
        ln = body[p + 1] >> 2
        p += 2
        if ln == 0x3F:
            ln = struct.unpack_from('<i', body, p)[0]
            p += 4
        if code == 0:
            break
        nm = TAGS.get(code, 'tag%d' % code)
        seen[nm] += 1
        if nm in ('DefineText', 'DefineText2', 'DefineEditText'):
            texts.append(body[p:p + min(ln, 300)])
        if nm in ('DefineFont', 'DefineFont2', 'DefineFont3'):
            fonts.append(body[p:p + min(ln, 64)])
        p += ln
        if p > len(body):
            break
    w('    tags: %s' % ', '.join('%s x%d' % (k, v) for k, v in sorted(seen.items())))
    if detail:
        for i, t in enumerate(texts[:4]):
            w('    text%d raw: %s' % (i, hx(t, 80)))
        for i, t in enumerate(fonts[:4]):
            w('    font%d raw: %s' % (i, hx(t, 48)))


KEYW = ['カラの村', 'チルディ', 'シャープ', 'まめ知識', 'リザス', '親衛隊']

for fn in sorted(os.listdir(GAME)):
    if not fn.lower().endswith('.afa'):
        continue
    fp = os.path.join(GAME, fn)
    try:
        data, ds, ents = open_afa(fp)
    except Exception as e:
        w('%s ERR %s' % (fn, e)); continue
    flats, hits, swfs = [], [], []
    for name, v in ents:
        off, size = v[2], v[3]
        blob = data[off:off + size]
        try:
            nm = name.decode('cp932')
        except Exception:
            nm = repr(name)
        low = nm.lower()
        if low.endswith('.flat') or low.endswith('.swf'):
            flats.append((nm, off, size, blob))
        dec, z = maybe_unz(blob)
        sig = (dec[:3] if z else blob[:3])
        if sig in (b'FWS', b'CWS', b'ZWS'):
            swfs.append((nm, sig, len(dec) if z else len(blob), dec if z else blob))
        for k in KEYW:
            for enc in ('cp932', 'utf-16-le'):
                try:
                    pat = k.encode(enc)
                except Exception:
                    continue
                if pat in blob or (z and pat in dec):
                    hits.append((nm, k, enc))
                    break
            else:
                continue
            break
    w('=== %s 成员=%d size=%d ===' % (fn, len(ents), os.path.getsize(fp)))
    if flats:
        w('  .flat/.swf 成员 %d 个:' % len(flats))
        for nm, off, size, blob in flats[:25]:
            d, z = maybe_unz(blob)
            w('    %-46s off=%-9d size=%-8d head=%s zlib=%s' % (nm, off, size, hx(d, 12), z))
    if swfs:
        w('  SWF 成员 %d 个 -> 列 tag:' % len(swfs))
        for nm, sig, sz, dec in swfs[:8]:
            w('    [%s] sig=%s size=%d' % (nm, sig.decode(), sz))
            swf_tags(dec, nm, detail=True)
    if hits:
        w('  关键词命中:')
        for nm, k, enc in hits[:20]:
            w('    %-46s %s(%s)' % (nm, k, enc))
    w('')

rep.close()
print('ok')
