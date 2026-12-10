# -*- coding: utf-8 -*-
"""dump 疑点条目字节: MSG1[1623] 与 NAME[1098], old vs new."""
import io, json, struct, zlib

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {}
for ch, code in slot.items():
    code2char[struct.pack('>H', code).decode('cp932', 'replace')] = ch

# 看看 德/徳 在 slot 表里怎么登记的
rep = io.open(WORK + r'\dbg_bad.txt', 'w', encoding='utf-8')
for ch in '德徳适':
    c = slot.get(ch)
    rep.write('slot[%s] = %s\n' % (ch, hex(c) if c else None))
# 反查 code2char
for ch in '德徳':
    for k, v in code2char.items():
        if v == ch:
            rep.write('code2char: %r(0x%04X) -> %s\n' % (k, struct.unpack('>H', k.encode('cp932'))[0], v))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def load(p):
    return zlib.decompress(open(p, 'rb').read()[16:])


def msg1(body):
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    out = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        out.append(body[p:p + ln]); p += ln
    return out


old = load(RUN + r'\Rance9.ain')
new = load(RUN + r'\Rance9.ain.kaba')
o = msg1(old); n = msg1(new)
for i in (1623, 91689):
    rep.write('\nMSG1[%d]\n  old raw=%s\n' % (i, o[i].hex()))
    rep.write('  old dec=%s\n' % dec(o[i]).hex())
    rep.write('  old txt=%r\n' % dec(o[i]).decode('cp932'))
    rep.write('  new raw=%s\n' % n[i].hex())
    rep.write('  new txt=%r\n' % dec(n[i]).decode('cp932'))

# NAME[1098]
no = old[old.find(b'NAME'):]
nn = new[new.find(b'NAME'):]
po = no.split(b'\x00'); pn = nn.split(b'\x00')
rep.write('\nNAME[1098]\n  old=%s\n' % po[1098].hex())
try:
    rep.write('  oldtxt=%r\n' % po[1098].decode('cp932'))
except Exception as e:
    rep.write('  oldtxt ERR %s\n' % e)
rep.write('  new=%s\n' % pn[1098].hex())
try:
    rep.write('  newtxt=%r\n' % pn[1098].decode('cp932'))
except Exception as e:
    rep.write('  newtxt ERR %s\n' % e)
rep.close()
print('ok')
