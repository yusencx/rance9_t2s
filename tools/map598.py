# -*- coding: utf-8 -*-
"""查id映射: proof id [598] 在msg1_plain里到底是哪一行, ain槽解码又是什么."""
import io, json, struct, zlib, ast
# proof [598]
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        if r.get('id') == '[598]':
            print('proof598 src=', r['src'])
            print('proof598 t2s=', r['t2s'])
            print('proof598 llm=', r['llm'])
            print('proof598 status=', r['status'])
            break
# msg1_plain
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    if ln.startswith('[598]'):
        print('plain598=', ast.literal_eval(ln.split('] ', 1)[1].strip())[:30])
        break
# ain槽: 第598号条目? 还是行号?
raw = open(r'<PROJECT_ROOT>\patch\original\Rance9.ain', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
for k in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if k in (598, 599, 600):
        print('slot%d len=%d %s' % (k, ln, dec(bytes(body[start:start + ln])).decode('cp932', errors='replace')[:30]))
