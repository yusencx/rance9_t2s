# -*- coding: utf-8 -*-
"""fix_slot_conflict2.py —— 修正统计口径: ain 只取 MSG1 文本+NAME 段; ex 只取 NUL 字符串常量.
输出: 冲突槽的"真实"文本占用 + 重算候选池 + 新方案.
"""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
DEC = WORK + r'\Rance9.ex.dec'
REP = WORK + r'\dbg_fix_slot2.txt'

slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
CONFLICT = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
            'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']
rep = io.open(REP, 'w', encoding='utf-8')


def codes_of(b):
    out = defaultdict(int)
    i = 0
    n = len(b)
    while i < n - 1:
        b0, b1 = b[i], b[i + 1]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            out['%04X' % ((b0 << 8) | b1)] += 1
            i += 2
            continue
        i += 1
    return out


# ---------- ain: MSG1 解密文本 ----------
raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
ain_used = defaultdict(int)
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    if ln:
        d = bytes((x - k - 0x60) & 0xFF for k, x in enumerate(body[p:p + ln]))
        for k, v in codes_of(d).items():
            ain_used[k] += v
    p += ln
# NAME 段 (明文)
nv = body.find(b'NAME')
for k, v in codes_of(body[nv:]).items():
    ain_used[k] += v
rep.write('ain(MSG1文本+NAME) 码位去重 = %d\n' % len(ain_used))

# ---------- ex: NUL 分隔字符串常量 ----------
plain = open(DEC, 'rb').read()
ex_used = defaultdict(int)
q = 0
n = len(plain)
while q < n:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = n
    seg = plain[q:e]
    if 2 <= len(seg) <= 4000:
        try:
            s = seg.decode('cp932')
        except Exception:
            s = None
        if s and any(0x3040 <= ord(c) <= 0x9fff for c in s):
            for k, v in codes_of(seg).items():
                ex_used[k] += v
    q = e + 1
rep.write('ex(NUL常量串) 码位去重 = %d\n' % len(ex_used))

rep.write('\n=== 14 个冲突槽 ===\n')
for k in CONFLICT:
    who = [c for c, v in slot.items() if '%04X' % v == k]
    rep.write('  0x%s 服务=%s | ain文本=%d ex常量=%d  (CP932本义=%r)\n' % (
        k, who, ain_used.get(k, 0), ex_used.get(k, 0),
        bytes.fromhex(k).decode('cp932', 'replace')))

# ---------- 候选池: 避开 ain文本 ∪ ex常量 ----------
forbidden = set(ain_used) | set(ex_used)
rep.write('\n禁止集合 = %d\n' % len(forbidden))


def ok(code):
    b0, b1 = code >> 8, code & 0xFF
    if not (0x88 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xEA):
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


pool = [c for c in range(0x8840, 0xEB00) if ok(c)]
rep.write('可用候选槽 = %d\n' % len(pool))

need = []
for k in CONFLICT:
    need.extend(c for c, v in slot.items() if '%04X' % v == k)
rep.write('\n需重新安家 = %d: %s\n' % (len(need), ''.join(need)))

newmap = dict(zip(need, pool))
rep.write('\n=== 新槽建议 ===\n')
for ch in need:
    c = newmap[ch]
    rep.write('  %s  %04X -> %04X  (新槽CP932本义=%r)\n' % (
        ch, slot[ch], c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')))

# 冲突槽恢复后: 这些槽服务的字搬走, 槽本身要恢复"原义不重绘"
rep.write('\n=== 需从绘制集合移除(即恢复日语本义)的槽 ===\n')
rep.write('  ' + ' '.join(CONFLICT) + '\n')

json.dump({'reassign': {ch: newmap[ch] for ch in need},
           'release_slots': CONFLICT},
          io.open(WORK + r'\slot_reassign.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
rep.close()
print('ok')
