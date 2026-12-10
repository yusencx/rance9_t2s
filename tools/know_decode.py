# -*- coding: utf-8 -*-
"""提取并解码 まめ知識 的 qnt 为 PNG + dump 页面送り.flat 全部 zlib 流的字符串."""
import io, os, struct, zlib, sys, re
from PIL import Image

GAME = r'<GAME_DIR>'
OUT = r'<PROJECT_ROOT>\work'
sys.path.insert(0, r'<PROJECT_ROOT>\tools')


def open_afa(path):
    data = open(path, 'rb').read()
    ds = struct.unpack_from('<I', data, 24)[0]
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
        out.append((name[:A].decode('cp932', 'replace'), vals[2], vals[3]))
    return data, ds, out


def qnt_to_png(b, dst):
    assert b[:3] == b'QNT', b[:3]

    def gd(o):
        return int.from_bytes(b[o:o + 4], 'little')

    if gd(4) == 0:
        hdr = 48
        w, h, bpp = gd(16), gd(20), gd(24)
        psz, asz = gd(32), gd(36)
    else:
        hdr = gd(8)
        w, h, bpp = gd(20), gd(24), gd(28)
        psz, asz = gd(36), gd(40)
    if bpp != 24 or psz == 0:
        return None, (w, h, bpp, psz)
    uc = ((w + 1) & ~1) * ((h + 1) & ~1) * 3
    raw = zlib.decompressobj().decompress(b[hdr:hdr + psz])
    raw = raw + b'\0' * (uc - len(raw))
    pic = bytearray(w * h * 3)
    j = 0
    for i in (2, 1, 0):
        y = 0
        while y < h - 1:
            x = 0
            while x < w - 1:
                pic[(y * w + x) * 3 + i] = raw[j]
                pic[((y + 1) * w + x) * 3 + i] = raw[j + 1]
                pic[(y * w + x + 1) * 3 + i] = raw[j + 2]
                pic[((y + 1) * w + x + 1) * 3 + i] = raw[j + 3]
                j += 4; x += 2
            if x != w:
                pic[(y * w + x) * 3 + i] = raw[j]
                pic[((y + 1) * w + x) * 3 + i] = raw[j + 1]
                j += 4
            y += 2
        if y != h:
            x = 0
            while x < w - 1:
                pic[(y * w + x) * 3 + i] = raw[j]
                pic[(y * w + x + 1) * 3 + i] = raw[j + 2]
                j += 4; x += 2
            if x != w:
                pic[(y * w + x) * 3 + i] = raw[j]
                j += 4
    for k in range(3):
        for x in range(1, w):
            pic[x * 3 + k] = (pic[(x - 1) * 3 + k] - pic[x * 3 + k]) & 0xFF
    for y in range(1, h):
        for k in range(3):
            pic[(y * w) * 3 + k] = (pic[((y - 1) * w) * 3 + k] - pic[(y * w) * 3 + k]) & 0xFF
        for x in range(1, w):
            for k in range(3):
                py = pic[((y - 1) * w + x) * 3 + k]
                px = pic[(y * w + x - 1) * 3 + k]
                pic[(y * w + x) * 3 + k] = (((py + px) >> 1) - pic[(y * w + x) * 3 + k]) & 0xFF
    Image.frombytes('RGB', (w, h), bytes(pic)).save(dst)
    return (w, h), (w, h, bpp, psz)


TARGETS = ['シス／まめ知識画面.qnt', 'シス／まめ知識／絞込み／情報.qnt',
           'シス／まめ知識／絞込み／設定.qnt', 'シス／まめ知識／絞込み／重要.qnt',
           'シス／まめ知識／ページ／リック.qnt', 'シス／まめ知識／ページ／チルディ.qnt']

for afa in ['Rance9CG.afa', 'Rance9CGEx.afa']:
    data, ds, ents = open_afa(os.path.join(GAME, afa))
    for name, off, size in ents:
        if name not in TARGETS:
            continue
        b = data[ds + off:ds + off + size]
        tag = name.replace('/', '_').replace('／', '-').replace('.qnt', '')
        dst = os.path.join(OUT, 'know_%s.png' % tag)
        try:
            dim, info = qnt_to_png(b, dst)
            print('%s %s -> %s %s' % (afa, name, dim, dst))
        except Exception as e:
            print('%s %s ERR %s (head=%s)' % (afa, name, e, b[:24].hex()))

# ---- dump ページ送り.flat 全部 zlib 流的字符串 ----
print('\n=== ページ送り.flat 全 zlib 流字符串 ===')
fdata, fds, fents = open_afa(os.path.join(GAME, 'Rance9Flat.afa'))
for name, off, size in fents:
    if 'ページ送り' not in name:
        continue
    blob = fdata[ds + off:ds + off + size]
    found = []
    i = 0
    while i < len(blob) - 1:
        if blob[i] == 0x78 and blob[i + 1] in (0x01, 0x9c, 0xda):
            try:
                d = zlib.decompressobj().decompress(blob[i:])
                if len(d) > 16:
                    ss = re.findall(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc]){2,}', d)
                    for s in ss:
                        try:
                            t = s.decode('cp932')
                        except Exception:
                            continue
                        if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', t):
                            found.append(t)
                i += 1
                continue
            except Exception:
                pass
        i += 1
    print('%s size=%d 流内文本 %d 条: %s' % (name, size, len(found), found[:60]))
