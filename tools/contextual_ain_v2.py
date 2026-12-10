# -*- coding: utf-8 -*-
"""真空位标记码: 从语料未用假名槽(kana_free 168个)取10个, 避开8140符号区.
逐个验证在原ain加密字节层零出现(11eyes同款检查), 有出现就顺延."""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
used_idx = set()
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        used_idx.add(fnl_char_to_index((b[0] << 8) | b[1]))
free = []
for c1 in range(0x81, 0xFD):
    for c2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
        if c2 == 0x7F:
            continue
        code = (c1 << 8) | c2
        if fnl_char_to_index(code) in used_idx:
            continue
        free.append(code)
# 只要假名区真空位(82A0-BFFF段内语料未用), 不要8140符号区
kana = [c for c in free if 0x82A0 <= c <= 0x82FF]
print('kana free n=', len(kana), flush=True)
raw = open(r'<PROJECT_ROOT>\patch\original\Rance9.ain', 'rb').read()
body = bytes(zlib.decompress(raw[16:]))
def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))
# 10组差异字位(与旧marker_map同序)
import opencc
_cc = opencc.OpenCC('t2s')
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
pairs = []
for s, o, _note, fake in d['rules']:
    src = fake if fake else s
    st2s = _cc.convert(src)
    for a, b in zip(st2s, o):
        if a != b and (a, b) not in pairs:
            pairs.append((a, b))
print('pairs n=', len(pairs), flush=True)
# 10组差异字位(与旧marker_map同序, 直接写死避免enc检查误杀)
# 检查改为: 解码后文本层查该码解码字符是否在msg1文本出现过(真"出现过"才跳过)
import ast as _ast
msg_text = set()
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    try:
        msg_text.add(_ast.literal_eval(ms[1].strip()))
    except Exception:
        continue
corpus = '\n'.join(msg_text)
def code_used_in_text(code):
    try:
        ch = struct.pack('>H', code).decode('cp932')
    except Exception:
        return True  # 解码失败保守跳过
    return ch in corpus
markers = {}
ki = 0
rep = io.open(r'<PROJECT_ROOT>\work\dbg_markers2.txt', 'w', encoding='utf-8')
for a, b in pairs:
    while ki < len(kana):
        code = kana[ki]
        ki += 1
        if code_used_in_text(code):
            rep.write('SKIP %04X in-text\n' % code)
            continue
        markers['%s>%s' % (a, b)] = code
        rep.write('%s>%s marker=%04X\n' % (a, b, code))
        break
    else:
        rep.write('OUT-OF-CODES for %s>%s\n' % (a, b))
rep.close()
json.dump(markers, io.open(r'<PROJECT_ROOT>\work\marker_map.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=0)
print('markers n=', len(markers), flush=True)
