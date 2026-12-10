# -*- coding: utf-8 -*-
"""外科手术逐句写回 v1: proof_full_v5 final文本 -> 原ain MSG1槽, 字节等长替换.
编码: ascii 1B; 有cp932码的字用其码; 无码简体字用simp_slot_map替罪羊码.
等长: 与原槽cp932字节长比, 不等/含未覆盖字符 -> fallback t2s或原样, 计入报告.
只处理proof覆盖的26690行(按id [N] 定位到msg1_plain行号 -> ain槽).
输出 run/Rance9.ain.surgeon + work/dbg_surgeon_write.txt"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
from particlefix import fix_particles
import opencc
_cc = opencc.OpenCC('t2s')
_d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
# 人名/专名整词规则(等长): 覆盖行也要应用(LLM按role_names改过一部分, 但喀拉->卡拉等后加的没有)
_NAME_RULES = []
for _s, _o, _n, _f in _d['rules']:
    _src = _f if _f else _s
    if len(_src) == len(_o):
        _NAME_RULES.append((_cc.convert(_src), _o))


def apply_names(s):
    for a, b in _NAME_RULES:
        if a in s:
            s = s.replace(a, b)
    return s

proof = r'<PROJECT_ROOT>\work\proof_full_v5.jsonl'
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
AIN = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
OUT = r'<PROJECT_ROOT>\run\Rance9.ain.surgeon'

# proof id -> final. 否决2句强制t2s: [59496]情->想改坏, [62130]既然->毕竟多余.
VETO_T2S = {59496, 62130}
finals = {}
for ln in io.open(proof, encoding='utf-8'):
    ln = ln.strip()
    if not ln:
        continue
    try:
        batch = json.loads(ln)
    except Exception:
        continue
    for r in batch.get('rows', []):
        st = r.get('status', '')
        fin = r['llm'] if st.startswith('fixed') else r['t2s']
        try:
            idx = int(r['id'].strip('[]'))
        except Exception:
            continue
        if idx in VETO_T2S:
            fin = r['t2s']
        fin = apply_names(fin)
        fin = fix_particles(fin)
        finals[idx] = (r.get('src', ''), fin)
print('finals=%d' % len(finals), flush=True)

# scapegoat code -> simplified char (反查用)
inv_slot = {}
for _simp, _code in slot.items():
    try:
        inv_slot[struct.pack('>H', _code).decode('cp932')] = _simp
    except Exception:
        pass


def reproject(b):
    """bytes(cp932) -> 显示文本: 替罪羊码还原成其简体字."""
    try:
        raw_t = b.decode('cp932')
    except Exception:
        return None
    return ''.join(inv_slot.get(c, c) for c in raw_t)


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
print('msgslots=%d' % cnt, flush=True)

# msg1_plain行号 -> ain槽: proof id是msg1_plain方括号内序号, plain文件行按顺序对应MSG1条目.
# 先建 序号->行号, 再 行号->ain槽序号(同序).
plain_seq = {}
fp = io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8').readlines()
for n, ln in enumerate(fp):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    s = ms[0].strip('[')
    try:
        plain_seq[int(s)] = n
    except Exception:
        pass
# proof id就是MSG1槽序号(598->slot598, 已验证解码一致). 直接用.
# 注意proof id有重复条目(同id出现两次, 如[721]): 以proof文件里最后一次出现为准.
print('plain=%d (not needed, id==slot)' % len(plain_seq), flush=True)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_surgeon_write.txt', 'w', encoding='utf-8')
changed = skipped = 0
uncovered = set()
for idx, (src, fin) in sorted(finals.items()):
    if idx < 0 or idx >= len(slots):
        skipped += 1
        continue
    start, ln = slots[idx]
    rawb = bytes(body[start:start + ln])
    # 原槽解码应与src一致(校验定位)
    try:
        orig = dec(rawb).decode('cp932')
    except Exception:
        skipped += 1
        continue
    # 编final: 无cp932码的字用替罪羊码; 有码字——若其码被slotmap征用(替罪羊),
    # 则该字本身也必须走自己的替罪羊码(借壳槽已被改画, 原码显示已变),
    # 否则用其原码(借壳槽字形已换皮, 显示简体).
    # 例: 德有码ED9E但ED9E槽已画"适", 故德写德自己的替罪羊码.
    fb = bytearray()
    ok = True
    for c in fin:
        o = ord(c)
        if o < 128:
            fb.append(o)
            continue
        sc = slot.get(c)
        if sc is not None:
            fb += struct.pack('>H', sc)
            continue
        try:
            fb += c.encode('cp932')
        except Exception:
            uncovered.add(c)
            ok = False
            break
    if not ok or len(fb) != ln:
        skipped += 1
        if skipped <= 10:
            rep.write('SKIP [%d] len %d->%d\n' % (idx, ln, len(fb) if ok else -1))
        continue
    # 硬校验(防替罪羊码落在单字节假名区导致错位): 反投影必须与fin逐字一致
    if reproject(bytes(fb)) != fin:
        skipped += 1
        if skipped <= 10:
            rep.write('SKIP-ROUNDTRIP [%d]\n' % idx)
        continue
    body[start:start + ln] = enc(bytes(fb))
    changed += 1
rep.write('changed=%d skipped=%d uncovered=%s\n' % (changed, skipped, ''.join(sorted(uncovered))))
rep.close()
comp = zlib.compress(bytes(body), 9)
newf = bytearray(raw[:16])
# 头布局(与原文件一致): @8=dec明文长(11222650), @12=压缩流长(但原文件此处=4171831=filelen-16?).
# 实测原文件: @8=11222650(dec), @12=4171831(filelen-16, 不是comp_len!).
# 引擎按@12=filelen-16读流(或根本不用@12). 照抄原文件写法: @12=filelen-16.
newf[8:12] = struct.pack('<I', len(bytes(body)))
newf += comp
newf[12:16] = struct.pack('<I', len(bytes(newf)) - 16)
io.open(OUT, 'wb').write(bytes(newf))
print('changed=%d skipped=%d uncovered=%d wrote %s' % (changed, skipped, len(uncovered), OUT), flush=True)
