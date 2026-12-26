#!/usr/bin/env python3
"""صفحات المواعيد لازم توصل للمكتبة: ١٢ لينك /g/ على كل صفحة، كلهم موجودين، ومفيش تكرار.

    python3 scripts/gate_dates_to_library.py <site-dir>
"""
import os
import re
import sys

GOVS = ['asyut', 'beheira', 'cairo', 'giza', 'minya', 'qena', 'sharqia']
PAGES = ['dates'] + ['dates/gov/%s' % g for g in GOVS]
NEED = 12


def main(root):
    bad, checked = [], 0
    for page in PAGES:
        p = os.path.join(root, page, 'index.html')
        if not os.path.exists(p):
            bad.append((page, 'الصفحة مش موجودة'))
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        hrefs = re.findall(r'href="(/g/[^"#?]*)"', s)
        checked += 1
        if len(hrefs) != len(set(hrefs)):
            dup = sorted({h for h in hrefs if hrefs.count(h) > 1})
            bad.append((page, 'لينك /g/ مكرر: %s' % '، '.join(dup[:3])))
        uniq = sorted(set(hrefs))
        if len(uniq) < NEED:
            bad.append((page, '%d لينك /g/ بس (المطلوب %d)' % (len(uniq), NEED)))
        for h in uniq:
            t = os.path.join(root, h.strip('/'), 'index.html')
            if not os.path.exists(t):
                bad.append((page, 'اللينك %s مش موجود في البناء' % h))
    if bad:
        print('FAIL gate_dates_to_library: %d مشكلة في %d صفحة' % (len(bad), checked))
        for page, why in bad[:12]:
            print('  %-22s %s' % (page, why))
        return 1
    print('OK: %d صفحة مواعيد، ١٢ لينك /g/ على كل واحدة، كلهم موجودين، وصفر تكرار' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
