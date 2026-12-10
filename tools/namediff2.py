# -*- coding: utf-8 -*-
"""NAME 段安全过滤 v2: 只改"纯中文显示文本".
排除: 含假名 / ASCII `_ \ / . % : ; < > [ ] {}` 字母数字 / 全角 ／ → 标识符·路径·数据键.
要求: 含 CJK, 且 (含 @ 或 句读标点 或 繁体专用字 或 撃).
输出预览 + 缺码字清单. 不写回."""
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
fw_slash = '\uff0f'
# 繁体专用字(日文不使用)
TRAD_SET = set('這們對說個為與來時國會後過開實現發學點種樣幾內無關係邊錯區門間題語話資遊戲員動聲樂書寫讀課認嗎進遠們將選擇擊敵決獲練鬥')


def pipeline(s):
    t = s
    for a, b in NAME_RULES:
        t = t.replace(a, b)
    t = cc.convert(t)
    t = t.replace('撃', '击')   # 日文新字体 -> 简体
    return t


def is_display(s):
    if not cjk.search(s):
        return False
    if kana.search(s):
        return False
    if bad.search(s):
        return False
    if fw_slash in s:
        return False
    if ('@' in s) or any(ch in s for ch in '。？！～…，、：；') or any(ch in TRAD_SET for ch in s):
        return True
    return False


rep = io.open(r'<PROJECT_ROOT>\work\dbg_namediff2.txt', 'w', encoding='utf-8')
changed = []
missing = set()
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
    try:
        tb = t.encode('cp932')
    except Exception:
        # 有字无 CP932 码: 记缺失字
        for c in t:
            if ord(c) < 0x80:
                continue
            try:
                c.encode('cp932')
            except Exception:
                if c not in slot:
                    missing.add(c)
        rep.write('NOCODE %r -> %r\n' % (s, t))
        continue
    if len(tb) != len(b):
        rep.write('LENDIFF %r -> %r\n' % (s, t))
        continue
    changed.append((off, s, t))

rep.write('\n可改=%d, 缺码字=%d: %s\n\n' % (len(changed), len(missing), ''.join(sorted(missing))))
for off, s, t in changed:
    rep.write('@%d %r -> %r\n' % (off, s, t))
rep.close()
print('changed=%d missing=%d %s' % (len(changed), len(missing), ''.join(sorted(missing))), flush=True)
