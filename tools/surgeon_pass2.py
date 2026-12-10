# -*- coding: utf-8 -*-
"""第二遍: 未覆盖句确定性规则替换.
对proof未覆盖的MSG1槽: 解码 -> OpenCC t2s打底 -> dict rules整词替换(差异字走替罪羊码)
-> 等长编码写回. proof已覆盖的26620槽不动.
输出: 在 run/Rance9.ain.surgeon 上继续改, 写 run/Rance9.ain.surgeon2"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
from particlefix import fix_particles
import opencc
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
RULES = []
for s, o, _note, fake in d['rules']:
    src = fake if fake else s
    if len(src) == len(o):
        RULES.append((src, o))
cc = opencc.OpenCC('t2s')
# scapegoat code -> simplified char (反投影)
inv_slot = {}
for _simp, _code in slot.items():
    try:
        inv_slot[struct.pack('>H', _code).decode('cp932')] = _simp
    except Exception:
        pass


def reproject(b):
    try:
        raw_t = b.decode('cp932')
    except Exception:
        return None
    return ''.join(inv_slot.get(c, c) for c in raw_t)


cov = set()
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        cov.add(int(r['id'].strip('[]')))
print('covered=%d rules=%d' % (len(cov), len(RULES)), flush=True)

AIN = r'<PROJECT_ROOT>\run\Rance9.ain.surgeon'
OUT = r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2'
raw = open(AIN, 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))


def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln

rep = io.open(r'<PROJECT_ROOT>\work\dbg_pass2.txt', 'w', encoding='utf-8')
changed = skipped = 0
rule_hits = {}
for idx in range(cnt):
    if idx in cov:
        continue
    start, ln = slots[idx]
    if ln == 0 or ln > 2000:
        continue
    rawb = bytes(body[start:start + ln])
    try:
        t = dec(rawb).decode('cp932')
    except Exception:
        continue
    # 无CJK跳过
    has_cjk = False
    for c in t:
        if '\u4e00' <= c <= '\u9fff':
            has_cjk = True
            break
    if not has_cjk:
        continue
    fin = cc.convert(t)
    if len(fin) != len(t):
        skipped += 1
        continue
    # 整词规则替换
    hit_rule = None
    for src, o in RULES:
        st2s = cc.convert(src)
        pos = 0
        while True:
            pos = fin.find(st2s, pos)
            if pos < 0:
                break
            fin = fin[:pos] + o + fin[pos + len(o):]
            hit_rule = src
            pos += len(o)
    fin = fix_particles(fin)
    # 编码
    fb = bytearray()
    ok = True
    for c in fin:
        oc = ord(c)
        if oc < 128:
            fb.append(oc)
            continue
        sc = slot.get(c)
        if sc is not None:
            fb += struct.pack('>H', sc)
            continue
        try:
            fb += c.encode('cp932')
        except Exception:
            ok = False
            break
    if not ok or len(fb) != ln:
        skipped += 1
        continue
    # 硬校验: 反投影必须与fin逐字一致(防替罪羊码落在单字节假名区)
    if reproject(bytes(fb)) != fin:
        skipped += 1
        continue
    body[start:start + ln] = enc(bytes(fb))
    changed += 1
    if hit_rule:
        rule_hits[hit_rule] = rule_hits.get(hit_rule, 0) + 1
        if rule_hits[hit_rule] <= 3:
            try:
                rep.write('RULE [%d] %s\n' % (idx, fin[:50]))
            except Exception:
                pass
rep.write('changed=%d skipped=%d\n' % (changed, skipped))
for k, v in sorted(rule_hits.items(), key=lambda x: -x[1]):
    rep.write('  rulehits=%d\n' % v)
rep.close()
comp = zlib.compress(bytes(body), 9)
newf = bytearray(raw[:16])
newf[8:12] = struct.pack('<I', len(bytes(body)))
newf += comp
newf[12:16] = struct.pack('<I', len(bytes(newf)) - 16)
io.open(OUT, 'wb').write(bytes(newf))
print('changed=%d skipped=%d nrules=%d' % (changed, skipped, len(rule_hits)), flush=True)
