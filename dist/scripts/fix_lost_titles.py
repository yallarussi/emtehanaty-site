#!/usr/bin/env python3
"""إرجاع المعلومة اللي ضاعت من العنوان في دفعة الـ٤٦.

المصدر عنوان الصفحة قبل الدفعة (git HEAD~1)، مش كتابة بالإيد: بنقرا اللي كان
موجود ونضيفه للعنوان الجديد في مكانه الصح.
"""
import os, re, subprocess, sys

from plan_titles import BRAND, components_of, field_of
from subject_canon import canon, contains

ORD = ('الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس')
LATIN = ('التاريخ المصري', 'الثقافة المالية')


def old_title(d, ref):
    p = 'w/%s/index.html' % d
    out = subprocess.run(['git', 'show', '%s:%s' % (ref, p)], capture_output=True, text=True).stdout
    m = re.search(r'<title>(.*?)</title>', out, re.S)
    return m.group(1) if m else None


def main(ref='HEAD~1', dry=False):
    changed = []
    for d in sorted(os.listdir('w')):
        p = 'w/%s/index.html' % d
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        field = field_of(s)
        if not t or not field:
            continue
        cur = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', t.group(1)).strip()
        old = old_title(d, ref)
        if not old:
            continue
        oldp = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', old).strip()
        add = []
        # مكوّنات مادة سلة ضاعت
        for w in components_of(oldp, field):
            if w not in cur:
                add.append(w)
        # رقم النموذج
        m = re.search(r'النموذج\s+الاسترشادي\s+(' + '|'.join(ORD) + r')', oldp)
        if m and m.group(1) not in cur:
            add.append(m.group(1))
        # الاسم الإنجليزي للمواد اللي اسمها الرسمي إنجليزي
        if any(f in field for f in LATIN):
            lm = re.search(r'\b([A-Z][A-Za-z]{3,})\b', oldp)
            if lm and lm.group(1) not in cur:
                add.append('(' + lm.group(1) + ')')
        if not add:
            continue
        parts = [x.strip() for x in cur.split('·')]
        parts = [parts[0]] + add + parts[1:]
        # الاسم الإنجليزي بيلزق في المادة، مش بيقف لوحده
        merged = []
        for x in parts:
            if x.startswith('(') and merged:
                merged[-1] = merged[-1] + ' ' + x
            else:
                merged.append(x)
        parts = merged
        new = ' · '.join(parts)
        s2 = s.replace('<title>%s</title>' % t.group(1), '<title>%s%s</title>' % (new, BRAND), 1)
        h = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s2, re.S)
        if h:
            s2 = s2[:h.start(2)] + new + s2[h.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        changed.append((d, cur, new))
    for d, c, n in changed:
        print('%s\n  - %s\n  + %s' % (d, c, n))
    print('%d title(s) got their lost information back%s' % (len(changed), ' (dry)' if dry else ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'HEAD~1', '--dry' in sys.argv)
