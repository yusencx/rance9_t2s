# -*- coding: utf-8 -*-
"""NAME 段转换(正式): 计算所有可改串 + 用 替位码 编码 + 收集缺码字.
输出 work/name_conv.json  [{off, old, new, oldbytes_hex, newbytes_hex}]  + work/name_need.json"""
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
bad = re.compile(r'[A-Za-z0-9_\\/.:;<>\[\]{}]')
FW_SLASH = '\uff0f'
# 繁体专用字(日文不用) —— 更严格
TRAD_SET = set('這們對說與來國會實發學點樣內關邊區戲聲樂寫讀嗎戰將擊鬥擇畫圖應據處條産檢驗擇標題隨機壞緣爲説讀嚴纖級')


def pipeline(s):
    t = s
    for a, b in NAME_RULES:
        t = t.replace(a, b)
    t = cc.convert(t)
    t = t.replace('撃', '击')
    return t


def is_display(s):
    if not cjk.search(s) or kana.search(s) or bad.search(s) or FW_SLASH in s:
        return False
    if ('@' in s) or any(ch in s for ch in '。？！～…，、：；') or any(ch in TRAD_SET for ch in s):
        return True
    return False


def encode_char(c, missing):
    o = ord(c)
    if o < 0x80:
        return bytes([o])
    try:
        return c.encode('cp932')
    except Exception:
        pass
    code = slot.get(c)
    if code is None:
        missing.add(c)
        return None
    return struct.pack('>H', code)


conv = []
need = set()
for off, b in strs:
    try:
        s = b.decode('cp932')
    except Exception:
        continue
    if not is_display(s):
        continue
    t = pipeline(s)
    if t == s:
        continue
    out = bytearray()
    ok = True
    for c in t:
        eb = encode_char(c, need)
        if eb is None:
            ok = False
            break
        out += eb
    if not ok or len(out) != len(b):
        continue
    conv.append({'off': off, 'old': s, 'new': t, 'oldb': b.hex(), 'newb': bytes(out).hex()})

json.dump(conv, io.open(r'<PROJECT_ROOT>\work\name_conv.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(sorted(need), io.open(r'<PROJECT_ROOT>\work\name_need.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('conv=%d need_new_chars=%d: %s' % (len(conv), len(need), ''.join(sorted(need))), flush=True)
