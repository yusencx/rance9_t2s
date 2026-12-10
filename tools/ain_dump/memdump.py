# -*- coding: utf-8 -*-
"""Read-only memory scan of Rance9.exe: find opening line + extract SJIS corpus.

Game is showing opening line, so its SJIS bytes must be in readable memory.
No input control, no process modification - pure VirtualQueryEx/ReadProcessMemory.
"""
import ctypes
import json
import re
import sys
from ctypes import wintypes

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 0
assert PID, 'usage: memdump.py <pid>'

k32 = ctypes.WinDLL('kernel32', use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p),
                ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wintypes.DWORD),
                ('PartitionId', wintypes.WORD),
                ('RegionSize', ctypes.c_size_t),
                ('State', wintypes.DWORD),
                ('Protect', wintypes.DWORD),
                ('Type', wintypes.DWORD)]


MEM_COMMIT = 0x1000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100
READABLE = (0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80)  # R, RW, RX, ...

h = k32.OpenProcess(0x0400 | 0x0010, False, PID)
assert h, 'OpenProcess failed'
print('handle ok, pid =', PID)

targets = {}
for s in ['赫爾曼国境附近的小村庄', '赫爾曼革命', '開始游戲', '国境附近']:
    try:
        targets[s] = s.encode('cp932')
    except Exception as e:
        print('encode fail:', repr(s), e)
print('targets:', {k: v.hex(' ') for k, v in targets.items()})

LEAD = set(list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)))
TRAIL = set(list(range(0x40, 0x7D)) + list(range(0x80, 0xFD)))
TRAIL.discard(0x7F)
cjk = re.compile(r'[\u4e00-\u9fff]')

corpus = {}
hits = []
addr = 0
regions = 0
read_bytes = 0
buf = ctypes.create_string_buffer(1024 * 1024)


def scan_blob(blob, base):
    global corpus, hits
    for name, pat in targets.items():
        i = blob.find(pat)
        while i >= 0:
            lo = max(0, i - 120)
            seg = blob[lo:i + len(pat) + 120]
            try:
                txt = seg.decode('cp932', errors='replace')
            except Exception:
                txt = ''
            hits.append({'target': name, 'addr': hex(base + i),
                         'ctx': txt.replace('\x00', '<0>')[:260]})
            i = blob.find(pat, i + 1)
    # SJIS runs -> corpus
    n = len(blob)
    i = 0
    while i < n:
        b = blob[i]
        if b in LEAD and i + 1 < n and blob[i + 1] in TRAIL:
            j = i
            cur = bytearray()
            while j < n and len(cur) < 1200:
                c = blob[j]
                if c in LEAD and j + 1 < n and blob[j + 1] in TRAIL:
                    cur += bytes([c, blob[j + 1]])
                    j += 2
                elif 0x20 <= c < 0x7F or 0xA1 <= c <= 0xDF:
                    cur.append(c)
                    j += 1
                else:
                    break
            if len(cur) >= 8:
                try:
                    t = bytes(cur).decode('cp932')
                except Exception:
                    t = ''
                t = t.strip('\x00 \t')
                if len(t) >= 4 and len(cjk.findall(t)) >= 2:
                    e = corpus.get(t)
                    if e:
                        e[1] += 1
                    else:
                        corpus[t] = [hex(base + i), 1]
            i = j if j > i else i + 1
        else:
            i += 1


MAX = 0x80000000
while addr < MAX:
    mbi = MBI()
    r = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi),
                           ctypes.sizeof(mbi))
    if not r:
        break
    size = mbi.RegionSize
    if mbi.State == MEM_COMMIT and not (mbi.Protect & PAGE_GUARD) \
            and not (mbi.Protect & PAGE_NOACCESS) and (mbi.Protect & 0xFF) in (
                0x02, 0x04, 0x08, 0x10, 0x20, 0x40):
        off = 0
        while off < size:
            chunk = min(size - off, 1024 * 1024)
            got = wintypes.DWORD(0)
            ok = k32.ReadProcessMemory(h, ctypes.c_void_p(addr + off),
                                       buf, chunk, ctypes.byref(got))
            if not ok or not got.value:
                break
            scan_blob(buf.raw[:got.value], addr + off)
            read_bytes += got.value
            off += got.value
        regions += 1
    addr += size

print(f'regions={regions} read={read_bytes} hits={len(hits)} unique={len(corpus)}')
with open(r'<PROJECT_ROOT>\work\mem_hits.txt', 'w', encoding='utf-8') as f:
    for x in hits[:50]:
        f.write(f"{x['addr']} [{x['target']}] {x['ctx']}\n")
items = sorted(corpus.items(), key=lambda kv: -kv[1][1])
with open(r'<PROJECT_ROOT>\work\mem_corpus.json', 'w', encoding='utf-8') as f:
    json.dump([{'text': t, 'addr': a, 'count': c} for t, (a, c) in items],
              f, ensure_ascii=False, indent=1)
print('top 30:')
for t, (a, c) in items[:30]:
    print(f'  x{c} {a} {ascii(t[:120])}')
k32.CloseHandle(h)
