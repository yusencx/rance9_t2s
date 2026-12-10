# -*- coding: utf-8 -*-
"""dump_bytes.py —— dump .ex 中若干名字的原始字节, 找出"显示为某字"的真实码位."""
import io, json

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_bytes.txt', 'w', encoding='utf-8')
plain = open(W + r'\Rance9.ex.dec', 'rb').read()
cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))

for off, label in [(0xB92CC, '露希安・喀丽特'), (0xBDD6C, '露希安・喀丽特2'),
                   (0x19B130, '玛利奥・喀勒明克'), (0x19BDCC, '托喀勒'),
                   (0xA5538, '传说中的黑髪喀拉'), (0xA5E34, '原喀斯塔姆'),
                   (0xBA7D8, '阿尔喀涅兹')]:
    seg = plain[off:off + 40]
    e = seg.find(b'\x00')
    if e >= 0:
        seg = seg[:e]
    rep.write('@0x%X  %s\n' % (off, label))
    rep.write('  raw: %s\n' % ' '.join('%02X' % b for b in seg))
    try:
        s = seg.decode('cp932')
        rep.write('  cp932: %s\n' % s)
        rep.write('  shown: %s\n' % ''.join(cmap.get(c, c) for c in s))
    except Exception as ex:
        rep.write('  cp932 fail %s\n' % ex)
    # 逐码
    j = 0
    row = []
    while j < len(seg):
        b0 = seg[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(seg):
            c = (b0 << 8) | seg[j + 1]
            ch = seg[j:j + 2].decode('cp932', 'replace')
            row.append('%04X=%s->%s' % (c, ch, cmap.get(ch, ch)))
            j += 2
        else:
            j += 1
    rep.write('  codes: %s\n\n' % ' '.join(row))

# 反查: 哪些字在 cmap_v3 里映射到 '丽'
rep.write('cmap_v3 中映射到"丽"的: %s\n' % [k for k, v in cmap.items() if v == '丽'])
rep.write('cmap_v3 中映射到"卡"的: %s\n' % [k for k, v in cmap.items() if v == '卡'])
rep.write('cmap_v3 中映射到"库"的: %s\n' % [k for k, v in cmap.items() if v == '库'])
rep.close()
print('done')
