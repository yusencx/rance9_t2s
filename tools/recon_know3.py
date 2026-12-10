# -*- coding: utf-8 -*-
"""复核3: 抽 'シス／まめ知識／ページ送り.flat' 与 チルディ.qnt 的可读字符串."""
import io, os, struct, zlib, re

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_recon3.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')
def hx(b, n=64):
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
        out.append((name[:A].decode('cp932', 'replace'), vals))
    return data, data_start, out


def strings(b, minlen=2):
    """cp932 可读串(含假名/汉字/ascii)"""
    res = []
    for m in re.finditer(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc][\x20-\x7e\x80-\xfc])+', b):
        try:
            t = m.group().decode('cp932')
        except Exception:
            continue
        if len(t) >= minlen and re.search(r'[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60]', t):
            res.append((m.start(), t))
    return res


# Rance9Flat.afa
w('=== Rance9Flat.afa 头 ===')
data, ds, ents = open_afa(os.path.join(GAME, 'Rance9Flat.afa'))
w('file head: %s' % hx(data))
w('data_start=%d' % ds)
for nm, v in ents:
    if 'ページ送り' in nm:
        w('命中成员: %s  vals=%s' % (nm, v))
        off, size = v[2], v[3]
        blob = data[off:off + size]
        w('前64字节: %s' % hx(blob))
        ss = strings(blob)
        w('cp932 可读串 %d 条 (前60):' % len(ss))
        for o, t in ss[:60]:
            w('   @%-8d %s' % (o, t))
        # 试找 zlib 流
        for i in range(0, min(len(blob), 4096)):
            if blob[i] == 0x78 and blob[i + 1] in (0x01, 0x9c, 0xda):
                try:
                    d = zlib.decompressobj().decompress(blob[i:])
                    w('  zlib@%d 解出 %d 字节' % (i, len(d)))
                    ss2 = strings(d)
                    w('   解压后串 %d 条 (前60):' % len(ss2))
                    for o, t in ss2[:60]:
                        w('     @%-8d %s' % (o, t))
                    break
                except Exception:
                    pass
        w('')

# チルディ.qnt
w('=== Rance9CGEx.afa / チルディ.qnt ===')
for afa in ['Rance9CGEx.afa', 'Rance9CG.afa']:
    data, ds, ents = open_afa(os.path.join(GAME, afa))
    for nm, v in ents:
        if 'チルディ' in nm and nm.lower().endswith('.qnt'):
            off, size = v[2], v[3]
            blob = data[off:off + size]
            w('%s / %s off=%d size=%d' % (afa, nm, off, size))
            w('  前64: %s' % hx(blob))
            ss = strings(blob)
            w('  cp932 可读串 %d 条 (前25): %s' % (len(ss), [t for _, t in ss[:25]]))
            for i in range(0, min(len(blob), 4096)):
                if blob[i] == 0x78 and blob[i + 1] in (0x01, 0x9c, 0xda):
                    try:
                        d = zlib.decompressobj().decompress(blob[i:])
                        w('  zlib@%d 解出 %d 字节, 串=%s' % (i, len(d), [t for _, t in strings(d)[:25]]))
                        break
                    except Exception:
                        pass
            w('')

rep.close()
print('ok')
