#!/usr/bin/env python3
"""مفيش PDF مقطوع يتنشر على الموقع.

الملف المقطوع بيفتح عند الطالب بلا نص، وهو أسوأ من «الملف مش متاح»: بيقول إنه شغال
وهو مش شغال. الحالة اللي حصلت: ١٨ ملف كلهم ١٠٤٨٥٧٦ بايت بالظبط — سيرفر الوزارة
بيقطع أي تحميل من غير متصفح عند ١ ميجابايت.

    python3 scripts/gate_pdf_complete.py dist
"""
import os
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
TRUNC = 1048576
bad = []
n = 0
for dp, dn, fn in os.walk(os.path.join(root, 'files')):
    for f in fn:
        if not f.lower().endswith('.pdf'):
            continue
        p = os.path.join(dp, f)
        n += 1
        size = os.path.getsize(p)
        with open(p, 'rb') as fh:
            head = fh.read(5)
            fh.seek(max(0, size - 2048))
            tail = fh.read()
        rel = '/' + os.path.relpath(p, root).replace(os.sep, '/')
        if head[:4] != b'%PDF':
            bad.append((rel, size, 'مش PDF من الأول'))
        elif size == TRUNC:
            bad.append((rel, size, 'مقطوع عند ١ ميجابايت بالظبط'))
        elif b'%%EOF' not in tail:
            bad.append((rel, size, 'مفيش %%EOF في الآخر'))

print('ملفات PDF في الشجرة: %d · مقطوعة: %d' % (n, len(bad)))
if bad:
    for rel, size, why in bad[:15]:
        print('  %-52s %8d  %s' % (rel, size, why))
    print('FAIL: فيه PDF مقطوع هيتنشر — الملف المقطوع بيوعد بحاجة مش موجودة')
    sys.exit(1)
print('OK: كل PDF في الشجرة كامل وله نهاية')
