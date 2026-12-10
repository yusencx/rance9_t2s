# -*- coding: utf-8 -*-
"""verify_kaba.py —— 逐条对比 旧ain vs 新ain, 证明只改了 罢->吧 / 喀->卡 两类, 无其他影响."""
import io, json, struct, zlib, re

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {}
for ch, code in slot.items():
    code2char[struct.pack('>H', code).decode('cp932', 'replace')] = ch


def reproject(t):
    return ''.join(code2char.get(c, c) for c in t)


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def load(path):
    raw = open(path, 'rb').read()
    return zlib.decompress(raw[16:])


def msg1(body):
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    out = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        out.append(body[p:p + ln]); p += ln
    return out


def nameparts(body):
    n = body.find(b'NAME')
    return body[n:]


old = load(RUN + r'\Rance9.ain')
new = load(RUN + r'\Rance9.ain.kaba')

rep = io.open(WORK + r'\dbg_kaba_verify.txt', 'w', encoding='utf-8')
rep.write('old len=%d  new len=%d  (须相等)\n' % (len(old), len(new)))

# --- MSG1 层级 ---
o = msg1(old); n = msg1(new)
rep.write('MSG1 条目 old=%d new=%d\n' % (len(o), len(n)))
assert len(o) == len(n)

OK_PAIR = re.compile(r'^[罢吧喀卡]*$')
bad = []
diffs = 0
for i, (a, b) in enumerate(zip(o, n)):
    if a == b:
        continue
    diffs += 1
    try:
        ta = reproject(dec(a).decode('cp932'))
        tb = reproject(dec(b).decode('cp932'))
    except Exception as e:
        bad.append((i, 'DECODE', str(e))); continue
    if len(ta) != len(tb):
        bad.append((i, 'LENCHG', '%r -> %r' % (ta, tb))); continue
    # 逐位比较: 差异位必须都属于 {罢->吧, 喀->卡}
    for x, y in zip(ta, tb):
        if x == y:
            continue
        if (x, y) in (('罢', '吧'), ('喀', '卡')):
            continue
        bad.append((i, 'BADCHAR', '%r -> %r (%s->%s)' % (ta, tb, x, y)))
        break

rep.write('MSG1 有差异条目=%d\n' % diffs)
rep.write('异常=%d\n' % len(bad))
for x in bad[:30]:
    rep.write('  BAD %s\n' % (x,))

# --- NAME 段 ---
no, nn = nameparts(old), nameparts(new)
rep.write('\nNAME 段 old=%d new=%d (须相等)\n' % (len(no), len(nn)))
# 按 NUL 切分比较
po = no.split(b'\x00'); pn = nn.split(b'\x00')
rep.write('NAME 条目 old=%d new=%d\n' % (len(po), len(pn)))
nbad = 0
if len(po) == len(pn):
    for i, (a, b) in enumerate(zip(po, pn)):
        if a == b:
            continue
        try:
            ta = reproject(a.decode('cp932')); tb = reproject(b.decode('cp932'))
        except Exception:
            nbad += 1; rep.write('  NAME BAD %d decode\n' % i); continue
        rep.write('  NAME[%d] %r -> %r\n' % (i, ta, tb))
        if len(ta) != len(tb):
            nbad += 1
else:
    nbad = -1
rep.write('NAME 异常=%d\n' % nbad)

# --- 其余段(CODE/FUNC/STRT/MAIN)必须逐字节相同 ---
for tag in [b'CODE', b'FUNC', b'STRT', b'MAIN']:
    io_ = old.find(tag); in_ = new.find(tag)
    rep.write('%s off old=%d new=%d same=%s\n' % (tag.decode(), io_, in_, io_ == in_))

same_all = (old == new)
rep.write('\n整体字节相同=%s (应 False)\n' % same_all)
rep.close()
print('diffs=%d bad=%d namebad=%d' % (diffs, len(bad), nbad))
