# -*- coding: utf-8 -*-
"""用 R10 官方串交叉验证人名: 每个name的官方形是否出现在 r10_strings.txt.
输出 work/dbg_r10check.txt"""
import io, json, re
r10 = io.open(r'<PROJECT_ROOT>\work\r10_strings.txt', encoding='utf-8', errors='replace').read()
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_r10check.txt', 'w', encoding='utf-8')
rep.write('r10_strings len=%d\n\n' % len(r10))
rep.write('=== rules 目标形 在 R10 官方串中 ===\n')
for s, o, note, fake in d['rules']:
    cnt = r10.count(o)
    if cnt:
        mark = 'OK'
    elif 'R10' in note:
        mark = '!!! 标注R10但0命中'
    else:
        mark = '(参考源非R10)'
    rep.write('%-10s R10命中=%-4d %s\n' % (o, cnt, mark))
rep.write('\n=== locks 锁定形 在 R10 官方串中 ===\n')
miss = []
for s, o, note in d['locks']:
    cnt = r10.count(o)
    mark = 'R10' if 'R10' in note else ''
    if cnt == 0 and 'R10' in note:
        miss.append(o)
    rep.write('%-14s R10命中=%-5d %s\n' % (o, cnt, note))
rep.write('\n未在R10串中命中但标注R10的: %s\n' % miss)
# 额外: 关键角色名逐个在R10里找上下文
rep.write('\n=== 关键名 R10 上下文 ===\n')
for name in ['里克', '琵歌', '席拉', '克莉姆', '米拉库露', '琪尔蒂', '汉蒂', '卡拉', '拜·罗德', '兰斯', '希露', '志津香', '加奈美', '玛利亚']:
    idxs = [m.start() for m in re.finditer(re.escape(name), r10)][:2]
    for j in idxs:
        seg = r10[max(0, j - 14):j + 14].replace('\n', '|')
        rep.write('%-8s ... %s\n' % (name, seg))
    if not idxs:
        rep.write('%-8s (无)\n' % name)
rep.close()
print('ok', flush=True)
