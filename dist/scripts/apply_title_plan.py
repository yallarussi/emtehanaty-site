#!/usr/bin/env python3
"""تنفيذ خطة العناوين: العنوان و H1 بياخدوا نفس النص، والمادة من الحقل.

    python3 scripts/apply_title_plan.py [--dry]

بيشتغل على نفس منطق plan_titles.py — مفيش عنوان بيتكتب بالإيد.
"""
import os, re, sys

from plan_titles import BRAND, field_of, plan_rows


def main(dry):
    hold = set()
    if os.path.exists('scripts/title-hold.txt'):
        hold = {l.strip() for l in open('scripts/title-hold.txt', encoding='utf-8') if l.strip()}
    changed = 0
    for row in plan_rows('.'):
        d = row['dir']
        if d in hold:
            continue
        p = os.path.join('w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        if not t:
            continue
        old = t.group(1)
        new = ' · '.join([x for x in row['parts'] if x and x.strip()])
        s2 = s.replace('<title>%s</title>' % old, '<title>%s</title>' % (new + BRAND), 1)
        h = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s2, re.S)
        if h:
            s2 = s2[:h.start(2)] + new + s2[h.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        changed += 1
    print('titles rewritten: %d%s' % (changed, ' (dry)' if dry else ''))


if __name__ == '__main__':
    main('--dry' in sys.argv)
