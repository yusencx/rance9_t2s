# -*- coding: utf-8 -*-
"""kha_all.py —— 全面盘点 ain + ex 中"喀"及"阿尔X涅兹/喀勒/托喀勒"的实际用码与处数."""
import io, json, zlib, struct

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_khaall.txt', 'w', encoding='utf-8')

slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))   # 字 -> 码
inv = {c: ch for ch, c in slot.items()}
body = zlib.decompress(open(PROJ + r'\run\Rance9.ain', 'rb').read()[16:])
ex = open(W + r'\Rance9.ex.dec', 'rb').read()

KHA = 0x9A5C      # 喀
KA = 0xE9B9       # 卡 (替位槽)


def enc(name):
    """按 ain/ex 实际编码把字串转字节 (cp932 优先, 无码用替位槽)."""
    out = b''
    desc = []
    for ch in name:
        try:
            b = ch.encode('cp932')
            if len(b) == 2 and b[0] >= 0x81:
                out += b; desc.append('%s=%04X' % (ch, (b[0] << 8) | b[1])); continue
        except Exception:
            pass
        c = slot.get(ch)
        if c is None:
            return None, None
        out += bytes([c >> 8, c & 0xFF]); desc.append('%s=slot%04X' % (ch, c))
    return out, ' '.join(desc)


def cnt(blob, b):
    n = 0
    q = 0
    while True:
        i = blob.find(b, q)
        if i < 0:
            break
        n += 1; q = i + 1
    return n


rep.write('=== 逐名统计 ===\n')
NAMES = ['阿尔喀涅兹', '阿尔卡涅兹', '喀拉', '卡拉', '喀斯塔姆', '卡斯塔姆',
         '喀丽特', '卡丽特', '喀勒明克', '卡勒明克', '托喀勒', '托卡勒',
         '喀勒', '卡勒', '巴克冬戈']
for nm in NAMES:
    b, d = enc(nm)
    if b is None:
        rep.write('%-12s 无法编码\n' % nm)
        continue
    rep.write('%-12s ain=%-5d ex=%-5d   %s\n' % (nm, cnt(body, b), cnt(ex, b), d))

rep.write('\n=== ain 中所有含"喀"(9A5C)的上下文 ===\n')
q = 0
seen = 0
while True:
    i = body.find(bytes.fromhex('9A5C'), q)
    if i < 0:
        break
    s = body.rfind(b'\x00', max(0, i - 80), i)
    e = body.find(b'\x00', i, i + 80)
    seg = body[s + 1:e]
    try:
        rep.write('@0x%X  %s\n' % (i, seg.decode('cp932', 'replace')))
    except Exception:
        pass
    seen += 1
    q = i + 1
    if seen > 40:
        rep.write('...(截断)\n'); break
rep.write('ain 中 9A5C 总数 = %d\n' % cnt(body, bytes.fromhex('9A5C')))

rep.write('\n=== ex 中所有含"喀"(9A5C)的上下文 ===\n')
q = 0; seen = 0
while True:
    i = ex.find(bytes.fromhex('9A5C'), q)
    if i < 0:
        break
    s = ex.rfind(b'\x00', max(0, i - 80), i)
    e = ex.find(b'\x00', i, i + 80)
    rep.write('@0x%X  %s\n' % (i, ex[s + 1:e].decode('cp932', 'replace')))
    seen += 1
    q = i + 1
    if seen > 40:
        break
rep.write('ex 中 9A5C 总数 = %d\n' % cnt(ex, bytes.fromhex('9A5C')))
rep.close()
print('done')
