# -*- coding: utf-8 -*-
"""发布包终检: release/ 下两个文件的结构/哈希/内容自洽."""
import hashlib
import io
import json
import mmap
import os
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

REL = r'<PROJECT_ROOT>\release'
ORIG_AIN = r'<PROJECT_ROOT>\patch\original\Rance9.ain'
ORIG_FNL = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


rep = io.open(r'<PROJECT_ROOT>\work\dbg_releasechk.txt', 'w', encoding='utf-8')
man = json.load(open(os.path.join(REL, 'manifest.json'), encoding='utf-8'))

# --- ain ---
ain = os.path.join(REL, 'Rance9.ain')
oa = open(ORIG_AIN, 'rb').read()
ra = open(ain, 'rb').read()
rep.write('== Rance9.ain ==\n')
rep.write('size=%d  sha=%s\n' % (len(ra), sha(ain)))
rep.write('manifest_match=%s\n' % (sha(ain) == man['files']['Rance9.ain']['sha256']))
rep.write('head cur =%s\n' % ra[:16].hex())
rep.write('head orig=%s\n' % oa[:16].hex())
rep.write('prefix16_same=%s\n' % (ra[:8] == oa[:8]))
rep.write('@8 =%d (orig %d)\n' % (struct.unpack('<I', ra[8:12])[0], struct.unpack('<I', oa[8:12])[0]))
rep.write('@12=%d (orig %d, filelen-16)\n' % (struct.unpack('<I', ra[12:16])[0], struct.unpack('<I', oa[12:16])[0]))
body = zlib.decompress(ra[16:])
obody = zlib.decompress(oa[16:])
rep.write('decomp cur=%d orig=%d same=%s\n' % (len(body), len(obody), len(body) == len(obody)))
i = body.find(b'MSG1')
io_ = obody.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
rep.write('MSG1 offsets cur=%#x orig=%#x same=%s\n' % (i, io_, i == io_))
rep.write('MSG1 count cur=%d orig=%d\n' % (cnt, struct.unpack_from('<I', obody, io_ + 4)[0]))
# 段表
for tag in (b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME'):
    rep.write('  %s cur=%#x orig=%#x %s\n' % (tag.decode(), body.find(tag), obody.find(tag),
                                              'OK' if body.find(tag) == obody.find(tag) else 'DIFF'))

# --- fnl ---
fnl = os.path.join(REL, 'Rance9Font.fnl')
rep.write('\n== Rance9Font.fnl ==\n')
rep.write('size=%d sha=%s\n' % (os.path.getsize(fnl), sha(fnl)))
rep.write('manifest_match=%s\n' % (sha(fnl) == man['files']['Rance9Font.fnl']['sha256']))
fh = open(fnl, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
d = mm[:12]
rep.write('magic=%s\n' % d[:4])
fsize = struct.unpack_from('<I', d, 8)[0]
rep.write('header_filesize=%d actual=%d match=%s\n' % (fsize, os.path.getsize(fnl), fsize == os.path.getsize(fnl)))
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
nfaces = 0
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    nfaces += nf
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        pos += ng * 10
rep.write('fonts=%d faces=%d index_end=%#x\n' % (nr, nfaces, pos))
mm.close(); fh.close()
rep.close()
print('ok', flush=True)
