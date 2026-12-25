#!/usr/bin/env python3
"""gate_sitemap_hub_parity — كل /w/ موصولة من صفحة صف لازم تكون في الـsitemap وفي الفهرس.

الرابط اللي بيوصّل الزائر لصفحة، والصفحة مش في الـsitemap، معناها إن جوجل مش عارف بيها
إلا لو وصلها بالزحف — والعكس: صفحة في الـsitemap ومفيش لينك داخلي عليها بتفضل «متزحف
ومش مفهرس». الاتنين نفس العيب من ناحيتين.

    python3 scripts/gate_sitemap_hub_parity.py dist
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_sitemap import redirect_sources

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
sm = set(re.findall(r'<loc>https://emtehanaty\.com([^<]*)</loc>',
                    open(os.path.join(root, 'sitemap.xml'), encoding='utf-8').read()))
idx = {e.get('p') for e in json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8'))}

REDIRECTED = redirect_sources()   # رابط بيعمل تحويل مش صفحة، فمش متوقع في الـsitemap
linked = {}
for g in sorted(os.listdir(os.path.join(root, 'g'))):
    p = os.path.join(root, 'g', g, 'index.html')
    if not os.path.exists(p):
        continue
    s = open(p, encoding='utf-8').read()
    for m in re.finditer(r'href="(/w/[^"#?]+)"', s):
        path = m.group(1).rstrip('/') + '/'
        if path in REDIRECTED:
            continue
        linked.setdefault(path, set()).add('/g/%s/' % g)

missing_sm = sorted(p for p in linked if p not in sm)
missing_ix = sorted(p for p in linked if p not in idx)
print('gate_sitemap_hub_parity: %d مسار /w/ موصول من %d صفحة صف · مش في الـsitemap: %d · مش في الفهرس: %d'
      % (len(linked), len([d for d in os.listdir(os.path.join(root, 'g')) if os.path.exists(os.path.join(root, 'g', d, 'index.html'))]),
         len(missing_sm), len(missing_ix)))
for p in missing_sm[:20]:
    print('  مش في الـsitemap:', p, '← موصولة من', ', '.join(sorted(linked[p])[:3]))
for p in missing_ix[:20]:
    print('  مش في الفهرس:', p)
if missing_sm or missing_ix:
    print('FAIL: %d مسار موصول ومش في الـsitemap، و%d مش في الفهرس' % (len(missing_sm), len(missing_ix)))
    sys.exit(1)
print('OK: كل /w/ موصولة من صفحة صف موجودة في الـsitemap والفهرس')
