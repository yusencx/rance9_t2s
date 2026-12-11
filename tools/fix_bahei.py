# -*- coding: utf-8 -*-
"""语气词修复（2026-12-11）：
  - 句末/标点前的「巴」->「吧」（排除 鸡巴/泥巴/嘴巴/尾巴/下巴/阿米巴、人名口吃 巴，巴顿）
  - 「黑」->「嘿」：耶黑黑、黑ーーー、黑休黑休（只改这些语气词场景）
  - 新增「嘿」替位码 0xEA7C（当前文本层零占用；字库另行补画）

用法：
    python tools/fix_bahei.py            # 干跑，只统计
    python tools/fix_bahei.py --apply    # 写回 patch/fixed/Rance9.ain + 更新 slot map
"""
import argparse
import hashlib
import io
import json
import os
import re
import struct
import zlib

R = r'<PROJECT_ROOT>'
W = R + r'\work'
AIN = R + r'\patch\fixed\Rance9.ain'
AIN_BAK = W + r'\Rance9.ain.prev_bahei'
SLOT = W + r'\simp_slot_map.json'
CMAP = W + r'\char_map_v3.json'
EXPECT_SHA = '43344023FEA690FBE033D3C0B50777DE0C21FAAF74F33CC1B14D1ACD21D15B7D'
HEI_CODE = 0xEA7C
EXPECT_BA = 298
EXPECT_HEI = 12

END = set('。！？!?…」』”’）)】]～~ \u3000，,：；:;')
WHITELIST = {'鸡巴', '鶏巴', '泥巴', '嘴巴', '尾巴', '下巴', '淋巴', '盐巴', '锅巴',
             '结巴', '哑巴', '干巴', '伦巴', '桑巴', '森巴', '康巴', '门巴',
             '古巴', '巴巴', '米巴'}


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest().upper()


def pairs_of(d):
    """原始解密字节 -> [(char, original_bytes)]，保留原码，避免重编码漂移。"""
    out = []
    j = 0
    while j < len(d):
        b0 = d[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(d):
            try:
                ch = d[j:j + 2].decode('cp932')
            except Exception:
                ch = None
            if ch is not None and len(ch) == 1:
                out.append((ch, d[j:j + 2]))
                j += 2
                continue
        out.append((chr(b0), d[j:j + 1]))
        j += 1
    return out


def display_text(pairs, code2char, cmap):
    out = []
    for ch, _ in pairs:
        try:
            code = struct.unpack('>H', ch.encode('cp932'))[0]
        except Exception:
            out.append(ch)
            continue
        out.append(code2char.get(code, cmap.get(ch, ch)))
    return ''.join(out)


def ba_fix_indices(t):
    handled = set()
    for m in re.finditer('看巴看巴', t):
        handled.add(m.start() + 1)
        handled.add(m.start() + 3)
    fix = set()
    for i, ch in enumerate(t):
        if ch != '巴':
            continue
        nxt = t[i + 1] if i + 1 < len(t) else ''
        # 句中「吧」：没事吧你 / 怎样吧你（语料里无「鸡巴你」）
        if nxt == '你':
            if t[max(0, i - 1):i + 1] not in WHITELIST:
                fix.add(i)
            continue
        if not (nxt == '' or nxt in END):
            continue
        # 人名/地名口吃：巴，巴顿 / 巴，巴修 / 巴，巴……
        if t[i:i + 3] in ('巴，巴', '巴、巴') or t[max(0, i - 2):i + 1] in ('巴，巴', '巴、巴'):
            continue
        prev2 = t[max(0, i - 1):i + 1]
        if prev2 in WHITELIST:
            if prev2 == '下巴' and t[max(0, i - 2):i + 1] in ('一下巴', '部下巴'):
                fix.add(i)
            continue
        fix.add(i)
    fix |= handled
    return fix


def hei_fix_indices(t):
    handled = set()
    # 文本层可能是「黑」或日文新字体「黒」，两种都认
    for m in re.finditer('耶[黑黒][黑黒]', t):
        handled.add(m.start() + 1)
        handled.add(m.start() + 2)
    fix = set(handled)
    for i, ch in enumerate(t):
        if ch not in ('黑', '黒'):
            continue
        nxt = t[i + 1] if i + 1 < len(t) else ''
        if nxt in ('ー', '休'):
            fix.add(i)
    return fix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    cur = sha(AIN)
    if cur != EXPECT_SHA:
        print('ABORT: ain sha 不符\n  expect %s\n  actual %s' % (EXPECT_SHA, cur))
        return 1

    slot = json.load(io.open(SLOT, encoding='utf-8'))
    cmap = json.load(io.open(CMAP, encoding='utf-8'))
    code2char = {code: ch for ch, code in slot.items()}
    if '吧' not in slot:
        print('ABORT: slot map 里没有 吧')
        return 1
    ba_code = slot['吧']
    if '嘿' in slot and slot['嘿'] != HEI_CODE:
        print('ABORT: 嘿 已有不同槽位 %04X' % slot['嘿'])
        return 1

    raw = open(AIN, 'rb').read()
    body = bytearray(zlib.decompress(raw[16:]))
    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    ba_n = hei_n = 0
    changed = 0
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]
        p += 4
        data = bytes(body[p:p + ln])
        p += ln
        if ln == 0:
            continue
        d = dec(data)
        pairs = pairs_of(d)
        td = display_text(pairs, code2char, cmap)
        bfix = ba_fix_indices(td)
        hfix = hei_fix_indices(td)
        if not bfix and not hfix:
            continue
        out = bytearray()
        for k, (ch, orig) in enumerate(pairs):
            if k in bfix:
                out += struct.pack('>H', ba_code)
            elif k in hfix:
                out += struct.pack('>H', HEI_CODE)
            else:
                out += orig
        assert len(out) == ln
        body[p - ln:p] = enc(bytes(out))
        ba_n += len(bfix)
        hei_n += len(hfix)
        changed += 1

    print('MSG1 entries changed=%d  ba->吧=%d  hei->嘿=%d' % (changed, ba_n, hei_n))
    if ba_n != EXPECT_BA or hei_n != EXPECT_HEI:
        print('ABORT: 计数不符 (expect %d/%d)' % (EXPECT_BA, EXPECT_HEI))
        return 1
    if not args.apply:
        print('dry-run ok; 未写文件')
        return 0

    comp = zlib.compress(bytes(body), 9)
    newf = bytearray(raw[:16])
    newf[8:12] = struct.pack('<I', len(body))
    newf += comp
    newf[12:16] = struct.pack('<I', len(newf) - 16)

    if not os.path.exists(AIN_BAK):
        open(AIN_BAK, 'wb').write(raw)
    open(AIN, 'wb').write(bytes(newf))

    if '嘿' not in slot:
        if not os.path.exists(SLOT + '.prev_bahei'):
            open(SLOT + '.prev_bahei', 'w', encoding='utf-8').write(
                io.open(SLOT, encoding='utf-8').read())
        slot['嘿'] = HEI_CODE
        json.dump(slot, io.open(SLOT, 'w', encoding='utf-8'), ensure_ascii=False)
        print('slot map: 嘿 -> %04X' % HEI_CODE)
    cm = json.load(io.open(CMAP, encoding='utf-8'))
    if '嘿' not in cm:
        if not os.path.exists(CMAP + '.prev_bahei'):
            open(CMAP + '.prev_bahei', 'w', encoding='utf-8').write(
                io.open(CMAP, encoding='utf-8').read())
        cm['嘿'] = '嘿'
        json.dump(cm, io.open(CMAP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('char_map: 嘿 -> 嘿')

    print('wrote %s  size %d -> %d  sha %s' % (AIN, len(raw), len(newf), sha(AIN)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
