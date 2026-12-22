#!/usr/bin/env python3
"""`og:description` و`twitter:description` بيتولّدوا من نفس وصف الصفحة.

الوصف اللي جوجل بيعرضه في نتيجة البحث هو `og:description`/`description`، ولما
الخانة والعنوان يتغيّروا والنوع في الوصف يتصلّح في `description` بس، الوصف
اللي الزائر بيقراه في جوجل بيفضل بيقول النوع القديم. الصفحة بتبقى متناقضة في
المكان الوحيد اللي بيحدد إذا حد يدخل ولا لأ.

    python3 scripts/sync_desc_meta.py dist
"""
import os, re, sys


def main(root):
    changed = 0
    for dp, dn, fn in os.walk(os.path.join(root, 'w')):
        if 'index.html' not in fn:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8', errors='replace').read()
        md = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not md:
            continue
        desc = md.group(1)
        o = s
        s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                   lambda m: m.group(1) + desc + m.group(2), s, count=1)
        s = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',
                   lambda m: m.group(1) + desc + m.group(2), s, count=1)
        if s != o:
            open(p, 'w', encoding='utf-8').write(s)
            changed += 1
    print('صفحات اتزامن وصفها: %d' % changed)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'dist')
