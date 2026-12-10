# -*- coding: utf-8 -*-
"""name_feasible.py —— 验证 .ex 人名替换的每个目标字是否有 CP932 码位; 无码的找替位槽."""
import io, json

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_feasible.txt', 'w', encoding='utf-8')

PAIRS = [('皮古', '琵歌'), ('基爾蒂', '基露蒂'), ('利克', '里克'),
         ('希拉', '席拉'), ('身分', '身份'), ('喀拉', '卡拉'),
         ('米拉庫爾', '米拉库露')]

slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))
inv = {'%04X' % v: k for k, v in slot.items()}     # 简体字 -> 槽码

rep.write('槽数=%d\n\n' % len(slot))
lack = []
for src, dst in PAIRS:
    rep.write('[%s -> %s]\n' % (src, dst))
    for ch in dst:
        try:
            b = ch.encode('cp932')
            if len(b) == 2 and b[0] >= 0x81:
                rep.write('   %s  OK  cp932=%04X\n' % (ch, (b[0] << 8) | b[1]))
                continue
            if len(b) == 1:
                rep.write('   %s  单字节(半角) %02X  ★需注意\n' % (ch, b[0]))
                continue
        except Exception:
            pass
        s = inv.get(ch)
        rep.write('   %s  ★无 cp932 码   替位槽=%s\n' % (ch, s))
        lack.append((ch, s))
    rep.write('\n')

rep.write('=== 无码字汇总 ===\n')
for ch, s in lack:
    rep.write('%s -> %s\n' % (ch, s or '★无槽可用!'))
rep.close()
print('lack=%d' % len(lack))
