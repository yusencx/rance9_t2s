# -*- coding: utf-8 -*-
"""验证 run/ 的修正: NAME段UI串 + fnl新替位字(滤/辑)."""
import io
import json
import mmap
import struct
import sys
import zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_verify_name.txt', 'w', encoding='utf-8')

# NAME 段串表
name_off = body.find(b'NAME')
q = name_off + 4
allstr = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            allstr.append(body[q:e].decode('cp932'))
        except Exception:
            pass
    q = e + 1
blob = '\n'.join(allstr)
rep.write('NAME串=%d\n' % len(allstr))
rep.write('含"出撃"(旧)=%d\n' % blob.count('出撃'))
rep.write('含"出击"(新)=%d\n' % blob.count('出击'))
rep.write('含"利克"=%d, "里克"=%d\n' % (blob.count('利克'), blob.count('里克')))
rep.write('含"基爾蒂"=%d, "基露蒂"=%d\n' % (blob.count('基爾蒂'), blob.count('基露蒂'))) 
rep.write('含"皮古"=%d, "琵歌"=%d\n' % (blob.count('皮古'), blob.count('琵歌')))
rep.write('含"希拉"=%d, "席拉"=%d\n' % (blob.count('希拉'), blob.count('席拉')))
rep.write('含"克里姆"=%d, "克莉姆"=%d\n' % (blob.count('克里姆'), blob.count('克莉姆')))
rep.write('含"撃倒"=%d, "击倒"=%d\n' % (blob.count('撃倒'), blob.count('击倒')))
for s in ['這場戰斗的出撃角色', '这场战斗的出击角色', '放弃此次出撃', '放弃此次出击',
          '打開道具倉庫', '打开道具仓库', '撃倒敵人', '击倒敌人']:
    if s in blob:
        rep.write('FOUND: %s\n' % s)

# fnl 替位字 滤/辑
fh = open(r'<PROJECT_ROOT>\run\Rance9Font.fnl', 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
TAB = pos
for ch in ['滤', '辑']:
    code = slot[ch]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    rep.write('%s code=%04X idx=%d w=%d dp=%d dc=%d\n' % (ch, code, idx, w, dp, dc))
mm.close(); fh.close()
rep.close()
print('ok', flush=True)
