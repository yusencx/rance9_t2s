# -*- coding: utf-8 -*-
"""分析 NAME 段(11054367..end)所有 NUL 串: 分类(ASCII标识符/日文标识符/中文显示文本),
并定位"中文显示文本块"的偏移范围."""
import io
import re
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
name_off = body.find(b'NAME')
rep = io.open(r'<PROJECT_ROOT>\work\dbg_namecat.txt', 'w', encoding='utf-8')

q = name_off + 4
# 跳过起始的 \0
strs = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        strs.append((q, body[q:e]))
    q = e + 1
rep.write('NAME段串数=%d, 范围=[%d, %d)\n' % (len(strs), name_off, len(body)))

kana = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
han = re.compile(r'[\u4e00-\u9fff]')
ascii_alnum = re.compile(r'[A-Za-z0-9_]')


def cls(b):
    try:
        t = b.decode('cp932')
    except Exception:
        return 'undecodable', ''
    if not kana.search(t) and not han.search(t):
        return 'ascii', t
    has_ascii = bool(ascii_alnum.search(t))
    has_under = '_' in t
    has_kana = bool(kana.search(t))
    has_han = bool(han.search(t))
    if has_under or (has_kana and has_ascii):
        return 'ident', t
    if has_han and not has_kana:
        return 'zh', t
    if has_kana and not has_han:
        return 'kana', t
    return 'mixed', t


from collections import Counter
c = Counter()
zh_block = []
for off, b in strs:
    k, t = cls(b)
    c[k] += 1
    if k == 'zh':
        zh_block.append((off, t))
rep.write('分类: %s\n' % dict(c))
rep.write('\n=== 中文显示文本(zh) 共%d条, 前40 ===\n' % len(zh_block))
for off, t in zh_block[:40]:
    rep.write('@%d %r\n' % (off, t))
rep.write('\nzh 偏移范围: %d .. %d\n' % (zh_block[0][0], zh_block[-1][0]) if zh_block else 'none')
# ident 里含汉字的样例
rep.write('\n=== ident(含下划线/混排) 样例 ===\n')
n = 0
for off, b in strs:
    k, t = cls(b)
    if k == 'ident' and han.search(t):
        rep.write('@%d %r\n' % (off, t))
        n += 1
        if n >= 25:
            break
rep.close()
print('分类:', dict(c), flush=True)
