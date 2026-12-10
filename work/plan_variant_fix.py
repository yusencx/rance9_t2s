# -*- coding: utf-8 -*-
"""对 107 个「未换皮的非 GB2312 汉字码位」做决策分析。

判据分两层:
  L1 (文本层期望): 期望显示字 = char_map_v3.get(原字, 原字)   —— 文本层认为该码位该显示什么
                  若 期望 != 原字 -> 文本层与字库不一致 = 真 bug(用户看到的就是这种)
  L2 (渲染目标):   目标简体 = t2s(jp2t(原字)), 若 OpenCC 无操作再看是否有替位槽/手写表
"""
import io
import json
import sys

R = r'<PROJECT_ROOT>'
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))

from opencc import OpenCC
jp2t = OpenCC('jp2t')
t2s = OpenCC('t2s')

rows = []
for line in io.open(R + r'\work\dbg_unfixed.txt', encoding='utf-8'):
    line = line.rstrip('\n')
    if not line.strip():
        continue
    parts = line.split('\t')
    if len(parts) < 3:
        parts = line.split()
    n = int(parts[0]); code = int(parts[1], 16); ch = parts[2]
    disp = cm.get(ch, ch)
    need = (disp != ch)                      # 文本层期望 != 原字 -> 字库必须跟上
    tgt = t2s.convert(jp2t.convert(ch))
    conv_ok = (len(tgt) == 1 and tgt != ch)
    rows.append((n, code, ch, disp, need, tgt, conv_ok))

rows.sort(reverse=True)
out = io.open(R + r'\work\dbg_variant_decision.txt', 'w', encoding='utf-8')
out.write('列: 次数 码位 原字 | cMv3期望 必须修 | t2s(jp2t) 能转\n')
out.write('=' * 70 + '\n')
for n, code, ch, disp, need, tgt, conv_ok in rows:
    out.write('%5d 0x%04X %s | 期望=%-3s %-4s | ->%-3s %s\n' %
              (n, code, ch, disp, '必修' if need else '', tgt, 'OK' if conv_ok else 'MISS'))

must = [r for r in rows if r[4]]
out.write('\n总计 %d 个; 文本层已要求改(必修)=%d; 其中 t2s(jp2t) 能转=%d, 需手写=%d\n' %
          (len(rows), len(must), sum(1 for r in must if r[6]), sum(1 for r in must if not r[6])))
out.write('\n【必修名单】\n')
for n, code, ch, disp, need, tgt, conv_ok in must:
    out.write('  %5d 0x%04X %s -> %s  (cMv3=%s)\n' % (n, code, ch, disp, disp))
out.write('\n【不需修(期望==原字)但 t2s(jp2t) 能转的字, 可另行考虑】\n')
for n, code, ch, disp, need, tgt, conv_ok in rows:
    if not need and conv_ok:
        out.write('  %5d 0x%04X %s -> %s\n' % (n, code, ch, tgt))
out.close()

# 顺带验证: 躲/值 相关 4 个码位的 cMv3 取值
chk = io.open(R + r'\work\dbg_variant_check.txt', 'w', encoding='utf-8')
for ch in ['躱', '値', '喞', '撃', '偸', '頬', '呑', '隷', '戸', '汚', '朶', '込', '搾', '焔', '妬']:
    chk.write('%s -> char_map_v3=%s  在槽=%s\n' % (ch, cm.get(ch, '(无键)'), slot.get(ch, '(无)')))
chk.close()
print('done')
