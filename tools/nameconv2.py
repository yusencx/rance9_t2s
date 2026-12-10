# -*- coding: utf-8 -*-
"""NAME 段转换 v2 (安全): 只改"确为中文 UI 文本".
触发条件(满足其一):
  a) 含中文虚词/标点/@ (说明是中文句子, 非日文标识符)
  b) 含词表命中的人名/专名 (dict_expand2 rules+locks)
排除: 含假名 / ASCII 标识符字符 / 路径符(\\ / 全角／) / 全角字母.
变换: 词表整词替换(假繁源->简体) + OpenCC t2s + 撃->击.
等长校验, 缺码字走替位表."""
import io
import json
import re
import struct
import zlib
import opencc

cc = opencc.OpenCC('t2s')
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))

# 词表: 假繁源 -> 简体目标 (rules 用第4元素fake, locks 用第1元素源)
NAME_MAP = {}
for s, o, _n, f in d['rules']:
    src = f if f else s
    if len(src) == len(o):
        NAME_MAP[src] = o
for s, o, _n in d['locks']:
    if len(s) == len(o):
        NAME_MAP[s] = o
NAME_KEYS = sorted(NAME_MAP, key=len, reverse=True)

KANA = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
CJK = re.compile(r'[\u4e00-\u9fff]')
ASCII_BAD = re.compile(r'[A-Za-z0-9_\\/.:;<>\[\]{}]')
FW_ALNUM = re.compile(r'[\uff10-\uff19\uff21-\uff3a\uff41-\uff5a]')
FW_SLASH = '\uff0f'
PARTICLES = set('的了是在要请这那我你他她们会能不没有已将被把给对为与和或但而就也都 很太更个些等之则若除此该向于从到再又还好呢吧呀啊哦嗯哎嘿'.replace(' ', ''))
# 显式黑名单: 战斗数据属性键(游戏内部按名匹配, 不可改)
BLACKLIST = set(['攻撃最小', '攻撃最大', '装備最大', '装備初期', '最終段階',
                 '移動速', '移動遅', '移動無', '攻撃範囲', '攻撃種別', '移動'])


def has_name(s):
    return any(k in s for k in NAME_KEYS)


def is_chn(s):
    return any(ch in PARTICLES for ch in s) or any(p in s for p in '。？！～…，、：；@')


def transform(s):
    t = s
    for k in NAME_KEYS:
        if k in t:
            t = t.replace(k, NAME_MAP[k])
    t = cc.convert(t)
    t = t.replace('撃', '击')
    return t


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


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2', 'rb').read()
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

conv = []
need = set()
skipped_path = skipped_kana = 0
for off, b in strs:
    try:
        s = b.decode('cp932')
    except Exception:
        continue
    if not CJK.search(s):
        continue
    if s in BLACKLIST:
        skipped_path += 1
        continue
    if KANA.search(s) or ASCII_BAD.search(s) or FW_SLASH in s or FW_ALNUM.search(s):
        skipped_path += 1
        continue
    if not (is_chn(s) or has_name(s)):
        skipped_kana += 1
        continue
    t = transform(s)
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_nameconv2.txt', 'w', encoding='utf-8')
rep.write('可改=%d 跳过(日文/路径/标识符)=%d 跳过(非中文非词表)=%d 缺码=%s\n\n' % (
    len(conv), skipped_path, skipped_kana, ''.join(sorted(need))))
for e in conv:
    rep.write('@%d %r -> %r\n' % (e['off'], e['old'], e['new']))
rep.close()
print('conv=%d skip_path=%d skip_other=%d need=%s' % (len(conv), skipped_path, skipped_kana, ''.join(sorted(need))), flush=True)
