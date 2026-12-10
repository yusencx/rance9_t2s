# -*- coding: utf-8 -*-
import io
rep = io.open(r'<PROJECT_ROOT>\work\dbg_map598.txt', 'w', encoding='utf-8')
import json, struct, zlib, ast
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        if r.get('id') == '[598]':
            rep.write('proof598 src=%s\nt2s=%s\nllm=%s\nstatus=%s\n' % (r['src'], r['t2s'], r['llm'], r['status']))
            break
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    if ln.startswith('[598]'):
        rep.write('plain598=%s\n' % ast.literal_eval(ln.split('] ', 1)[1].strip())[:30])
        break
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
        rep.write('slot%d len=%d %s\n' % (k, ln, dec(bytes(body[start:start + ln])).decode('cp932', errors='replace')[:30]))
rep.close()
print('ok', flush=True)
