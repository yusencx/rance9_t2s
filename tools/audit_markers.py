# -*- coding: utf-8 -*-
"""全量审计: new ain里每个标记码出现处, 解码整句, 按规则词验证是否只在词内.
输出 work/dbg_audit.txt: 每个标记出现句 + 是否在目标词内."""
import io, json, struct, zlib
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
RULES = []
for s, o, _note, fake in d['rules']:
    src = fake if fake else s
    if len(src) == len(o):
        RULES.append((src, o))
markers = json.load(io.open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
# 标记码 -> (源字, 目标字, 所属词)
mark_info = {}
import opencc
_cc = opencc.OpenCC('t2s')
for src, o in RULES:
    st2s = _cc.convert(src)
    for j, (a, b) in enumerate(zip(st2s, o)):
        if a == b:
            continue
        code = markers.get('%s>%s' % (a, b))
        if code is not None:
            mark_info[code] = (a, b, src, o)
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.new', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
rep = io.open(r'<PROJECT_ROOT>\work\dbg_audit.txt', 'w', encoding='utf-8')
bad = 0
total = 0
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 400:
        continue
    rawb = bytes(body[start:start + ln])
    # 每个标记码是否出现
    for code, (a, b, src, o) in mark_info.items():
        emb = enc(struct.pack('>H', code))
        if emb not in rawb:
            continue
        total += 1
        t = dec(rawb).decode('cp932', errors='replace')
        # 期望: 该句应含源词src(或其t2s形态, 因其他字可能也被换成标记)
        # 检查: 把标记码位还原成目标字b后, 句中是否含目标词o
        t2 = t
        for cd, (aa, bb, ss, oo) in mark_info.items():
            try:
                mc = struct.pack('>H', cd).decode('cp932')
            except Exception:
                continue
            t2 = t2.replace(mc, bb)
        ok = (o in t2) or (src in t)
        if not ok:
            bad += 1
            if bad <= 40:
                rep.write('SUSPECT marker=%04X %s>%s src_word=%s dst_word=%s\n  raw_txt=%s\n  restored=%s\n' % (
                    code, a, b, src, o, t, t2))
rep.write('total_marks=%d suspect=%d\n' % (total, bad))
rep.close()
print('total=%d suspect=%d' % (total, bad), flush=True)
