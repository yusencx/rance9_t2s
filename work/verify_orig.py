# -*- coding: utf-8 -*-
"""verify_orig.py —— 原版 ain 里这 14 个码位出现几次(确认是否全是我们写入的);
并给出'优先 E0-EA 生僻区'的候选池.
"""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
PATCH = r'<PROJECT_ROOT>\patch\original'
RUN = r'<PROJECT_ROOT>\run'
REP = WORK + r'\dbg_verify_orig.txt'
CONFLICT = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
            'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']
rep = io.open(REP, 'w', encoding='utf-8')


def msg1_texts(path):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    out = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        out.append(bytes((x - k - 0x60) & 0xFF for k, x in enumerate(body[p:p + ln])) if ln else b'')
        p += ln
    nv = body.find(b'NAME')
    return out, body[nv:]


def count(b, code):
    return b.count(bytes.fromhex(code))


o, oname = msg1_texts(PATCH + r'\Rance9.ain')
n, nname = msg1_texts(RUN + r'\Rance9.ain')
rep.write('原版 MSG1 条数=%d  成品=%d\n\n' % (len(o), len(n)))
rep.write('=== 14 槽: 原版 vs 成品 出现次数 (MSG1 文本) ===\n')
for k in CONFLICT:
    cb = bytes.fromhex(k)
    rep.write('  0x%s %r  原版=%d  成品=%d | NAME 原版=%d 成品=%d\n' % (
        k, cb.decode('cp932', 'replace'),
        sum(t.count(cb) for t in o), sum(t.count(cb) for t in n),
        oname.count(cb), nname.count(cb)))

rep.write('\n=== 原版里这些码位的上下文(若有) ===\n')
for k in CONFLICT:
    cb = bytes.fromhex(k)
    hits = [(i, t) for i, t in enumerate(o) if cb in t]
    if hits:
        rep.write('0x%s 命中 %d 条:\n' % (k, len(hits)))
        for i, t in hits[:3]:
            rep.write('   [%d] %r\n' % (i, t.decode('cp932', 'replace')[:70]))
    else:
        rep.write('0x%s 原版 0 条\n' % k)

# ---------- 候选池: 优先 E0-EA ----------
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
plain = open(WORK + r'\Rance9.ex.dec', 'rb').read()
ex_used = set()


def codes_of(b):
    s = set()
    i = 0
    nx = len(b)
    while i < nx - 1:
        b0, b1 = b[i], b[i + 1]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            s.add('%04X' % ((b0 << 8) | b1)); i += 2; continue
        i += 1
    return s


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
            ex_used |= codes_of(seg)
    q = e + 1

ain_text = set()
for t in n:
    ain_text |= codes_of(t)
ain_text |= codes_of(nname)
forbidden = ain_text | ex_used
rep.write('\n禁止集(ain文本∪ex常量) = %d, 其中 E0-EA 区 = %d\n' % (
    len(forbidden), len([x for x in forbidden if 0xE0 <= int(x[:2], 16) <= 0xEA])))

# 注意: 现有替位槽(910)也占用了一批码位, 但那些是我们自己的, 排除在外
ours = set('%04X' % v for v in slot.values())


def ok(code, lo, hi):
    b0, b1 = code >> 8, code & 0xFF
    if not (lo <= b0 <= hi):
        return False
    if not (0x40 <= b1 <= 0x7E or 0x80 <= b1 <= 0xFC) or b1 == 0x7F:
        return False
    k = '%04X' % code
    if k in forbidden:
        return False
    try:
        ch = bytes([b0, b1]).decode('cp932')
    except Exception:
        return False
    return len(ch) == 1


# 保留槽池: E0-EA 里原本空闲的 (排除 ex/ain, 但可复用我们已弃用的14个槽? 不, 那14个要恢复)
poolE = [c for c in range(0xE040, 0xEB00) if ok(c, 0xE0, 0xEA) and '%04X' % c not in ours]
pool8 = [c for c in range(0x8840, 0xA000) if ok(c, 0x88, 0x9F) and '%04X' % c not in ours]
rep.write('E0-EA 空闲候选 = %d\n88-9F 空闲候选 = %d\n' % (len(poolE), len(pool8)))

need = []
for k in CONFLICT:
    need.extend(c for c, v in slot.items() if '%04X' % v == k)
rep.write('\n=== 新槽建议(优先 E0-EA) ===\n')
chosen = {}
for ch, c in zip(need, poolE + pool8):
    chosen[ch] = c
    rep.write('  %s  %04X -> %04X (本义=%r)\n' % (
        ch, slot[ch], c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')))

json.dump({'reassign': {ch: chosen[ch] for ch in need}, 'release_slots': CONFLICT},
          io.open(WORK + r'\slot_reassign.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
rep.close()
print('ok')
