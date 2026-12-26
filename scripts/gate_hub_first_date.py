#!/usr/bin/env python3
"""أول تاريخ في /dates/ لكل محافظة = أول تاريخ على صفحة المحافظة نفسها.

صفحتين على نفس الموقع بيدّوا الطالب تاريخين مختلفين = الطالب مش عنده طريقة يعرف
يصدّق مين. التاريخين بيتقروا من الـattributes مش من النثر.

    python3 scripts/gate_hub_first_date.py dist
"""
import glob, os, re, sys


def main(root):
    hub = open(os.path.join(root, 'dates', 'index.html'), encoding='utf-8', errors='replace').read()
    idx = [(m.start(), m.group(1)) for m in re.finditer(r'<h2 id="([a-z]+)"', hub)]
    sec = {}
    for i, (pos, slug) in enumerate(idx):
        end = idx[i + 1][0] if i + 1 < len(idx) else len(hub)
        m = re.search(r'data-lead-date="([^"]*)"', hub[pos:end])
        sec[slug] = m.group(1) if m else None
    bad = []
    checked = 0
    for p in sorted(glob.glob(os.path.join(root, 'dates', 'gov', '*', 'index.html'))):
        slug = os.path.basename(os.path.dirname(p))
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'data-lead-date="([^"]*)"', s)
        if not m:
            bad.append((slug, 'الصفحة نفسها مفيهاش data-lead-date'))
            continue
        if slug not in sec:
            bad.append((slug, 'مفيش قسم للمحافظة في /dates/'))
            continue
        if sec[slug] is None:
            bad.append((slug, 'القسم في /dates/ مفيهوش data-lead-date'))
            continue
        checked += 1
        if sec[slug] != m.group(1):
            bad.append((slug, '/dates/ بيقول %s والصفحة بتقول %s' % (sec[slug], m.group(1))))
    if bad:
        print('FAIL gate_hub_first_date: %d مشكلة' % len(bad))
        for sl, why in bad[:10]:
            print('  ', sl, '—', why)
        return 1
    print('OK: %d محافظة — أول تاريخ في /dates/ هو نفسه أول تاريخ على صفحتها' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
