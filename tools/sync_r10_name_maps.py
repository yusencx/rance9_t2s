# -*- coding: utf-8 -*-
"""把 2026-12-10 的两处修正同步进工作映射/词典（可重复构建用）。"""
import io, json, shutil, os

W = r'<PROJECT_ROOT>\work'

# 1) char_map_v3: 鶏->鸡, 歳->岁
p = W + r'\char_map_v3.json'
d = json.load(io.open(p, encoding='utf-8'))
assert d.get('鶏') == '鶏' and d.get('歳') == '歳'
if not os.path.exists(p + '.prev_r10name'):
    shutil.copyfile(p, p + '.prev_r10name')
d['鶏'] = '鸡'
d['歳'] = '岁'
json.dump(d, io.open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('char_map_v3: 鶏->鸡, 歳->岁; entries', len(d))

# 2) name_conv: 基露蒂 -> 琪尔蒂 (两条 NAME 记录)
p = W + r'\name_conv.json'
conv = json.load(io.open(p, encoding='utf-8'))
if not os.path.exists(p + '.prev_r10name'):
    shutil.copyfile(p, p + '.prev_r10name')
n = 0
for e in conv:
    if e.get('new') == '基露蒂':
        e['new'] = '琪尔蒂'
        e['newb'] = 'ee4ce057e4da'
        n += 1
    elif e.get('new') == '利萨斯亲卫队基露蒂':
        e['new'] = '利萨斯亲卫队琪尔蒂'
        e['newb'] = e['newb'].replace('8aee9849e4da', 'ee4ce057e4da')
        n += 1
assert n == 2, n
json.dump(conv, io.open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('name_conv updated', n)

# 3) dict_expand2: 主规则改为 基尔蒂->琪尔蒂，并补 基露蒂->琪尔蒂
p = W + r'\dict_expand2.json'
d = json.load(io.open(p, encoding='utf-8'))
if not os.path.exists(p + '.prev_r10name'):
    shutil.copyfile(p, p + '.prev_r10name')
hit = 0
for r in d['rules']:
    if r[0] == '基尔蒂':
        r[1] = '琪尔蒂'
        r[2] = 'R10 琪尔蒂/裸 实锤! R9基尔蒂->R10琪尔蒂(2026-12-10 修正)'
        hit += 1
assert hit == 1
if not any(r[0] == '基露蒂' for r in d['rules']):
    d['rules'].append(['基露蒂', '琪尔蒂', 'R10 琪尔蒂/裸 实锤! 旧译名基露蒂->琪尔蒂', '基露蒂'])
json.dump(d, io.open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('dict_expand2 updated')
