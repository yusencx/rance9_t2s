# -*- coding: utf-8 -*-
"""打包简体中文化补丁到 release/（2026-12-10 起以 patch/fixed 为源）:
  release/Rance9.ain / Rance9.ex / Rance9Font.fnl
  release/backup/*.orig            (patch/original 的原版备份)
  release/manifest.json           (sha256 + size + changelog)
  release/README.md / 安装.bat / 卸载.bat 不在此脚本内。
不改游戏原目录。"""
import hashlib
import json
import os
import shutil

PROJ = r'<PROJECT_ROOT>'
REL = os.path.join(PROJ, 'release')
FIX = os.path.join(PROJ, 'patch', 'fixed')
ORIG = os.path.join(PROJ, 'patch', 'original')

FILES = ['Rance9.ain', 'Rance9.ex', 'Rance9Font.fnl']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


os.makedirs(os.path.join(REL, 'backup'), exist_ok=True)
man = {'title': 'ランス9 简体中文化补丁', 'route': 'font-glyph-swap + text-rewrite',
       'files': {}, 'backup': {}, 'font': {}, 'changelog': []}
mp = os.path.join(REL, 'manifest.json')
if os.path.exists(mp):
    old = json.load(open(mp, encoding='utf-8'))
    man['changelog'] = old.get('changelog', [])

for name in FILES:
    s = os.path.join(FIX, name)
    d = os.path.join(REL, name)
    shutil.copyfile(s, d)
    man['files'][name] = {'size': os.path.getsize(d), 'sha256': sha256(d)}
    o = os.path.join(ORIG, name)
    assert os.path.exists(o), o
    bd = os.path.join(REL, 'backup', name + '.orig')
    shutil.copyfile(o, bd)
    man['backup'][name] = {'size': os.path.getsize(bd), 'sha256': sha256(bd)}

# 字库元数据
fmp = os.path.join(FIX, 'manifest.json')
if os.path.exists(fmp):
    man['font'] = json.load(open(fmp, encoding='utf-8'))
else:
    man['font'] = {'source': 'Rance9Font.fnl',
                   'filesize': os.path.getsize(os.path.join(FIX, 'Rance9Font.fnl')),
                   'sha256': sha256(os.path.join(FIX, 'Rance9Font.fnl'))}

if not any(c.get('rev') == '2026-12-10' for c in man['changelog']):
    man['changelog'].append({
        'rev': '2026-12-10',
        'reason': '玩家反馈：兰斯×露希安好感1 H 剧情的「鸡」仍是繁体；基露蒂在 R10 实为「琪尔蒂」',
        'font_repaint': {
            'codes': {'0x8C7B': '鶏->鸡', '0x8DCE': '歳->岁', '0xEE4C': '琪(人名用字)'},
            'faces_each': 76,
            'streams_added': 228,
            'tool': 'tools/fnl/patch_ji_sui_qi.py',
        },
        'name_fix': {
            'old': '基露蒂', 'new': '琪尔蒂',
            'ain_msg1': 1756, 'ain_name': 2, 'ex': 15,
            'tool': 'tools/fix_r10_name.py',
            'evidence': 'work/r10_strings.txt: 琪尔蒂 x12 / 基露蒂 x0；旧 r10check.py 的 0 命中误判已修',
        },
    })

json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(json.dumps(man, ensure_ascii=False, indent=2))
