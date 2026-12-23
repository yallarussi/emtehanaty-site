#!/usr/bin/env python3
"""كل صفحة بتحمّل الـstyle.css بهاش الملف الحالي، مش بهاش قديم.

    python3 scripts/gate_asset_version.py dist
"""
import glob
import hashlib
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
css = os.path.join(root, 'assets', 'style.css')
ver = hashlib.sha256(open(css, 'rb').read()).hexdigest()[:8]
bad = []
pages = 0
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    pages += 1
    t = open(f, encoding='utf-8', errors='replace').read()
    for v in set(re.findall(r'style\.css\?v=([0-9a-f]+)', t)):
        if v != ver:
            bad.append('%s: v=%s (style.css is %s)' % (os.path.relpath(f, root), v, ver))
            break
print('style.css %s | pages checked: %d | pages with a stale ?v=: %d' % (ver, pages, len(bad)))
for b in bad[:10]:
    print('  -', b)
if bad:
    print('FAIL: a page asks for a cached stylesheet that is not this one')
    sys.exit(1)
print('OK: every page asks for the current stylesheet')
