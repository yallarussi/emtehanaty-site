#!/usr/bin/env python3
"""gate_panel_consistency — صفحة بانلها بيقول «مش متاحة» لازم تكون حالة واحدة مفهومة.

لكل صفحة فيها بانل «مش متاح/مش متاحة»:
  - إما في الـsitemap وفيه لينك داخلي عليها (صفحة حقيقية، والملف عند المصدر)،
  - أو noindex ومفيش لينك عليها (صفحة مسحوبة من الفهرسة).
الاتنين مع بعض = تعارض: بتقول لجوجل «فهرسني» و«متفحصنيش» في نفس الوقت.

والقرار من الـflag (data/hosted-flags.json) مش من نص البانل: النص عرض، والـflag حقيقة.
البوابة بتقرا النص عشان تعرف الصفحة اللي عليها بانل، لكن اللي بيحدد الحالة هو الـflag.

    python3 scripts/gate_panel_consistency.py dist
"""
import json, os, re, sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = json.load(open(os.path.join(HERE, 'data', 'hosted-flags.json'), encoding='utf-8')).get('pages', {})
sm = set(re.findall(r'<loc>https://emtehanaty\.com([^<]*)</loc>',
                    open(os.path.join(root, 'sitemap.xml'), encoding='utf-8').read()))

PANEL = re.compile(r'<p class="panel__t">[^<]*(?:مش متاح|مش متاحة)[^<]*</p>')
linked = set()
for dp, dn, fn in os.walk(root):
    if 'index.html' not in fn:
        continue
    s = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'href="(/w/[^"#?]+)"', s):
        linked.add(m.group(1).rstrip('/') + '/')

bad = []
panels = 0
for dp, dn, fn in os.walk(root):
    if 'index.html' not in fn:
        continue
    rel = os.path.relpath(dp, root)
    path = '/' if rel == '.' else '/' + rel.replace(os.sep, '/') + '/'
    html = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
    if not PANEL.search(html):
        continue
    panels += 1
    noindex = 'noindex' in (re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', html).group(1).lower()
                            if re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', html) else '')
    flag = FLAGS.get(path, {})
    in_sm = path in sm
    has_link = path in linked
    if noindex and (in_sm or has_link):
        bad.append((path, 'noindex وموجودة في الـsitemap أو موصولة'))
    elif not noindex and not in_sm:
        bad.append((path, 'مفيهاش noindex ومش في الـsitemap — الحالة مش معرّفة'))
    elif not noindex and not has_link:
        bad.append((path, 'في الـsitemap ومفيش لينك داخلي عليها'))
    elif flag and flag.get('hosted') is False and not flag.get('source_url'):
        bad.append((path, 'hosted=false من غير source_url'))

print('gate_panel_consistency: %d صفحة عليها بانل «مش متاحة» · مخالفات: %d' % (panels, len(bad)))
for p, why in bad[:20]:
    print('  %s — %s' % (p, why))
if bad:
    print('FAIL: %d صفحة بانلها بيتناقض مع حالتها' % len(bad))
    sys.exit(1)
print('OK: كل صفحة عليها بانل حالتها واحدة ومفهومة')
