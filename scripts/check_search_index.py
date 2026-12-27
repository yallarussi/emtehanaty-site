#!/usr/bin/env python3
"""يفشل النشر لو صفحة في السيتماب مش موجودة في البحث.

العيب اللي الملف ده بيمنعه حصل فعلًا: ٢٢ ورقة امتحان مدرسة كانت لايف في السيتماب
والبحث مكانش بيعرفها، وعيلة intellectual-disability كلها كمان. الفهرس بيتبني من
scripts/build_search_index.py، والاستثناءات الوحيدة هي اللي مكتوبة هناك بالاسم.
"""
import json, re, sys, urllib.parse, os, html, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_search_index import EXCEPT

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
sm = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
paths = [urllib.parse.urlparse(u).path for u in re.findall(r'<loc>([^<]+)', sm)]
idx = json.load(open(os.path.join(ROOT, 'assets/data/search-index.json'), encoding='utf-8'))
covered = {e.get('p', '') for e in idx}

missing = [p for p in paths if p not in covered and p not in EXCEPT
           and not p.startswith('/idx/')]
# مسار ليه ٣٠١ في الفهرس = نتيجة بتقفز لمكان تاني. البناء بيستثنيهم، والبوابة
# بتفشل لو واحد رجع تاني (فهرس قديم، أو تحويل اتضاف بعد البناء).
redir = set()
try:
    for line in open(os.path.join(ROOT, '_redirects'), encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith('/') and '301' in parts:
            redir.add(parts[0].rstrip('/') + '/')
except OSError:
    pass
redirected = sorted(covered & redir)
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
# العنوان في الفهرس لازم يطابق <title> الصفحة. العناوين اتصلحت ١٢٢ مرة والفهرس فضل
# بالعناوين القديمة، فالزائر كان بيدوّر ويشوف عناوين مكررة على صفحات اتصلحت.
title_mismatch = []
groups = collections.defaultdict(set)
for e in idx:
    pth = e.get('p', '')
    f = os.path.join(ROOT, pth.strip('/'), 'index.html') if pth.endswith('/') else os.path.join(ROOT, pth.strip('/'))
    if not os.path.exists(f):
        continue
    t = open(f, encoding='utf-8', errors='replace').read()
    m = re.search(r'<title>(.*?)</title>', t, re.S)
    if not m:
        continue
    short = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', html.unescape(m.group(1)).strip()).strip()
    # عنوان الفهرس اللي هو المسار نفسه مش عنوان — ده مدخل اتولد من السيتماب قبل
    # ما الصفحة تتوجد. المقارنة بيه مش خلاف عنوان.
    if (e.get('t') or '').strip() in (pth, pth.rstrip('/')):
        continue
    if (e.get('t') or '').strip() != short:
        title_mismatch.append('%s: index %r != page %r' % (pth, (e.get('t') or '')[:40], short[:40]))
    groups[short].add(pth)
dups = {k: v for k, v in groups.items() if len(v) > 1}
print('index titles that do not match their page: %d | titles shared by two pages: %d' % (len(title_mismatch), len(dups)))
if title_mismatch:
    print('FAIL: the index carries a title the page no longer has')
    for x in title_mismatch[:10]:
        print('  -', x)
if dups:
    print('FAIL: the index gives two pages one title')
    for k, v in list(dups.items())[:5]:
        print('  - %r: %s' % (k[:50], ', '.join(sorted(v)[:3])))
if redirected:
    print('FAIL: %d index entries point at a 301 redirect' % len(redirected))
    for x in redirected[:10]:
        print('  -', x)
if missing or empty or title_mismatch or dups or redirected:
    sys.exit(1)
print('OK: every sitemap page except the documented exceptions is in the search index')
