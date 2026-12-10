# -*- coding: utf-8 -*-
"""查 run 里 0xEAA3 的所有出现: 行号 / 原始解码 / proof状态 / 该行 fin 来源."""
import io, json, struct, zlib
VETO = {59496, 62130}
finals = {}
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        idx = int(r['id'].strip('[]'))
        finals[idx] = r


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
rep = io.open(r'<PROJECT_ROOT>\work\dbg_eaa3.txt', 'w', encoding='utf-8')
hits = 0
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    rb = bytes(body[s:s + ln])
    if b'\xea\xa3' in rb or bytes([0xEA, 0xA3]) in rb:
        # 解密后判断
        try:
            t = dec(rb).decode('cp932')
        except Exception:
            t = '?'
        if '\ueaa3' in t or '凜' in t:
            pass
        # 直接查解密后是否有 凜
    try:
        t = dec(rb).decode('cp932')
    except Exception:
        continue
    if '凜' not in t:
        continue
    hits += 1
    r = finals.get(idx)
    st = r.get('status') if r else 'NOT-IN-PROOF'
    rep.write('[%d] status=%s\n  dec=%s\n' % (idx, st, t[:60]))
    if r:
        rep.write('  t2s=%s\n  llm=%s\n' % (r.get('t2s', '')[:60], r.get('llm', '')[:60]))
    if hits >= 12:
        break
rep.write('\ntotal_凜_hits=%d\n' % hits)
rep.close()
print('hits=%d' % hits, flush=True)
