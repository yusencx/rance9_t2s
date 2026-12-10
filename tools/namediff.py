# -*- coding: utf-8 -*-
"""生成 NAME 段变更预览: 用保守过滤(排除假名/标识符/格式符) + 等长要求,
列出所有会被改动的串(改前/改后), 供人工核对. 不写回."""
import io
import json
import re
import struct
import zlib
import opencc

cc = opencc.OpenCC('t2s')
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
NAME_RULES = []
for s, o, _n, f in d['rules']:
    src = f if f else s
    if len(src) == len(o):
        NAME_RULES.append((cc.convert(src), o))

# 击 的替位码(供 撃→击 用)
JI = slot.get('击')
JI_CH = struct.pack('>H', JI).decode('cp932') if JI else None

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
name_off = body.find(b'NAME')
q = name_off + 4
strs = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        strs.append((q, body[q:e]))
    q = e + 1

kana = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
cjk = re.compile(r'[\u4e00-\u9fff]')
bad_ascii = re.compile(r'[A-Za-z0-9_\\/%.:<>\[\]{}]')


def pipeline(s):
    t = s
    for a, b in NAME_RULES:
        t = t.replace(a, b)
    t = cc.convert(t)
    if JI_CH:
        t = t.replace('撃', JI_CH)
    return t


rep = io.open(r'<PROJECT_ROOT>\work\dbg_namediff.txt', 'w', encoding='utf-8')
changed = []
skipped_ident = 0
skipped_kana = 0
for off, b in strs:
    try:
        s = b.decode('cp932')
    except Exception:
        continue
    if not cjk.search(s):
        continue
    if kana.search(s):
        skipped_kana += 1
        continue
    if bad_ascii.search(s):
        skipped_ident += 1
        continue
    t = pipeline(s)
    if t == s:
        continue
    # 等长(字节)校验
    try:
        if len(t.encode('cp932')) != len(b):
            rep.write('LENDIFF %r -> %r\n' % (s, t))
            continue
    except Exception:
        rep.write('ENCFAIL %r -> %r\n' % (s, t))
        continue
    changed.append((off, s, t))
rep.write('可改串=%d (跳过 假名%d / 标识符%d)\n\n' % (len(changed), skipped_kana, skipped_ident))
for off, s, t in changed:
    rep.write('@%d\n  %r\n  ->%r\n' % (off, s, t))
rep.close()
print('changed=%d skip_kana=%d skip_ident=%d' % (len(changed), skipped_kana, skipped_ident), flush=True)
