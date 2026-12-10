# -*- coding: utf-8 -*-
"""ain_kha.py —— 查 ain 最终文本里这些名字实际用的字(判断 .ex 该不该跟改)."""
import io, json, zlib

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_ainkha.txt', 'w', encoding='utf-8')

body = zlib.decompress(open(PROJ + r'\run\Rance9.ain', 'rb').read()[16:])
slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))
inv = {}   # 码 -> 字
for ch, c in slot.items():
    inv[c] = ch
rep.write('替位槽 %d\n' % len(inv))


def scan(suffix, label):
    """搜 suffix, 打印前一码及还原字."""
    try:
        b = suffix.encode('cp932')
    except Exception as e:
        rep.write('%s 编码失败 %s\n' % (label, e)); return
    hits = {}
    q = 0
    while True:
        i = body.find(b, q)
        if i < 0:
            break
        if i >= 2:
            c = (body[i - 2] << 8) | body[i - 1]
            ch = inv.get(c)
            if ch is None:
                try:
                    ch = body[i - 2:i].decode('cp932')
                except Exception:
                    ch = '?'
            hits[(('%04X' % c), ch)] = hits.get((('%04X' % c), ch), 0) + 1
        q = i + 1
    rep.write('[%s] %d 处  前驱: %s\n' % (
        label, sum(hits.values()),
        ', '.join('%s(%s)x%d' % (k[0], k[1], v) for k, v in sorted(hits.items(), key=lambda x: -x[1]))))


rep.write('\n=== ain 文本中名字的前驱字 ===\n')
scan('斯塔姆', 'X斯塔姆')
scan('丽特', 'X丽特')
scan('勒明克', 'X勒明克')
scan('涅兹', 'X涅兹')
scan('拉之村', 'X拉之村')
scan('拉族', 'X拉族')

# 直接找几个完整名
rep.write('\n=== 直接搜完整名 ===\n')
for name in ('卡斯塔姆', '喀斯塔姆', '卡丽特', '喀丽特', '卡勒明克', '喀勒明克',
             '托卡勒', '托喀勒', '阿尔喀涅兹', '阿尔卡涅兹'):
    try:
        b = name.encode('cp932')
        rep.write('  %s : %d 处\n' % (name, body.count(b) if len(b) == len(name) * 2 else 0))
    except Exception:
        # 含无码字 -> 用替位码拼
        bb = b''
        ok = True
        for ch in name:
            try:
                x = ch.encode('cp932')
                if len(x) == 2:
                    bb += x; continue
            except Exception:
                pass
            c = slot.get(ch)
            if c is None:
                ok = False; break
            bb += bytes([c >> 8, c & 0xFF])
        if ok:
            rep.write('  %s (替位拼) : %d 处  [%s]\n' % (name, body.count(bb), bb.hex(' ').upper()))
        else:
            rep.write('  %s : 无法编码\n' % name)
rep.close()
print('done')
