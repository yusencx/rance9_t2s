# -*- coding: utf-8 -*-
"""探针：标题名是否也在 Rance9.ain 里（MSG1 / NAME 段 / 其它段）。"""
import re, zlib

ROOT = r'<PROJECT_ROOT>'
NEEDLES = ['基爾蒂', '基露蒂', '夏普', '基爾蒂・夏普']


def load_ain(path):
    d = open(path, 'rb').read()
    assert d[:3] == b'AI2', d[:8]
    return zlib.decompress(d[16:])


def scan(tag, plain, decode_msg1=False):
    print('==== %s  plain=%d ====' % (tag, len(plain)))
    if decode_msg1:
        out = bytearray(plain)
        i = 0
        n = len(plain)
        while i < n:
            ln = int.from_bytes(plain[i:i + 4], 'little')
            if ln == 0 or ln > 400 or i + 4 + ln > n:
                i += 1
                continue
            for k in range(ln):
                out[i + 4 + k] = (plain[i + 4 + k] - k - 0x60) & 0xFF
            i += 4 + ln
        plain = bytes(out)
    s = plain.decode('cp932', errors='replace')
    for nd in NEEDLES:
        idxs = [m.start() for m in re.finditer(re.escape(nd), s)]
        print('  %-12s cnt=%d offs=%s' % (nd, len(idxs), idxs[:12]))
        for o in idxs[:6]:
            print('      ctx@%d: %s' % (o, s[max(0, o - 50):o + 30].replace('\n', '\\n')))
    print()


p = load_ain(ROOT + r'\release\Rance9.ain')
print('段落定位:')
for seg in (b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME'):
    i = p.find(seg)
    print('   %s @ %d' % (seg.decode(), i))
print()
scan('AIN 全文（含 MSG1 加密态）', p)
scan('AIN 全文（MSG1 解密后）', p, decode_msg1=True)
