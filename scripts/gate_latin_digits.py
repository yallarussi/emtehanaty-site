#!/usr/bin/env python3
"""بوابة الأرقام: صفر رقم لاتيني في النص المعروض.

الموقع كله أرقامه عربية، وكان فيه ٩٠ صفحة هيدرها لاتيني (والنص كمان). التحويل بقى في
`lib_render.to_arabic_digits` وبيتطبّق على الـdist — والبوابة دي بتمنع رجوعه.

الكلمة اللي فيها حرف لاتيني مستثناة: اسم ملف (`Assessments-1.pdf`) أو كود (`W6`) مش
عدّاد، وتحويله بيكدب على المصدر.

    python3 scripts/gate_latin_digits.py dist
"""
import glob
import os
import re
import sys

TAG = re.compile(r'<[^>]+>')
LATIN = re.compile(r'[A-Za-z]')


def visible(s):
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<style.*?</style>', ' ', s, flags=re.S | re.I)
    return TAG.sub(' ', s)


def main(root='dist'):
    pages = 0
    bad = []
    for p in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8', errors='replace').read()
        pages += 1
        hits = [w for w in re.findall(r'\S+', visible(s))
                if re.search(r'[0-9]', w) and not LATIN.search(w)]
        if hits:
            bad.append((os.path.relpath(p, root), hits[:3]))
    print('%s: صفحات %d · صفحات فيها أرقام لاتينية في النص %d'
          % ('FAIL' if bad else 'OK', pages, len(bad)))
    for rel, hits in bad[:10]:
        print('   ', rel, hits)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
