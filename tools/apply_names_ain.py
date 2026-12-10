# -*- coding: utf-8 -*-
"""ain人名整词换标记码: 只换规则词内的对应字(如"利克"里的"利"->8140, 不碰"利益"里的"利").
等长2字节对2字节, 其余字节不动. 输出 run/Rance9.ain.new"""
import io, json, struct, zlib
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
RULES = [(s, o) for s, o, _, _ in d['rules'] if len(s) == len(o)]
markers = json.load(io.open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
AIN = r'<PROJECT_ROOT>\run\Rance9.ain'
OUT = r'<PROJECT_ROOT>\run\Rance9.ain.new'
raw = open(AIN, 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
slots = []
p = i + 8
for k in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
changed = 0
rep = io.open(r'<PROJECT_ROOT>\work\dbg_ainnames.txt', 'w', encoding='utf-8')
for start, ln in slots:
    if ln == 0: continue
    rawb = bytes(body[start:start + ln])
    txt = dec(rawb).decode('cp932', errors='replace')
    new = txt
    # 整词替换: 先找词, 再把词内对应字换标记码字符(用标记码的cp932解码字符占位? 不行, 标记码cp932解码是假名)
    # 正确做法: 在字节层操作. 先把txt按cp932编码回字节, 在字节层找词字节串替换
    try:
        tbytes = txt.encode('cp932')
    except Exception:
        continue
    if len(tbytes) != ln:
        continue  # strip过的txt长度可能与raw不等(尾空格), 跳过避免错位; 实际rawb解码strip只去尾空白, 长度差=空白数
    out = bytearray(tbytes)
    hit = False
    for s, o in RULES:
        try:
            sb = s.encode('cp932')
        except Exception:
            continue
        # 在字节串里找词
        pos = 0
        while True:
            pos = bytes(out).find(sb, pos)
            if pos < 0: break
            # 词内逐字换标记码
            for j, (a, b) in enumerate(zip(s, o)):
                if a == b: continue
                code = markers.get('%s>%s' % (a, b))
                if code is None: continue
                mb = struct.pack('>H', code)
                out[pos + j * 2:pos + j * 2 + 2] = mb
                hit = True
            pos += len(sb)
    if not hit: continue
    if len(out) != ln: continue
    body[start:start + ln] = enc(bytes(out))
    changed += 1
    if changed <= 15:
        rep.write('FIX %s\n' % dec(bytes(out)).decode('cp932', errors='replace'))
rep.write('changed=%d\n' % changed)
rep.close()
print('changed=%d' % changed, flush=True)
comp = zlib.compress(bytes(body), 9)
ain = bytearray(raw[:8]) + struct.pack('<II', len(comp), len(body)) + comp
open(OUT, 'wb').write(ain)
import hashlib
print('wrote', OUT, len(ain), hashlib.sha256(bytes(ain)).hexdigest()[:16], flush=True)
