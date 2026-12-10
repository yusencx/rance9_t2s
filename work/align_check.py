# -*- coding: utf-8 -*-
"""align_check.py —— 严格 2 字节对齐下, 统计原版 ain 里 14 旧槽 与 候选新槽 的出现次数.
(替代 verify_orig.py 里未对齐的 bytes.count 假阳性)
"""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
PATCH = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
REP = WORK + r'\dbg_align.txt'
OLD = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
       'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']
NEW = ['E042', 'E043', 'E044', 'E046', 'E047', 'E048', 'E049',
       'E04A', 'E04B', 'E04C', 'E04D', 'E050', 'E051', 'E053']

rep = io.open(REP, 'w', encoding='utf-8')
raw = open(PATCH, 'rb').read()
body = zlib.decompress(raw[16:])
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8


def codes_of(b):
    """严格对齐的 2 字节码位提取."""
    out = defaultdict(int)
    i = 0
    n = len(b)
    while i < n - 1:
        b0, b1 = b[i], b[i + 1]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            k = '%04X' % ((b0 << 8) | b1)
            out[k] += 1
            i += 2
            continue
        i += 1
    return out


tot = defaultdict(int)
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    if ln:
        d = bytes((x - k - 0x60) & 0xFF for k, x in enumerate(body[p:p + ln]))
        for k, v in codes_of(d).items():
            tot[k] += v
    p += ln

rep.write('原版 ain MSG1 对齐码位数 = %d\n\n' % len(tot))
rep.write('=== 14 个旧槽 (原版对齐次数) ===\n')
for k in OLD:
    rep.write('  0x%s %r  %d\n' % (k, bytes.fromhex(k).decode('cp932', 'replace'), tot.get(k, 0)))
rep.write('\n=== 14 个候选新槽 ===\n')
for k in NEW:
    rep.write('  0x%s %r  %d\n' % (k, bytes.fromhex(k).decode('cp932', 'replace'), tot.get(k, 0)))
rep.close()
print('ok')
