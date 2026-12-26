#!/usr/bin/env python3
"""مفيش صفحتين بنفس الـh1، ومفيش h1 فاضي.

العيب اتحقن في قالب واتنشر على ألف صفحة، فالفحص بالإيد مش كفاية — لازم يبقى مستحيل.

    python3 scripts/gate_h1_unique.py <site-dir>
"""
import collections
import glob
import os
import re
import sys


def main(root):
    pages = sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html')))
    seen = collections.defaultdict(list)
    empty = []
    for p in pages:
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        h = re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''
        slug = os.path.basename(os.path.dirname(p))
        if not h:
            empty.append(slug)
            continue
        seen[h].append(slug)
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    pages_in_dup = sum(len(v) for v in dup.values())
    if empty or dup:
        print('FAIL gate_h1_unique: %d صفحة بـh1 فاضي · %d مجموعة مكررة · %d صفحة جوه مجموعة'
              % (len(empty), len(dup), pages_in_dup))
        for k, v in list(dup.items())[:5]:
            print('  %d× «%s» — %s' % (len(v), k[:50], '، '.join(v[:3])))
        for s in empty[:5]:
            print('  h1 فاضي:', s)
        return 1
    print('OK: %d صفحة — كل h1 فريد ومش فاضي (%d قيمة مختلفة)' % (len(pages), len(seen)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
