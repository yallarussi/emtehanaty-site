#!/usr/bin/env python3
"""يخلّي `?v=` على style.css هاش الملف نفسه، مش رقم مكتوب بالإيد.

الصفحة بتحمّل /assets/style.css?v=…. لو الملف اتغيّر والـv ما اتغيّرش، اللي زار الموقع
قبل كده بيشوف الـCSS القديم من الكاش: الإصلاح يبان عندنا صح وعند الزائر مكسور.
الرقم كان مكتوب بالإيد على ٢٧٥٧ صفحة، وده بيتنسي. بيتولّد هنا من هاش الملف،
وgate_asset_version.py بيفشل النشر لو الصفحات ما اتزامنتش مع الملف.

    python3 scripts/bump_asset_version.py dist
"""
import glob
import hashlib
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
css = os.path.join(root, 'assets', 'style.css')
if not os.path.exists(css):
    print('FAIL: %s not found' % css)
    sys.exit(1)
ver = hashlib.sha256(open(css, 'rb').read()).hexdigest()[:8]
pat = re.compile(r'style\.css\?v=[0-9a-f]+')
changed = 0
pages = 0
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    pages += 1
    s = open(f, encoding='utf-8', errors='replace').read()
    s2 = pat.sub('style.css?v=' + ver, s)
    if s2 != s:
        open(f, 'w', encoding='utf-8').write(s2)
        changed += 1
print('style.css sha256 %s | pages scanned: %d | pages updated: %d' % (ver, pages, changed))
