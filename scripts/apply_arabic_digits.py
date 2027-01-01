#!/usr/bin/env python3
"""أرقام عربية في النص المعروض على كل صفحات الـdist — من دالة واحدة.

بيتطبّق على الـdist بعد البناء (زي bump_asset_version وad-slot): النص اللي الزائر
بيقراه بس. الـURL والـslug وملفات البيانات واسم الملف عند المصدر بتفضل زي ما هي.

    python3 scripts/apply_arabic_digits.py dist [--check]
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_render


def main(argv):
    root = argv[0] if argv else 'dist'
    check = '--check' in argv
    pages = changed = 0
    for p in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8', errors='replace').read()
        new = lib_render.arabic_html(s)
        pages += 1
        if new != s:
            changed += 1
            if not check:
                open(p, 'w', encoding='utf-8').write(new)
    print('صفحات: %d · اتغيّر فيها أرقام: %d%s' % (pages, changed, ' (check)' if check else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
