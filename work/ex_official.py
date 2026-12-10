# -*- coding: utf-8 -*-
"""ex_official.py —— 按 libsys4/ex.c 官方算法解 Rance9.ex (查表置换 + zlib), 再搜按钮标签.
布局: 0 HEAD | 8 EXTF | 16 nr_blocks | 20 DATA | 24 csize | 28 usize | 32 数据
"""
import io, struct, zlib

SRC = r'<PROJECT_ROOT>\run\Rance9.ex'
OUT = r'<PROJECT_ROOT>\work\Rance9.ex.dec'
REP = r'<PROJECT_ROOT>\work\dbg_ex.txt'

data = open(SRC, 'rb').read()
rep = io.open(REP, 'w', encoding='utf-8')
rep.write('ex size=%d\n' % len(data))
rep.write('head: %s\n' % ' '.join('%02X' % b for b in data[:64]))
for tag in (b'HEAD', b'EXTF', b'DATA'):
    rep.write('%-5s @ %d\n' % (tag.decode(), data.find(tag)))

nr_blocks = struct.unpack_from('<I', data, 16)[0]
csize = struct.unpack_from('<I', data, 24)[0]
usize = struct.unpack_from('<I', data, 28)[0]
rep.write('nr_blocks=%d csize=%d usize=%d  avail=%d\n' % (nr_blocks, csize, usize, len(data) - 32))


def make_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = (i & 0x55) + ((i >> 1) & 0x55)
        tmp = (tmp & 0x33) + ((tmp >> 2) & 0x33)
        tmp = (tmp & 0x0F) + ((tmp >> 4) & 0x0F)
        if (tmp & 1) == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


tab = make_table()
rep.write('table[0:16] = %s\n' % ' '.join('%02X' % b for b in tab[:16]))

enc = data[32:32 + csize]
dec = bytes(tab[b] for b in enc)
plain = None
for name, fn in (('zlib', lambda b: zlib.decompress(b)),
                 ('raw-deflate', lambda b: zlib.decompress(b, -15)),
                 ('gzip', lambda b: zlib.decompress(b, 31))):
    try:
        plain = fn(dec)
        rep.write('decompress OK via %s -> %d bytes\n' % (name, len(plain)))
        break
    except Exception as e:
        rep.write('decompress FAIL via %s: %s\n' % (name, e))

if plain is None:
    rep.close()
    print('FAIL')
    raise SystemExit(1)

open(OUT, 'wb').write(plain)
rep.write('saved %s (%d bytes)\n\n' % (OUT, len(plain)))

# ---- 搜按钮标签 / 页面名 ----
targets = {
    '情報':      b'\x8f\xee\x95\xf1',
    '的情報':    b'\x93\x49\x8f\xee\x95\xf1',
    'の情報':    b'\x82\xcc\x8f\xee\x95\xf1',
    'ページ':    b'\x83\xda\x81\x5b\x83\x57',
    'ランス':    b'\x83\x89\x83\x93\x83\x58',
    '大陸':      b'\x91\xe5\x97\xa4',
    '豆知識':    b'\x93\x8c\x92\x6d\x8e\xaf',
    'まめ知識':  b'\x82\xdc\x82\xdf\x92\x6d\x8e\xaf',
}
rep.write('=== 关键词命中 ===\n')
for k, pat in targets.items():
    hits = []
    st = 0
    while True:
        i = plain.find(pat, st)
        if i < 0:
            break
        hits.append(i)
        st = i + 1
        if len(hits) > 30:
            break
    rep.write('%-10s %d 命中 %s\n' % (k, len(hits), [hex(x) for x in hits[:30]]))

# ---- 可打印串扫描 ----
rep.write('\n=== 含汉字/假名的字符串 (前 400 条) ===\n')
cur = bytearray()
curpos = 0
n = 0
for i, b in enumerate(plain):
    if b in (0x09, 0x0a, 0x0d):
        b = 0
    if 0x20 <= b <= 0x7e or 0x81 <= b <= 0x9f or 0xe0 <= b <= 0xfc:
        if not cur:
            curpos = i
        cur.append(b)
    else:
        if len(cur) >= 4:
            try:
                s = bytes(cur).decode('cp932')
            except Exception:
                s = None
            if s:
                kana = sum(1 for c in s if 0x3040 <= ord(c) <= 0x30ff)
                han = sum(1 for c in s if 0x4e00 <= ord(c) <= 0x9fff)
                if han >= 2 or kana >= 2:
                    if n < 400:
                        rep.write('@0x%06X %r\n' % (curpos, s))
                    n += 1
        cur = bytearray()
rep.write('\n(共 %d 条)\n' % n)
rep.close()
print('ok')
