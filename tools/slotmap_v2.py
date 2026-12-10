# -*- coding: utf-8 -*-
"""替罪羊槽位 v2: 849个缺码简体字 -> 生僻汉字区真空位.
候选池: 汉字区(88A1-9FFF, E040-FCFC)内, 文本层零出现 的码.
排序: 按码从大到小(越生僻越优先), 逐个取, 每个验证cp932可解码 + 文本层零出现.
·(中点)特殊: 用假名区真空位(82A0起第一个文本零出现).
输出 work/simp_slot_map.json (简体字->码int), work/dbg_slotmap_v2.txt"""
import io, json, struct, ast
corpus = set()
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    try:
        corpus.add(ast.literal_eval(ms[1].strip()))
    except Exception:
        continue
text = '\n'.join(corpus)
print('corpus chars loaded', flush=True)

def in_text(code):
    try:
        ch = struct.pack('>H', code).decode('cp932')
    except Exception:
        return True
    return ch in text

# 缺码字清单(沿用盘点结果: final文本里无cp932码的849字)
need = json.load(io.open(r'<PROJECT_ROOT>\work\need_chars.json', encoding='utf-8'))
need = [c for c in need if ord(c) >= 128]
print('need=%d (from need_chars.json)' % len(need), flush=True)

# 候选池: 生僻汉字区, 从大到小. 上限ED(避开Fxxx外字/IBM扩展, fnl可能无槽);
# 下限889F. 要求cp932可解码 + 文本层零出现.
# 自撞排除: final文本里有码字(如德/增/螂)的原码, 不得征用(否则该字写回无槽可走).
import opencc as _occ
_cc0 = _occ.OpenCC('t2s')
_final_coded = set()
for _ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    _ln = _ln.strip()
    if not _ln:
        continue
    _b = json.loads(_ln)
    for _r in _b.get('rows', []):
        _st = _r.get('status', '')
        _fin = _r['llm'] if _st.startswith('fixed') else _r['t2s']
        for _c in _fin:
            if ord(_c) < 128:
                continue
            try:
                _bb = _c.encode('cp932')
            except Exception:
                continue
            if len(_bb) == 2:
                _final_coded.add((_bb[0] << 8) | _bb[1])
print('final_coded=%d (reserve, never draft)' % len(_final_coded), flush=True)
# 额外: 部署文本全字符集的码也绝不能被征用(否则该字显示成替罪羊的字)
_tc_path = r'<PROJECT_ROOT>\work\text_chars.json'
import os as _os
if _os.path.exists(_tc_path):
    for _ch in json.load(io.open(_tc_path, encoding='utf-8')):
        try:
            _bb = _ch.encode('cp932')
        except Exception:
            continue
        if len(_bb) == 2:
            _final_coded.add((_bb[0] << 8) | _bb[1])
    print('reserve_with_textchars=%d' % len(_final_coded), flush=True)
pool = []
for c1 in range(0xED, 0x87, -1):
    # 只许合法双字节首字节: 0x88-0x9F(一级) 或 0xE0-0xEA(二级生僻)
    # 严禁 0x80-0x87(符号/假名) 和 0xA0-0xDF(单字节半角假名, 会破坏字节对齐)
    if not (0x88 <= c1 <= 0x9F or 0xE0 <= c1 <= 0xEA):
        continue
    for c2 in list(range(0xFC, 0x7F, -1)):
        if c2 == 0x7F or not ((0x40 <= c2 <= 0x7E) or (0x80 <= c2 <= 0xFC)):
            continue
        code = (c1 << 8) | c2
        if code in _final_coded:
            continue
        try:
            struct.pack('>H', code).decode('cp932')
        except Exception:
            continue
        if not in_text(code):
            pool.append(code)
print('pool=%d first=%04X last=%04X' % (len(pool), pool[0], pool[-1]), flush=True)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_slotmap_v2.txt', 'w', encoding='utf-8')
rep.write('need=%d pool=%d\n' % (len(need), len(pool)))
slot = {}
for i, c in enumerate(need):
    if i >= len(pool):
        rep.write('OUT-OF-POOL %s\n' % c)
        continue
    slot[c] = pool[i]
    if i < 10 or i >= len(need) - 5:
        try:
            orig = struct.pack('>H', pool[i]).decode('cp932')
        except Exception:
            orig = '?'
        rep.write('%s -> %04X (orig %s)\n' % (c, pool[i], orig))
json.dump(slot, io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', 'w', encoding='utf-8'),
          ensure_ascii=False)
# 硬校验: 交付前必须过, 否则整批作废
import struct as _struct
_probs = []
for _simp, _code in slot.items():
    _c1, _c2 = _code >> 8, _code & 0xFF
    if _c1 < 0x88 or (0xA0 <= _c1 <= 0xDF):   # 单字节假名/非法区
        _probs.append((_simp, '%04X bad-first-byte' % _code))
    try:
        _ch = _struct.pack('>H', _code).decode('cp932')
        if len(_ch) != 1:
            _probs.append((_simp, '%04X not-single-char' % _code))
    except Exception:
        _probs.append((_simp, '%04X undecodable' % _code))
if _probs:
    print('VALIDATION FAILED: %d bad slots, e.g. %s' % (len(_probs), _probs[:5]), flush=True)
    rep.write('VALIDATION FAILED %s\n' % _probs[:20])
else:
    print('validation ok: all slots are 2-byte decodable', flush=True)
rep.write('assigned=%d\n' % len(slot))
rep.close()
print('assigned=%d' % len(slot), flush=True)
