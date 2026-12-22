#!/usr/bin/env python3
"""`og:description` لازم يقول نفس نوع الصفحة، وميتعارضش مع `description`.

    python3 scripts/gate_desc_meta_sync.py <site-dir>
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_kind_vocab import TOKENS

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'dist'


def main():
    bad = []
    for dp, dn, fn in os.walk(os.path.join(ROOT, 'w')):
        if 'index.html' not in fn:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8', errors='replace').read()
        md = re.search(r'<meta name="description" content="([^"]*)"', s)
        og = re.search(r'<meta property="og:description" content="([^"]*)"', s)
        km = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        if not (md and og and km):
            continue
        kind = re.sub('<[^>]+>', '', km.group(1)).strip()
        desc, ogd = md.group(1), og.group(1)
        if desc != ogd:
            bad.append((os.path.relpath(p, ROOT), 'og != description'))
            continue
        # الوصف بيبدأ بنوع الصفحة نفسه. المقارنة على النوع كامل، مش أول كلمة:
        # «ورقة امتحان» و«ورقة إجابة» بيبدأوا بـ«ورقة»، فمقارنة الكلمة الأولى
        # كانت بتعدّي نوع غلط. الاستثناء الوحيد: «غير محدد» — نوعها إن مفيش نوع،
        # فالوصف بيدخل على المادة مباشرة.
        head = ogd.strip()
        if kind == 'غير محدد':
            if any(head.startswith(t) for t in TOKENS if t != kind):
                bad.append((os.path.relpath(p, ROOT), 'الخانة «غير محدد» والوصف بيقول نوع'))
            continue
        if not kind.startswith('صفحة') and not head.startswith(kind):
            bad.append((os.path.relpath(p, ROOT), 'الوصف مش بيبدأ بنوع الخانة (%s): %s' % (kind, head[:32])))
    if bad:
        print('FAIL: %d صفحة وصفها الاجتماعي مختلف عن الصفحة' % len(bad))
        for p, why in bad[:10]:
            print('  %-45s %s' % (p, why))
        return 1
    print('OK: og:description = description، ومفيهوش نوع مخالف للخانة')
    return 0


if __name__ == '__main__':
    sys.exit(main())
