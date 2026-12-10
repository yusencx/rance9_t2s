# -*- coding: utf-8 -*-
"""关键判定：.ex 里的字节按 CP932 解 vs 按 GBK 解，哪个才是玩家看到的？
以此确定「哈尼喵拼字」到底是哪种编码机制，以及标题/正文各走哪条渲染路径。"""
import re

ROOT = r'<PROJECT_ROOT>'
import zlib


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
    raw = bytes(tab[b] for b in d[32:32 + csize])
    return zlib.decompress(raw)


def dec_both(bs):
    out = []
    for e in ('cp932', 'gbk', 'gb18030', 'utf-8'):
        try:
            out.append('%s=%r' % (e, bs.decode(e)))
        except Exception as ex:
            out.append('%s=<err>' % e)
    return '  '.join(out)


plain = ex_decode(ROOT + r'\patch\original\Rance9.ex')
for probe in ['親衛隊小隊長', '基爾蒂', '基露蒂', '夏普']:
    for enc in ('cp932', 'gbk'):
        try:
            pat = probe.encode(enc)
        except Exception:
            continue
        for m in list(re.finditer(re.escape(pat), plain))[:3]:
            a = max(0, m.start() - 6)
            bs = plain[a:m.start() + len(pat) + 6]
            print('[%s/%s] @%d  BYTES=%s' % (probe, enc, m.start(), ' '.join('%02X' % c for c in bs)))
            print('     %s' % dec_both(bs))
    print()

# 正文首句「利萨斯王国亲卫队小队长」的各种编码形态是否存在
print('--- 正文首句 各编码形态 ---')
for cand in ('利萨斯王国亲卫队小队长', '利薩斯王國親衛隊小隊長', '利萨丝王国亲卫队小队长'):
    for enc in ('cp932', 'gbk'):
        try:
            pat = cand.encode(enc)
        except Exception:
            continue
        n = plain.count(pat)
        print('  %-16s / %-5s cnt=%d' % (cand, enc, n))
print()
# 直接从 0xA65AA 附近 dump 原文（按 cp932 与 gbk 两种视图）
seg = plain[0xA65A0:0xA6650]
print('@0xA65A0 BYTES=%s' % ' '.join('%02X' % c for c in seg))
print('  cp932 = %r' % seg.decode('cp932', 'replace'))
print('  gbk   = %r' % seg.decode('gbk', 'replace'))
