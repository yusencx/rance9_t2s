# -*- coding: utf-8 -*-
"""把仓库里的脱敏占位符替换成本机路径。

脚本里的占位符：
    <PROJECT_ROOT>  工程根目录
    <GAME_DIR>      游戏安装目录
    <HOME>          用户目录
    <CODE_ROOT>     其他参考项目根目录
    <TOOLS>         本机工具目录
    <GAME_ROOT>     游戏根目录

建议在自己的 clone 上执行一次：
    python tools/materialize_paths.py --project-root %USERPROFILE%\\rance9_t2s \\
        --game-dir "%USERPROFILE%\\Games\\SEEACG Rance09_Chs" --in-place

默认只处理 .py 文件；不加 --in-place 时写到 --out（默认 local/）。
"""
import argparse
import os
import shutil
import sys

PLACEHOLDERS = ('<PROJECT_ROOT>', '<GAME_DIR>', '<HOME>', '<CODE_ROOT>', '<TOOLS>', '<GAME_ROOT>')


def norm_path(s):
    if not s:
        return s
    s = os.path.abspath(s)
    return s.rstrip('\\/')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project-root', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--game-dir', default='')
    ap.add_argument('--home', default=os.path.expanduser('~'))
    ap.add_argument('--code-root', default='')
    ap.add_argument('--tools-root', default=os.path.join(os.path.expanduser('~'), 'software'))
    ap.add_argument('--out', default='local')
    ap.add_argument('--in-place', action='store_true')
    args = ap.parse_args()

    root = norm_path(args.project_root)
    game = norm_path(args.game_dir)
    home = norm_path(args.home)
    code_root = norm_path(args.code_root) if args.code_root else norm_path(os.path.dirname(root))
    game_root = norm_path(os.path.dirname(game)) if game else '<GAME_ROOT>'
    repl = {
        '<PROJECT_ROOT>': root,
        '<GAME_DIR>': game,
        '<HOME>': home,
        '<CODE_ROOT>': code_root,
        '<TOOLS>': norm_path(args.tools_root),
        '<GAME_ROOT>': game_root,
    }
    missing = [k for k, v in repl.items() if not v or v == k]
    if missing:
        print('未提供的占位符将保持原样:', ', '.join(missing))

    files = []
    for sub in ('tools', 'work'):
        base = os.path.join(root, sub)
        for dp, dn, fn in os.walk(base):
            for f in fn:
                if f.endswith('.py'):
                    files.append(os.path.join(dp, f))
    files = sorted(set(files))
    out_root = root if args.in_place else os.path.join(root, args.out)
    n_files = n_repl = 0
    for src in files:
        rel = os.path.relpath(src, root)
        dst = src if args.in_place else os.path.join(out_root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        text = open(src, encoding='utf-8', errors='replace').read()
        new = text
        for k, v in repl.items():
            if v and v != k:
                n_repl += new.count(k)
                new = new.replace(k, v)
        if new != text:
            n_files += 1
        if not args.in_place:
            shutil.copy2(src, dst)
        open(dst, 'w', encoding='utf-8', newline='\n').write(new)
    print('materialized: %d files, %d placeholder replacements -> %s' %
          (n_files, n_repl, out_root))
    if not args.in_place:
        print('可把 local/ 作为工作副本；或在 clone 上用 --in-place 直接改写。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
