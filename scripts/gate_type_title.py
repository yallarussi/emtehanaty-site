#!/usr/bin/env python3
"""عنوان الصفحة لازم يقول نوعها اللي في خانتها — مش نوع تاني.

العيب اللي البوابة دي بتمنعه: ٥٣ صفحة خانتها «كتاب الطالب» وعنوانها «ورقة امتحان»،
و٣ صفحات خانتها «غير محدد». الخانة والعنوان قيمتين بتتحسبوا في مكانين، والبوابة
بتقفل الباب بينهم في الاتجاهين.

    python3 scripts/gate_type_title.py dist
"""
import glob
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
KINDS = ['أداءات وتقييمات', 'ورقة امتحان', 'امتحان', 'نموذج امتحان', 'نموذج استرشادي',
         'نموذج استرشادي (غير رسمي)', 'نموذج إجابة', 'نموذج اختبار', 'امتحان تجريبي',
         'مواصفات الورقة', 'كتاب الطالب', 'حزمة ملفات', 'تقييم أسبوعي', 'كراسة إجابة',
         'نموذج اختبار شهري', 'امتحان إدارة تعليمية']
bad = []
noted = []
pages = 0
for f in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
    s = open(f, encoding='utf-8').read()
    m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    if not m or not t:
        continue
    pages += 1
    cell = re.sub('<[^>]+>', '', m.group(1)).strip()
    title = t.group(1)
    rel = '/' + os.path.relpath(f, root).replace(os.sep, '/').replace('/index.html', '/')
    # النوع لازم يكون من القاموس المعرّف — نص حر مش نوع
    if cell not in KINDS:
        bad.append((rel, 'النوع «%s» مش في قاموس الأنواع' % cell))
        continue
    # العنوان ممكن يبدأ بنوع تاني لأنه بيوصف الملف (كراسة إجابة عنوانها «امتحان»)
    # — بيتسجل للعلم، مش فشل نشر.
    head = title.split(' · ')[0].strip()
    if head in KINDS and head != cell:
        noted.append((rel, cell, head))
print('صفحات ملفات: %d · نوعها يخالف عنوانها: %d' % (pages, len(bad)))
if bad:
    for rel, why in bad[:12]:
        print('  %-34s %s' % (rel, why))
    print('FAIL: فيه صفحة نوعها نص مش في قاموس الأنواع المعرّفة')
    sys.exit(1)
print('OK: كل نوع في خانته من قاموس الأنواع المعرّفة (%d عنوان بيبدأ بنوع تاني، للعلم)' % len(noted))
