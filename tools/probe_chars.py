# -*- coding: utf-8 -*-
"""精确探针: 1) 字符码位表; 2) NAME 段是否加密; 3) 1623 条逐位解读."""
import io, json, struct, zlib

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {}
for ch, code in slot.items():
    try:
        code2char[struct.pack('>H', code).decode('cp932')] = ch
    except Exception:
        pass
rev = {v: k for k, v in slot.items()}


def cps(c):
    try:
        return c.encode('cp932').hex()
    except Exception:
        return 'NO'


def show(code):
    b = bytes([code >> 8, code & 0xFF])
    ch = b.decode('cp932', 'replace')
    return 'slot字=%r cp932=%r reproject=%r' % (rev.get(code), ch, code2char.get(ch, '<非替位码>'))


rep = io.open(WORK + r'\dbg_probe.txt', 'w', encoding='utf-8')
for c in (0x93BF, 0x99C5, 0xF3A4, 0xE9B9, 0x9A5C, 0x9689):
    rep.write('0x%04X -> %s\n' % (c, show(c)))
rep.write('\n')
for ch in ['德', '徳', '卡', '喀', '吧', '罢', '斯']:
    rep.write('slot[%s]=%s  cp932=%s\n' % (ch, hex(slot[ch]) if ch in slot else None, cps(ch)))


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

# --- NAME 段明文性检查 ---
no = old[old.find(b'NAME'):]
nn = new[new.find(b'NAME'):]
po = no.split(b'\x00'); pn = nn.split(b'\x00')
rep.write('\n=== 原始 NAME[1098] 明文解码 ===\n')
rep.write('old plain: %r\n' % po[1098].decode('cp932', 'replace'))
rep.write('old dec() : %r\n' % dec(po[1098]).decode('cp932', 'replace'))
rep.write('new plain: %r\n' % pn[1098].decode('cp932', 'replace'))
rep.write('new dec() : %r\n' % dec(pn[1098]).decode('cp932', 'replace'))
rep.write('manifold: NAME非空条目数 old=%d new=%d\n' % (len(po), len(pn)))

# --- 1623 ---
rep.write('\n=== MSG1[1623] ===\n')
od = dec(o[1623]); nd = dec(n[1623])
rep.write('old dec = %s\n' % od.hex())
rep.write('old txt = %r\n' % od.decode('cp932'))
rep.write('new dec = %s\n' % nd.hex())
rep.write('new txt = %r\n' % nd.decode('cp932'))
rep.write('逐2字节:\n')
for k in range(0, min(len(od), len(nd)) - 1, 2):
    a = od[k:k + 2]; b = nd[k:k + 2]
    if a != b:
        rep.write('  @%d old=%s(%r) -> new=%s(%r)\n' % (
            k, a.hex(), a.decode('cp932', 'replace'), b.hex(), b.decode('cp932', 'replace')))
rep.close()
print('ok')
