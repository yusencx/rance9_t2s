# -*- coding: utf-8 -*-
"""Rance9.ain 只读解析 -> work/messages_decoded.json (brute-force CP932 抽串).

策略: 不逆向 FUNC/CODE 结构。ain 文件 16 字节头后是 zlib 流,
解压得 11MB 明文体, 其中剧本/函数名/系统串均为 SJIS 明文连续存放。
暴力扫描 SJIS 合法字节跑, CP932 解码, 过滤含 CJK 的串即得对话语料。
只读原文件, 永不回写。供 string_map 构建与覆盖率统计用。
"""
import json
import re
import struct
import zlib
from pathlib import Path

PROJ = Path(r'<PROJECT_ROOT>')
AIN = PROJ / 'run' / 'Rance9.ain'
OUT = PROJ / 'work' / 'messages_decoded.json'
BODY = PROJ / 'work' / 'ain_body.bin'

LEAD = set(list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)))
TRAIL_OK = set(list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)))
TRAIL_OK.discard(0x7F)


def sjis_runs(data: bytes):
    """Yield (offset, raw_bytes) of SJIS-plausible runs >= 4 bytes."""
    n = len(data)
    i = 0
    cur_start = -1
    cur = bytearray()
    for i in range(n):
        b = data[i]
        if cur_start < 0:
            if b in LEAD:
                if i + 1 < n and data[i + 1] in TRAIL_OK:
                    cur_start = i
                    cur = bytearray([b])
                # else: stray lead, skip
            elif 0x20 <= b < 0x7F or 0xA1 <= b <= 0xDF:
                cur_start = i
                cur = bytearray([b])
            # else skip
        else:
            # inside run: check if b continues a lead-trail pair or single
            prev = cur[-1]
            if prev in LEAD and b in TRAIL_OK and (len(cur) == 1 or True):
                # need to know if prev was already paired; track parity:
                # simplest: try to re-validate whole run incrementally below
                cur.append(b)
            elif b in LEAD:
                if i + 1 < n and data[i + 1] in TRAIL_OK:
                    cur.append(b)
                else:
                    # run ends
                    if len(cur) >= 4:
                        yield cur_start, bytes(cur)
                    cur_start = -1
                    cur = bytearray()
            elif 0x20 <= b < 0x7F or 0xA1 <= b <= 0xDF:
                cur.append(b)
            else:
                if len(cur) >= 4:
                    yield cur_start, bytes(cur)
                cur_start = -1
                cur = bytearray()
    if cur_start >= 0 and len(cur) >= 4:
        yield cur_start, bytes(cur)


def valid_sjis(raw: bytes) -> bool:
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if b in LEAD:
            if i + 1 >= n or raw[i + 1] not in TRAIL_OK:
                return False
            i += 2
        elif 0x20 <= b < 0x7F or 0xA1 <= b <= 0xDF:
            i += 1
        else:
            return False
    return True


def main():
    raw = AIN.read_bytes()
    assert raw[:3] == b'AI2', raw[:8]
    comp_size, dec_size = struct.unpack_from('<II', raw, 8)
    body = zlib.decompress(raw[16:])
    print(f'declared dec={dec_size} actual={len(body)}')
    BODY.write_bytes(body)
    print(f'decompressed {len(raw)} -> {len(body)}')

    seen = {}
    cjk_re = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3040-\u30ff]')
    total_runs = 0
    for off, chunk in sjis_runs(body):
        # split overly long runs at NUL/control
        total_runs += 1
        if len(chunk) > 512:
            continue
        if not valid_sjis(chunk):
            continue
        try:
            text = chunk.decode('cp932')
        except UnicodeDecodeError:
            continue
        text = text.strip('\x00 \t\r\n')
        if len(text) < 2:
            continue
        if not cjk_re.search(text):
            continue
        # 去掉纯半角/纯ascii
        if all(ord(c) < 128 for c in text):
            continue
        if text not in seen:
            seen[text] = off

    items = [{'id': i, 'offset': off, 'text_cp932': t}
             for i, (t, off) in enumerate(sorted(seen.items(), key=lambda kv: kv[1]))]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1),
                   encoding='utf-8')
    print(f'runs={total_runs} unique_cjk_strings={len(items)} -> {OUT}')
    for it in items[:15]:
        print(it['offset'], ascii(it['text_cp932'][:60]))


if __name__ == '__main__':
    main()
