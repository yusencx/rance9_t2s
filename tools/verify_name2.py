# -*- coding: utf-8 -*-
"""验证 NAME 段修正(带反投影: 替位码还原成简体字)."""
import io
import json
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dump(path, tag):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    name_off = body.find(b'NAME')
    q = name_off + 4
    out = []
    while q < len(body):
        e = body.find(b'\x00', q)
        if e < 0:
            break
        if e > q:
            try:
                s = body[q:e].decode('cp932')
                out.append(''.join(inv.get(c, c) for c in s))
            except Exception:
                pass
        q = e + 1
    return '\n'.join(out)


rep = io.open(r'<PROJECT_ROOT>\work\dbg_verify_name2.txt', 'w', encoding='utf-8')
for path, tag in [(r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2', 'SURGEON2(基线)'),
                  (r'<PROJECT_ROOT>\run\Rance9.ain', 'RUN(部署)')]:
    blob = dump(path, tag)
    rep.write('=== %s ===\n' % tag)
    rep.write('出撃=%d 出击=%d | 利克=%d 里克=%d | 基爾蒂=%d 基露蒂=%d\n' % (
        blob.count('出撃'), blob.count('出击'), blob.count('利克'), blob.count('里克'),
        blob.count('基爾蒂'), blob.count('基露蒂')))
    rep.write('皮古=%d 琵歌=%d | 希拉=%d 席拉=%d | 克里姆=%d 克莉姆=%d\n' % (
        blob.count('皮古'), blob.count('琵歌'), blob.count('希拉'), blob.count('席拉'),
        blob.count('克里姆'), blob.count('克莉姆')))
    rep.write('撃倒=%d 击倒=%d\n' % (blob.count('撃倒'), blob.count('击倒')))
    for s in ['这场战斗的出击角色', '放弃此次出击', '击倒敌人', '打开道具仓库', '一撃解决了敌人', '一击解决了敌人']:
        if s in blob:
            rep.write('  FOUND %s\n' % s)
rep.close()
print('ok', flush=True)
