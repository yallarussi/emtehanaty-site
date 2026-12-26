#!/usr/bin/env python3
"""add_dates_links — كل صفحة مادة تحت /g/<صف>/<مادة>/ بتوصل لصفحة مواعيد صفها.

الزائر اللي فاتح صفحة مادة عايز يعرف امتحانه إمتى؛ واللينك ده اللي بيوصّل صفحة المواعيد
للصفحات اللي بتترتب فعلًا. صفحات /w/ عندها اللينك أصلًا في بلوك التنقل — السكربت بيقيس
ده وبيسيبه، وبيضيف بس على صفحات /g/ اللي ناقصاها.

    python3 scripts/add_dates_links.py            # تقرير
    python3 scripts/add_dates_links.py --apply
"""
import os, re, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = args[0] if args else '.'
apply = '--apply' in sys.argv
SLUGS = ['p1-p3', 'p4', 'g5p-g6p', 'g1p', 'g2p', 'g3p', 'g1s', 'g2s']
NAME = {'p1-p3': 'الأول والتاني والتالت الابتدائي', 'p4': 'الرابع الابتدائي',
        'g5p-g6p': 'الخامس والسادس الابتدائي', 'g1p': 'الأول الإعدادي', 'g2p': 'الثاني الإعدادي',
        'g3p': 'الثالث الإعدادي', 'g1s': 'الأول الثانوي', 'g2s': 'الثاني الثانوي'}
MARK = '<!-- dates-link -->'

def block(slug):
    return ('%s<p class="dates-link" style="margin:.4rem 0 1rem">'
            '<a href="/dates/%s/"><b>امتحانات الترم الأول 2027 لصفك — المواعيد والجداول</b></a>'
            '<span class="muted" style="font-size:13px"> — جدول %s في كل محافظة.</span></p>'
            % (MARK, slug, NAME[slug]))

# اسم صفحة المواعيد مش دايمًا اسم دليل /g/: الابتدائي متقسّم p1/p2/p3 وg5p/g6p
DIRS = {'p1-p3': ['p1', 'p2', 'p3'], 'g5p-g6p': ['g5p', 'g6p']}

added = skipped = 0
for grade in SLUGS:
  for gdir in DIRS.get(grade, [grade]):
    d = os.path.join(ROOT, 'g', gdir)
    if not os.path.isdir(d):
        continue
    for sub in sorted(os.listdir(d)):
        p = os.path.join(d, sub, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        if '/dates/%s/' % grade in s:
            skipped += 1
            continue
        m = re.search(r'<main[^>]*>', s)
        if not m:
            print('NO MAIN', p)
            continue
        s = s[:m.end()] + '\n' + block(grade) + s[m.end():]
        added += 1
        if apply:
            open(p, 'w', encoding='utf-8').write(s)
print('صفحات /g/ اتضاف ليها اللينك: %d · كانت فيها: %d · %s' % (added, skipped, 'اتكتب' if apply else 'تقرير فقط'))
