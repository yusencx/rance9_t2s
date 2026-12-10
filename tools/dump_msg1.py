# -*- coding: utf-8 -*-
"""导出 Rance9.ain 的 MSG1 文本。

MSG1 条目格式：u32 len + bytes；解密算法（官方）：
    data[i] = (data[i] - i - 0x60) & 0xFF
再按 CP932 解码。

用法：
    python tools/dump_msg1.py patch/original/Rance9.ain --out work/msg1_original.jsonl
    python tools/dump_msg1.py patch/fixed/Rance9.ain --display --out work/msg1_final.jsonl

--display 会叠加 work/simp_slot_map.json 与 work/char_map_v3.json，
把替位码还原成玩家看到的字；不传则输出 CP932 原始解码文本。
"""
import argparse
import json
import os
import struct
import sys
import zlib


def decrypt(b):
    return bytes((x - i - 0x60) & 0xFF for i, x in enumerate(b))


def load_display_maps(project_root):
    slot_path = os.path.join(project_root, 'work', 'simp_slot_map.json')
    cmap_path = os.path.join(project_root, 'work', 'char_map_v3.json')
    slot = {}
    cmap = {}
    if os.path.exists(slot_path):
        with open(slot_path, encoding='utf-8') as f:
            slot = json.load(f)
    if os.path.exists(cmap_path):
        with open(cmap_path, encoding='utf-8') as f:
            cmap = json.load(f)
    code2char = {code: ch for ch, code in slot.items()}
    return code2char, cmap


def display_text(raw_cp932, code2char, cmap):
    out = []
    for ch in raw_cp932:
        try:
            code = struct.unpack('>H', ch.encode('cp932'))[0]
        except UnicodeEncodeError:
            out.append(ch)
            continue
        out.append(code2char.get(code, cmap.get(ch, ch)))
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser(description='Dump MSG1 from Rance9.ain')
    ap.add_argument('ain', help='Rance9.ain 路径')
    ap.add_argument('--out', help='输出 JSONL；不填则写 stdout')
    ap.add_argument('--display', action='store_true',
                    help='叠加替位槽/显示映射，输出玩家看到的文本')
    ap.add_argument('--limit', type=int, default=0, help='只导出前 N 条（0=全部）')
    args = ap.parse_args()

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code2char, cmap = load_display_maps(project_root) if args.display else ({}, {})

    with open(args.ain, 'rb') as f:
        raw = f.read()
    if len(raw) < 16 or raw[:3] != b'AI2':
        print('不是 AI2 格式的 ain:', args.ain, file=sys.stderr)
        return 2
    body = zlib.decompress(raw[16:])
    pos = body.find(b'MSG1')
    if pos < 0:
        print('找不到 MSG1 段', file=sys.stderr)
        return 2
    count = struct.unpack_from('<I', body, pos + 4)[0]
    p = pos + 8
    out = open(args.out, 'w', encoding='utf-8', newline='\n') if args.out else sys.stdout
    n = 0
    for idx in range(count):
        ln = struct.unpack_from('<I', body, p)[0]
        p += 4
        data = bytes(body[p:p + ln])
        p += ln
        try:
            text = decrypt(data).decode('cp932')
        except UnicodeDecodeError:
            text = decrypt(data).decode('cp932', errors='replace')
        row = {'id': idx, 'len': ln, 'text': text}
        if args.display:
            row['display'] = display_text(text, code2char, cmap)
        out.write(json.dumps(row, ensure_ascii=False) + '\n')
        n += 1
        if args.limit and n >= args.limit:
            break
    if out is not sys.stdout:
        out.close()
    print('MSG1 entries: %d (written %d) -> %s' % (count, n, args.out or 'stdout'),
          file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
