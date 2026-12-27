#!/usr/bin/env python3
"""gate_gov_dups — مفيش صف مكرر جوه نفس جدول صفحة محافظة.

المكتب: صف واحد لكل (فئة + من + إلى)، وكل لينكات المصادر على الصف الواحد؛ وصفين
بتواريخ مختلفة لنفس الفئة = تعارض مصادر، مش تكرار، وبيفضل بعلامة.

القِيس هنا جوه الجدول الواحد، مش على الصفحة كلها: نفس المادة ونفس الوقت في جدول
صف تاني مش تكرار — دي حصة صف دراسي مختلف. القياس على مستوى الصفحة بيعدّها غلط
(قِسته: طلع ٢١ «مكرر» وهي مش مكررة).

    python3 scripts/gate_gov_dups.py dist
Exit 0 = نضيف. 1 = فيه صف مكرر.
"""
import os, re, sys
from collections import Counter

HDR = ('الفئة', 'اليوم والتاريخ', 'الصف', 'المادة', 'اليوم')


def cells(row):
    out = []
    for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S):
        out.append(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c)).strip())
    return out


def audit(root='dist'):
    bad = []
    base = os.path.join(root, 'dates/gov')
    if not os.path.isdir(base):
        return bad
    for slug in sorted(os.listdir(base)):
        p = os.path.join(base, slug, 'index.html')
        if not os.path.isfile(p):
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        for tbl in re.findall(r'<table[^>]*>(.*?)</table>', s, re.S):
            keys = []
            for r in re.findall(r'<tr>(.*?)</tr>', tbl, re.S):
                c = cells(r)
                if len(c) < 3 or c[0] in HDR:
                    continue
                keys.append(tuple(c))
            cc = Counter(keys)
            d = sum(v - 1 for v in cc.values() if v > 1)
            if d:
                bad.append((slug, d, [k for k, v in cc.items() if v > 1][0]))
    return bad


if __name__ == '__main__':
    _a = [a for a in sys.argv[1:] if not a.startswith('--')]
    _root = _a[0] if _a else 'dist'
    rows = audit(_root)
    if rows:
        for slug, d, k in rows[:20]:
            print('  FAIL %s — %d صف مكرر · مثال: %s' % (slug, d, ' | '.join(k)[:90]), file=sys.stderr)
        print('FAIL: صفوف مكررة في %d صفحة محافظة' % len(rows), file=sys.stderr)
        sys.exit(1)
    print('OK: مفيش صف مكرر في أي جدول محافظة')
