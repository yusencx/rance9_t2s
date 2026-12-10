# -*- coding: utf-8 -*-
"""诊断 凜(U+51DC): cp932码 / paint来源 / fixed里的dp."""
import io, json, mmap, struct, zlib, os, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import opencc
cc = opencc.OpenCC('t2s')

ch = '\u51dc'
print('char=%r conv=%r' % (ch, cc.convert(ch)), flush=True)
for F, tag in [(r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl', 'orig'),
               (r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl', 'fixed')]:
    fh = open(F, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
    TAB = pos
    b = ch.encode('cp932')
    code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    print('%s code=%04X idx=%d w=%d dp=%d dc=%d painted=%s' % (
        tag, code, idx, w, dp, dc, dp >= os.path.getsize(r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl')), flush=True)
    mm.close(); fh.close()
# 码位是否被 slotmap 征用
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
b = ch.encode('cp932')
code = (b[0] << 8) | b[1]
owner = [k for k, v in slot.items() if v == code]
print('slotmap owner of %04X = %r' % (code, owner), flush=True)
print('凜 in slotmap key:', '凜' in slot, flush=True)
