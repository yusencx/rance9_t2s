# -*- coding: utf-8 -*-
"""诊断: 哩/罢/卡/喀/对 在部署态(反投影后)的真实显示与来源(原生码 or 替位槽)."""
import io, json, struct, zlib, re
from collections import Counter

WORK = r'<PROJECT_ROOT>\work'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
# char -> code ; code -> display char
code2char = {}
for ch, code in slot.items():
    code2char[code] = ch


def rawchar(code):
    try:
        return struct.pack('>H', code).decode('cp932')
    except Exception:
        return None


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])

rep = io.open(WORK + r'\dbg_diag_kbl.txt', 'w', encoding='utf-8')

# 0) 目标字的编码/槽位情况
rep.write('=== 目标字编码情况 ===\n')
for c in '哩罢卡吧喀对':
    try:
        b = c.encode('cp932')
        enc = b.hex()
    except Exception:
        enc = '无cp932'
    rep.write('  %s U+%04X  cp932=%s  slot=%s\n' % (c, ord(c), enc, slot.get(c)))
rep.write('\n替位槽总数=%d\n' % len(slot))

# 1) MSG1
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
E_raw = {}
E_dis = {}
nbad = 0
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        nbad += 1
        continue
    E_raw[idx] = t
    E_dis[idx] = ''.join(code2char.get(ord(ch), ch) for ch in t)

rep.write('\nMSG1 条目=%d  cp932解码失败=%d\n' % (cnt, nbad))


def scan(target, name):
    rep.write('\n=== [%s] 显示字统计 ===\n' % name)
    n_slot = 0
    n_native = 0
    hits = 0
    ctx = Counter()
    samples = []
    for idx in sorted(E_dis):
        d = E_dis[idx]
        if target not in d:
            continue
        hits += 1
        r = E_raw[idx]
        # 判断目标字在 raw 里是原生还是槽
        for j, ch in enumerate(d):
            if ch != target:
                continue
            rch = r[j] if j < len(r) else ''
            if ord(rch) in code2char:
                n_slot += 1
            else:
                n_native += 1
            sl = d[max(0, j - 3):j + 3]
            ctx[sl] += 1
        if len(samples) < 12:
            samples.append((idx, d[:56].replace('\n', '@')))
    rep.write('  命中行=%d  目标字: 原生码=%d 替位槽=%d\n' % (hits, n_native, n_slot))
    rep.write('  上下文(前后3字) top:\n')
    for k, c in ctx.most_common(20):
        rep.write('    %s : %d\n' % (k, c))
    rep.write('  样例:\n')
    for idx, d in samples:
        rep.write('    [%d] %s\n' % (idx, d))


for tg, nm in [('哩', '哩'), ('罢', '罢'), ('卡', '卡'), ('喀', '喀')]:
    scan(tg, nm)

# 2) NAME 段
rep.write('\n=== NAME 段 ===\n')
name_off = body.find(b'NAME')
q = name_off + 4
nstr = 0
nstr_hit = 0
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        nstr += 1
        b = body[q:e]
        try:
            t = b.decode('cp932')
        except Exception:
            t = None
        if t:
            d = ''.join(code2char.get(ord(ch), ch) for ch in t)
            for tg in '哩罢卡吧喀':
                if tg in d:
                    nstr_hit += 1
                    if nstr_hit <= 40:
                        rep.write('  [%s] %r\n' % (tg, d[:70]))
                    break
    q = e + 1
rep.write('NAME 串=%d 命中(哩/罢/卡/吧/喀)=%d\n' % (nstr, nstr_hit))

rep.close()
print('ok entries=%d bad=%d' % (cnt, nbad), flush=True)
