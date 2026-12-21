#!/usr/bin/env python3
"""يفشل النشر لو صفحة في السيتماب مش موجودة في البحث.

العيب اللي الملف ده بيمنعه حصل فعلًا: ٢٢ ورقة امتحان مدرسة كانت لايف في السيتماب
والبحث مكانش بيعرفها، وعيلة intellectual-disability كلها كمان. الفهرس بيتبني من
scripts/build_search_index.py، والاستثناءات الوحيدة هي اللي مكتوبة هناك بالاسم.
"""
import json, re, sys, urllib.parse, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_search_index import EXCEPT

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
sm = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
paths = [urllib.parse.urlparse(u).path for u in re.findall(r'<loc>([^<]+)', sm)]
idx = json.load(open(os.path.join(ROOT, 'assets/data/search-index.json'), encoding='utf-8'))
covered = {e.get('p', '') for e in idx}

missing = [p for p in paths if p not in covered and p not in EXCEPT]
empty = [e.get('p', '?') for e in idx if not (e.get('t') or '').strip()]

print('sitemap pages: %d | exceptions: %d | index entries: %d | pages covered: %d'
      % (len(paths), len(EXCEPT), len(idx), len(covered & set(paths))))
if missing:
    print('FAIL: %d sitemap pages are not searchable:' % len(missing))
    for p in missing[:20]:
        print('  -', p)
if empty:
    print('FAIL: %d entries have no title' % len(empty))
    for p in empty[:10]:
        print('  -', p)
if missing or empty:
    sys.exit(1)
print('OK: every sitemap page except the documented exceptions is in the search index')
