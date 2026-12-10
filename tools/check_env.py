# -*- coding: utf-8 -*-
"""接手环境检查：Python/依赖/字体/游戏文件/映射/成品哈希。

用法：
    python tools/check_env.py --game-dir "%USERPROFILE%\\Games\\SEEACG Rance09_Chs"
    python tools/check_env.py --project-root . --game-dir "..."
"""
import argparse
import hashlib
import os
import sys

EXPECTED = {
    'Rance9.ain': (4199458, '43344023fea690fbe033d3c0b50777de0c21faaf74f33cc1b14d1acd21d15b7d'),
    'Rance9.ex': (146439, '395f756d967f223f282f74dd77bd5b06ae4f4076c98de7b2214a5d3f07e3ff68'),
    'Rance9Font.fnl': (276996222, '318f67366e16dfaa6251bb2c2d13a622e635040816a5af3b9bdae6463090918a'),
}
ORIGINAL = {
    'Rance9.ain': 4171847,
    'Rance9.ex': 146436,
    'Rance9Font.fnl': 186700750,
}
ok = 0
warn = 0
bad = 0


def line(status, text):
    global ok, warn, bad
    print('[%s] %s' % (status, text))
    if status == 'OK':
        ok += 1
    elif status == 'WARN':
        warn += 1
    else:
        bad += 1


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project-root', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--game-dir', default='')
    args = ap.parse_args()
    root = os.path.abspath(args.project_root)

    line('OK' if sys.version_info >= (3, 10) else 'FAIL',
         'Python %s (need >=3.10)' % sys.version.split()[0])

    for mod, hint in [('opencc', 'pip install -r requirements.txt'),
                      ('PIL', 'pip install -r requirements.txt')]:
        try:
            __import__(mod)
            line('OK', 'import %s' % mod)
        except Exception as e:
            line('FAIL', 'import %s: %s (%s)' % (mod, e, hint))

    font = r'C:\Windows\Fonts\simhei.ttf'
    line('OK' if os.path.exists(font) else 'FAIL', 'SimHei: %s' % font)

    for rel in ['work/char_map_v3.json', 'work/simp_slot_map.json', 'work/dict_expand2.json',
                'work/used_chars.json', 'work/name_conv.json', 'work/ex27_paint.json']:
        p = os.path.join(root, rel)
        line('OK' if os.path.exists(p) else 'WARN', 'map: %s' % rel)

    if args.game_dir:
        for name, size in ORIGINAL.items():
            p = os.path.join(args.game_dir, name)
            if not os.path.exists(p):
                line('FAIL', 'game file missing: %s' % p)
            elif os.path.getsize(p) != size:
                line('WARN', 'game file size %d != expected %d: %s' % (os.path.getsize(p), size, p))
            else:
                line('OK', 'game file: %s' % name)
    else:
        line('WARN', '未提供 --game-dir，跳过游戏文件检查')

    for name, (size, want) in EXPECTED.items():
        p = os.path.join(root, 'patch', 'fixed', name)
        if not os.path.exists(p):
            line('WARN', '成品未就位（维护成品时再放）: patch/fixed/%s' % name)
            continue
        got = os.path.getsize(p)
        h = sha256(p)
        if got == size and h == want:
            line('OK', '成品哈希匹配: %s' % name)
        else:
            line('WARN', '成品哈希不匹配: %s (size %d, sha %s)' % (name, got, h[:16]))

    print('\nsummary: OK=%d WARN=%d FAIL=%d' % (ok, warn, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
