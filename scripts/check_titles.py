#!/usr/bin/env python3
"""يفشل النشر لو عنوان صفحة ناقص أو مكرر.

الفاصل «·» المعلّق بيتولد وقت البناء لما حقل يبقى فاضي، والقاعدة إن العنوان
بيتبني من الحقول غير الفاضية بس. المولّد مش في الريبو ده، فالفحص هنا هو اللي
بيمسك العيب مهما كان اللي بيبني: عنوان بينتهي بفاصل، أو «اقرأ المزيد» (نص لينك
اتحسب عنوان)، أو عنوانين متطابقين لصفحتين مختلفتين.
"""
import re, sys, os, glob, collections

root = sys.argv[1] if len(sys.argv) > 1 else '.'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}
# صفحتين ورقتين مختلفتين لنفس المادة والصف والسنة، والفرق الحقيقي في اسم الملف
# المصدر (chemistry_16-17.pdf و chemistry2017.pdf) — مش في العنوان.
SAME_TITLE_OK = {'w/emt-g3s-0352/index.html', 'w/emt-g3s-0356/index.html'}
titles = collections.defaultdict(list)
aliases = set()   # صفحات canonical بتاعها بيشاور على صفحة تانية: مش نسخة تانية للفهرسة
bad = []
pages = 0
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    if rel.split('/')[0] in SKIP:
        continue
    t = open(f, encoding='utf-8', errors='replace').read()
    m = re.search(r'<title>(.*?)</title>', t, re.S)
    if not m:
        bad.append('%s: no <title>' % rel); continue
    title = m.group(1).strip()
    pages += 1
    c = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    own = 'https://emtehanaty.com/' + (rel[:-len('index.html')] if rel.endswith('index.html') else rel)
    if c and c.group(1).rstrip('/') != own.rstrip('/'):
        aliases.add(rel)
    titles[title].append(rel)
    if re.search(r'[·—–-]\s*$', title) or re.search(r'·\s*(?:[—–|]|-(?!\w))', title):
        bad.append('%s: a separator stands where a field was empty: %r' % (rel, title))
    if title.replace(' | امتحاناتي', '').strip() in ('اقرأ المزيد', 'Read more', ''):
        bad.append('%s: title is a link text: %r' % (rel, title))
for title, where in titles.items():
    real = [w for w in where if w not in aliases]
    if len(real) > 1 and not set(real) <= SAME_TITLE_OK:
        bad.append('%d pages share one title %r: %s' % (len(real), title, ', '.join(real[:4])))
print('pages checked: %d | distinct titles: %d' % (pages, len(titles)))
if bad:
    print('FAIL: %d problems' % len(bad))
    for b in bad[:25]:
        print('  -', b)
    sys.exit(1)
print('OK: every page has its own title, and none ends with a dangling separator')
