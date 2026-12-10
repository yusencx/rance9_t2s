# -*- coding: utf-8 -*-
"""ain人名整词换标记码 v2: 纯加密字节层操作, 不经decode往返.
对每条规则词 s->o: 加密词字节 enc(s.cp932) 在rawb里找, 找到则把词内差异字位换成 enc(标记码2字节).
等长, 其余不动. 输出 run/Rance9.ain.new"""
import io, json, struct, zlib
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
# 用第4元素R9假繁原文当源词(t2s形态如"基尔蒂"的"尔"无CP932, 假繁"基爾蒂"的"爾"有码0x8EA2)
RULES = []
for s, o, _note, fake in d['rules']:
    src = fake if fake else s
    if len(src) == len(o):
        RULES.append((src, o))
markers = json.load(io.open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
AIN = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
OUT = r'<PROJECT_ROOT>\run\Rance9.ain.new'
raw = open(AIN, 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
# 规则 -> (加密词字节, [(词内字偏移, 加密标记2字节)])
# 标记key用t2s形态(尔>露), 源词用假繁(基爾蒂): 差异字位按位置对齐, key取t2s对
import opencc
_cc = opencc.OpenCC('t2s')
compiled = []
for s, o in RULES:
    try:
        sb = s.encode('cp932')
    except Exception:
        continue
    esb = enc(sb)
    diffs = []
    ok = True
    st2s = _cc.convert(s)
    for j, (a, b) in enumerate(zip(st2s, o)):
        if a == b:
            continue
        code = markers.get('%s>%s' % (a, b))
        if code is None:
            ok = False
            break
        try:
            mb = struct.pack('>H', code)
            assert len(mb) == 2
        except Exception:
            ok = False
            break
        diffs.append((j * 2, enc(mb)))
    if not ok:
        continue
    compiled.append((esb, diffs))
print('compiled rules n=', len(compiled), flush=True)
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
slots = []
p = i + 8
for k in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
changed = 0
rep = io.open(r'<PROJECT_ROOT>\work\dbg_ainnames2.txt', 'w', encoding='utf-8')
for start, ln in slots:
    if ln == 0:
        continue
    rawb = bytes(body[start:start + ln])
    out = bytearray(rawb)
    hit = False
    for esb, diffs in compiled:
        # 在原rawb上找(不在已换的out上找), 避免二次换; 位置映射到out同偏移写
        pos = 0
        while True:
            pos = rawb.find(esb, pos)
            if pos < 0:
                break
            for off, emb in diffs:
                out[pos + off:pos + off + 2] = emb
                hit = True
            pos += len(esb)
    if not hit:
        continue
    body[start:start + ln] = out
    changed += 1
    if changed <= 10:
        rep.write('FIX slot@%d %s\n' % (start, dec(bytes(out)).decode('cp932', errors='replace')))
rep.write('changed=%d\n' % changed)
rep.close()
print('changed=%d' % changed, flush=True)
comp = zlib.compress(bytes(body), 9)
# 头16B: AI2\0 + uk(4B) + compsize@8 + decsize@12 ; 原文件 comp_field=11222650=dec, dec_field=4171831=file-16
# 即 @8=解压后长, @12=文件总长-16. 照此写.
newfile_len = 16 + len(comp)
ain = bytearray(raw[:8]) + struct.pack('<II', len(body), newfile_len - 16) + comp
assert len(ain) == newfile_len
open(OUT, 'wb').write(ain)
import hashlib
print('wrote', OUT, len(ain), hashlib.sha256(bytes(ain)).hexdigest()[:16], flush=True)
