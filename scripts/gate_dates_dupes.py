#!/usr/bin/env python3
"""صفحة /dates/: قسم واحد من كل نوع، والعدّاد مطابق للـchips، وكل تاريخ مطابق ليوم أسبوعه.

العيب اللي البوابة دي بتمنعه اتحصل فعلًا: خطوة دمج كانت بتعمل insert-before بدل replace،
فالصفحة وصلت للايف بـ«باقي المحافظات» مرتين و«أسئلة متكررة» مرتين. الصفحة كانت شغالة
وشكلها سليم — التكرار بيبان في البحث وفي القارئ، مش في العين.

    python3 scripts/gate_dates_dupes.py dist
"""
import datetime
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
page = os.path.join(root, 'dates/index.html')
if not os.path.exists(page):
    print('FAIL: %s not found' % page)
    sys.exit(1)
s = open(page, encoding='utf-8').read()

AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
WD = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}
DATE_RE = re.compile(r'(السبت|الأحد|الاحد|الاثنين|الإثنين|الثلاثاء|الأربعاء|الاربعاء|الخميس|الجمعة)'
                     r'\s+(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})')

problems = []


def one(label, got, want):
    if got != want:
        problems.append('%s: %d (لازم %d)' % (label, got, want))


one('قسم «باقي المحافظات»', s.count('<h2>باقي المحافظات'), 1)
one('قسم «أسئلة متكررة»', s.count('<h2>أسئلة متكررة</h2>'), 1)

on = s.count('class="gov gov--on"')
wait = s.count('class="gov gov--wait"')
one('chips مفعّلة + منتظرة', on + wait, 27)

m = re.search(r'(\d+) معلنة من 27', s.translate(AR_DIGITS))
if not m:
    problems.append('العدّاد («N معلنة من 27») مش موجود')
else:
    one('العدّاد مقابل الـchips المفعّلة', int(m.group(1)), on)

bad_dates = []
for mm in DATE_RE.finditer(s):
    wd, d, mo, y = mm.group(1), int(mm.group(2)), MONTHS[mm.group(3)], int(mm.group(4))
    try:
        real = datetime.date(y, mo, d)
    except ValueError:
        bad_dates.append((mm.group(0), 'تاريخ غير موجود', ''))
        continue
    want = WD[real.weekday()]
    norm = {'الاحد': 'الأحد', 'الإثنين': 'الاثنين', 'الاربعاء': 'الأربعاء'}.get(wd, wd)
    if norm != want:
        bad_dates.append((mm.group(0), want, norm))

print('dates page: chips %d (on %d / wait %d) | «باقي المحافظات» %d | «أسئلة متكررة» %d | تواريخ %d'
      % (on + wait, on, wait, s.count('<h2>باقي المحافظات'),
         s.count('<h2>أسئلة متكررة</h2>'), len(DATE_RE.findall(s))))
if bad_dates:
    for txt, want, got in bad_dates[:10]:
        problems.append('تاريخ «%s»: المفروض %s — مكتوب %s' % (txt, want, got))
if problems:
    for p in problems:
        print('   ' + p)
    print('FAIL: /dates/ فيها تكرار أو عدّاد مش مطابق أو تاريخ غلط')
    sys.exit(1)
print('OK: قسم واحد من كل نوع، العدّاد مطابق، وكل تاريخ مطابق ليومه')
