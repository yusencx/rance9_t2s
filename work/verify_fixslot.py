# -*- coding: utf-8 -*-
"""verify_fixslot.py —— 校验: 新 slotmap 反投影后的 fixslot 文本 == 旧 slotmap 反投影后的原成品文本."""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
REP = WORK + r'\dbg_verify_fixslot.txt'
rep = io.open(REP, 'w', encoding='utf-8')
OLD = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
       'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']

old_slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
new_slot = json.load(io.open(WORK + r'\simp_slot_map.fixed.json', encoding='utf-8'))
OLD2NEW = dict(zip(OLD, ['E042', 'E044', 'E046', 'E048', 'E04A', 'E04B', 'E04C',
                         'E04D', 'E050', 'E051', 'E053', 'E054', 'E057', 'E058']))


def c2c(slot):
    d = {}
    for ch, code in slot.items():
        d['%04X' % code] = ch
    return d


o2c, n2c = c2c(old_slot), c2c(new_slot)


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def msg1(path):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    out = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        out.append(dec(body[p:p + ln]) if ln else b''); p += ln
    return out, body[body.find(b'NAME'):], body


def pairs(b):
    i = 0
    n = len(b)
    while i < n:
        b0 = b[i]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and i + 1 < n and \
           (0x40 <= b[i + 1] <= 0x7e or 0x80 <= b[i + 1] <= 0xfc):
            yield '%04X' % ((b0 << 8) | b[i + 1]); i += 2; continue
        yield '%02X' % b0; i += 1


def proj(b, m):
    return ''.join(m.get(k, bytes.fromhex(k).decode('cp932', 'replace') if len(k) == 4 else chr(int(k, 16))) for k in pairs(b))


o, onm, ob = msg1(RUN + r'\Rance9.ain')
f, fnm, fb = msg1(RUN + r'\Rance9.ain.fixslot')

bad = 0
for i, (a, b) in enumerate(zip(o, f)):
    if proj(a, o2c) != proj(b, n2c):
        bad += 1
        if bad <= 5:
            rep.write('[%d]\n  old=%r\n  new=%r\n' % (i, proj(a, o2c)[:70], proj(b, n2c)[:70]))
rep.write('MSG1 条数 old=%d new=%d  不一致=%d\n' % (len(o), len(f), bad))

# NAME
on = onm.split(b'\x00')
fn = fnm.split(b'\x00')
nbad = 0
for a, b in zip(on, fn):
    if proj(a, o2c) != proj(b, n2c):
        nbad += 1
        if nbad <= 5:
            rep.write('  NAME old=%r new=%r\n' % (proj(a, o2c)[:60], proj(b, n2c)[:60]))
rep.write('NAME 条数 old=%d new=%d 不一致=%d\n' % (len(on), len(fn), nbad))

# 旧槽应为 0
cnt = defaultdict(int)
for t in f:
    for k in pairs(t):
        if len(k) == 4:
            cnt[k] += 1
for t in fn:
    for k in pairs(t):
        if len(k) == 4:
            cnt[k] += 1
rep.write('\n旧槽残留: ' + ' '.join('%s=%d' % (k, cnt.get(k, 0)) for k in OLD) + '\n')
rep.write('新槽出现: ' + ' '.join('%s=%d' % (v, cnt.get(v, 0)) for v in OLD2NEW.values()) + '\n')
rep.close()
print('ok bad=%d nbad=%d' % (bad, nbad))
