# -*- coding: utf-8 -*-
"""final_slots.py —— 最终候选槽计算 + 生成新 slotmap.
判据: 候选槽必须在 [原版ain] [成品ain] [ex常量] 三者中"对齐"零出现, 且不在已用槽中.
优先 E0-EA 生僻区, 不够再取 88-9F.
"""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
PATCH = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
RUN = r'<PROJECT_ROOT>\run\Rance9.ain'
DEC = WORK + r'\Rance9.ex.dec'
REP = WORK + r'\dbg_final_slots.txt'
OLD = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
       'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']
rep = io.open(REP, 'w', encoding='utf-8')


def codes_of(b):
    out = set()
    i = 0
    n = len(b)
    while i < n - 1:
        b0, b1 = b[i], b[i + 1]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            out.add('%04X' % ((b0 << 8) | b1)); i += 2; continue
        i += 1
    return out


def msg1_codes(path):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    s = set()
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        if ln:
            d = bytes((x - k - 0x60) & 0xFF for k, x in enumerate(body[p:p + ln]))
            s |= codes_of(d)
        p += ln
    s |= codes_of(body[body.find(b'NAME'):])
    return s


orig_codes = msg1_codes(PATCH)
new_codes = msg1_codes(RUN)
rep.write('原版ain码位=%d  成品ain码位=%d\n' % (len(orig_codes), len(new_codes)))

plain = open(DEC, 'rb').read()
ex_codes = set()
q = 0
nx = len(plain)
while q < nx:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = nx
    seg = plain[q:e]
    if 2 <= len(seg) <= 4000:
        try:
            s = seg.decode('cp932')
        except Exception:
            s = None
        if s and any(0x3040 <= ord(c) <= 0x9fff for c in s):
            ex_codes |= codes_of(seg)
    q = e + 1
rep.write('ex常量码位=%d\n' % len(ex_codes))

slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
ours = set('%04X' % v for v in slot.values())
for k in OLD:
    ours.discard(k)          # 这 14 个要释放

forbidden = orig_codes | new_codes | ex_codes | ours
rep.write('禁止集=%d\n' % len(forbidden))


def ok(code, lo, hi):
    b0, b1 = code >> 8, code & 0xFF
    if not (lo <= b0 <= hi):
        return False
    if not (0x40 <= b1 <= 0x7E or 0x80 <= b1 <= 0xFC) or b1 == 0x7F:
        return False
    if '%04X' % code in forbidden:
        return False
    try:
        ch = bytes([b0, b1]).decode('cp932')
    except Exception:
        return False
    return len(ch) == 1


poolE = [c for c in range(0xE040, 0xEB00) if ok(c, 0xE0, 0xEA)]
pool8 = [c for c in range(0x8840, 0xA000) if ok(c, 0x88, 0x9F)]
rep.write('E0-EA 可用=%d   88-9F 可用=%d\n' % (len(poolE), len(pool8)))

need = []
for k in OLD:
    need.extend(c for c, v in slot.items() if '%04X' % v == k)
rep.write('\n需重新安家(%d): %s\n' % (len(need), ''.join(need)))

pool = poolE + pool8
chosen = dict(zip(need, pool))
rep.write('\n=== 新槽 ===\n')
for ch in need:
    c = chosen[ch]
    rep.write('  %s  %04X -> %04X (本义=%r)\n' % (
        ch, slot[ch], c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')))

# 生成新 slotmap: 14 个字改指向新槽
newslot = dict(slot)
for ch in need:
    newslot[ch] = chosen[ch]
# 校验: 无重复值
vals = list(newslot.values())
assert len(vals) == len(set(vals)), '槽值重复!'
json.dump(newslot, io.open(WORK + r'\simp_slot_map.fixed.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
rep.write('\n已写出 simp_slot_map.fixed.json (共 %d 条, 值唯一)\n' % len(newslot))
rep.close()
print('ok')
