#!/usr/bin/env python3
"""الوعد لازم يتحقق: «لينك الأصل موجود تحت» معناها لينك حقيقي، والزرار يقول مكانه الصح.

العيب اللي البوابة دي بتمنعه: ٢٨٧ صفحة بتوعد الزائر إن لينك الوزارة «تحت في سطر المصدر»
وسطر المصدر نص من غير لينك، والزرار مكتوب عليه «افتح الملف عند الوزارة» وهو بيفتح نسختنا.

    python3 scripts/gate_source_link.py dist
"""
import glob
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
PROMISE = 'لينك الأصل موجود تحت'
SRC_ROW = re.compile(r'<tr><th>المصدر</th><td>(.*?)</td></tr>', re.S)
BTN = re.compile(r'<a[^>]*href="([^"]+)"[^>]*>([^<]*)</a>')
bad = []
pages = promises = 0
for f in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
    s = open(f, encoding='utf-8').read()
    pages += 1
    rel = '/' + os.path.relpath(f, root).replace(os.sep, '/').replace('/index.html', '/')
    if PROMISE in s:
        promises += 1
        m = SRC_ROW.search(s)
        if not m or not re.search(r'<a[^>]+href="https://moe\.gov\.eg/', m.group(1)):
            bad.append((rel, 'وعد بلينك الأصل ومفيش لينك moe.gov.eg في سطر المصدر'))
    for href, label in BTN.findall(s):
        if 'عند الوزارة' in label and not re.search(r'moe\.gov\.eg|elearnningcontent\.blob\.core\.windows\.net|egyptianbaccalaureate\.blob\.core\.windows\.net', href):
            bad.append((rel, 'زرار «%s» بيروح لـ%s' % (label.strip()[:30], href[:50])))
print('صفحات: %d · فيهم وعد بلينك الأصل: %d · مخالفات: %d' % (pages, promises, len(bad)))
if bad:
    for rel, why in bad[:12]:
        print('  %-34s %s' % (rel, why))
    print('FAIL: وعد بلينك مش منفذ، أو زرار بيقول مكان مش مكانه')
    sys.exit(1)
print('OK: كل وعد بلينك أصله منفذ، وكل زرار «عند الوزارة» بيروح للوزارة')
