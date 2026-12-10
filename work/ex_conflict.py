# -*- coding: utf-8 -*-
"""ex_conflict.py —— 检查 ex 使用的码位与我们的替位槽是否冲突; 并核对 ex 字符是否被 fnl 重绘."""
import io, json
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
DEC = WORK + r'\Rance9.ex.dec'
plain = open(DEC, 'rb').read()
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
done = set(json.load(io.open(WORK + r'\build_state.json', encoding='utf-8'))['done'])
rev = {}
for ch, c in slot.items():
    rev['%04X' % c] = ch

REP = WORK + r'\dbg_ex_conflict.txt'
rep = io.open(REP, 'w', encoding='utf-8')

# ex 使用的全部 2 字节码位
used = defaultdict(int)
i = 0
n = len(plain)
while i < n - 1:
    b0, b1 = plain[i], plain[i + 1]
    if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
        used['%04X' % ((b0 << 8) | b1)] += 1
        i += 2
        continue
    i += 1

rep.write('ex 使用 2 字节码位去重 = %d\n' % len(used))
rep.write('我们的替位槽数 = %d\n\n' % len(rev))

hit = {k: (rev[k], used[k]) for k in used if k in rev}
rep.write('=== 冲突: ex 用到的码位 已被我们征用为替位槽  %d 个 ===\n' % len(hit))
for k in sorted(hit):
    our, cnt = hit[k]
    orig = bytes.fromhex(k).decode('cp932', 'replace')
    rep.write('  0x%s  ex本义=%r  ->  我们画成了=%r   (ex 中出现 %d 次)\n' % (k, orig, our, cnt))

# 也检查: ex 用到的码位里, 有多少被 fnl 重绘了
tot = len(used)
dr = len([k for k in used if k in done])
rep.write('\nex 码位中已被 fnl 重绘 = %d / %d\n' % (dr, tot))

# ex 里"汉字"码位但未被重绘, 且不是替位码
miss = [k for k in used if k not in done and k not in rev]
rep.write('未被重绘且非替位码 = %d 个\n' % len(miss))
rep.close()
print('ok')
