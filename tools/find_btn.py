# -*- coding: utf-8 -*-
"""定位 '利克的情报/基尔蒂的情报' 类按钮: 搜 ain(部署态)/全文件/afa成员/まめ知識相关."""
import io, os, struct, zlib, re

GAME = r'<GAME_DIR>'
RUN = r'<PROJECT_ROOT>\run'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_btn.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')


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


# ---- 1. 枚举所有 afa 里 まめ知識 / 知識 成员 ----
w('=== 1. afa 内 まめ知識 相关成员 ===')
for fn in sorted(os.listdir(GAME)):
    if not fn.lower().endswith('.afa'):
        continue
    try:
        data, ds, ents = open_afa(os.path.join(GAME, fn))
    except Exception as e:
        continue
    for name, off, size in ents:
        if '知識' in name or 'まめ' in name:
            w('  %-16s %-52s off=%-10d size=%d' % (fn, name, off, size))
w('')

# ---- 2. 搜索关键词 ----
KEYS = [('情報', 'cp932'), ('情报', 'gbk'), ('情报', 'utf-8'),
        ('リック', 'cp932'), ('キルティ', 'cp932'), ('シャープ', 'cp932'),
        ('利克', 'gbk'), ('基尔蒂', 'gbk'), ('基露蒂', 'gbk'),
        ('キャラクター', 'cp932'), ('人物', 'cp932'), ('一覧', 'cp932')]

w('=== 2a. 部署 ain 明文搜索 ===')
raw = open(os.path.join(RUN, 'Rance9.ain'), 'rb').read()
body = zlib.decompress(raw[16:])
for tag in [b'MSG1', b'NAME', b'MAIN', b'STRT', b'CODE', b'FUNC']:
    i = body.find(tag)
    w('  段 %s @%d' % (tag.decode(), i))
for kw, enc in KEYS:
    try:
        pat = kw.encode(enc)
    except Exception:
        continue
    n = body.count(pat)
    if n:
        w('  %s/%s 在明文出现 %d 次' % (kw, enc, n))

w('')
w('=== 2b. 全目录原始文件搜索 ===')
for root, dirs, files in os.walk(GAME):
    for f in files:
        p = os.path.join(root, f)
        try:
            if os.path.getsize(p) > 250 * 1024 * 1024:
                continue
            data = open(p, 'rb').read()
        except Exception:
            continue
        for kw, enc in KEYS:
            try:
                pat = kw.encode(enc)
            except Exception:
                continue
            if pat in data:
                w('  %-16s %-12s -> %s' % (kw, enc, p[len(GAME) + 1:]))

w('')
w('=== 2c. afa 成员(解压后)搜索 ===')
for fn in sorted(os.listdir(GAME)):
    if not fn.lower().endswith('.afa'):
        continue
    try:
        data, ds, ents = open_afa(os.path.join(GAME, fn))
    except Exception:
        continue
    for name, off, size in ents:
        blob = data[off:off + size]
        if len(blob) < 8:
            continue
        cands = [blob]
        if blob[:2] == b'\x78':
            try:
                cands.append(zlib.decompressobj().decompress(blob))
            except Exception:
                pass
        got = set()
        for cb in cands:
            for kw, enc in KEYS:
                try:
                    pat = kw.encode(enc)
                except Exception:
                    continue
                if pat in cb:
                    got.add('%s/%s' % (kw, enc))
        if got:
            w('  %-16s %-52s %s' % (fn, name, sorted(got)))

rep.close()
print('ok')
