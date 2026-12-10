# -*- coding: utf-8 -*-
"""逐处 dump .ex 里 基爾蒂 / 夏普 的出现，找出「标题」那条串的来源。"""
import zlib, re, io

ROOT = r'<PROJECT_ROOT>'


def perm_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = bin(i).count('1')
        if tmp % 2 == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


def ex_decode(path):
    d = open(path, 'rb').read()
    csize = int.from_bytes(d[24:28], 'little')
    tab = perm_table()
    return zlib.decompress(bytes(tab[b] for b in d[32:32 + csize]))


plain = ex_decode(ROOT + r'\patch\original\Rance9.ex')
pat = '基爾蒂'.encode('cp932')
outs = []
pos = 0
while True:
    i = plain.find(pat, pos)
    if i < 0:
        break
    outs.append(i)
    pos = i + 1
print('occurrences:', len(outs))
rep = io.open(ROOT + r'\work\dbg_ex_title.txt', 'w', encoding='utf-8')
for i in outs:
    a = max(0, i - 90)
    b = min(len(plain), i + 60)
    seg = plain[a:b]
    rep.write('---- @%d ----\n' % i)
    rep.write('  HEX: %s\n' % ' '.join('%02X' % c for c in seg))
    rep.write('  932: %r\n' % seg.decode('cp932', 'replace'))
    # 只挑可读的 CJK/ASCII 串
    strs = []
    for m in re.finditer(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc]){2,}', seg):
        try:
            t = m.group().decode('cp932')
        except Exception:
            continue
        if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', t):
            strs.append(t)
    rep.write('  STR: %s\n' % strs)
rep.write('\n==== 只看含「爾蒂」的可读串（全文）====\n')
seen = set()
for m in re.finditer(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc]){2,}', plain):
    try:
        t = m.group().decode('cp932')
    except Exception:
        continue
    if '爾蒂' in t and t not in seen:
        seen.add(t)
        rep.write('  @%d %r\n' % (m.start(), t))
rep.close()
print('done')
