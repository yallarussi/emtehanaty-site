#!/usr/bin/env python3
"""بوابة: مفيش صفحة لايف مخبية.

الصفحة المخبية هي صفحة موجودة على الديسك، ومش في الـsitemap، ومفيش أي صفحة تانية
بتوصلها بلينك داخلي. يعني مالهاش طريق لا لجوجل ولا للزائر — وهي شغالة.

ده اللي خلّى ١١ صفحة «حزمة ملفات» تفضل مخبية أسابيع: قرار noindex قديم شالهم من
الـsitemap، ومحدش كان بيسأل «طب مين بيوصلهم؟».

    python3 scripts/gate_orphans.py dist
"""
import glob, os, re, sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
root = root.rstrip('/')

sm = open(os.path.join(root, 'sitemap.xml'), encoding='utf-8').read() if os.path.exists(os.path.join(root, 'sitemap.xml')) else ''
in_sitemap = {m.replace('https://emtehanaty.com', '') for m in re.findall(r'<loc>([^<]+)</loc>', sm)}

pages = []
for p in glob.glob(os.path.join(root, '**/index.html'), recursive=True):
    rel = os.path.relpath(os.path.dirname(p), root)
    pages.append('/' if rel == '.' else '/' + rel.replace(os.sep, '/') + '/')

LINK = re.compile(r'href="(?:https://emtehanaty\.com)?(/[^"#?]*)"')
linked = set()
for p in glob.glob(os.path.join(root, '**/*.html'), recursive=True):
    s = open(p, encoding='utf-8', errors='replace').read()
    rel = os.path.relpath(os.path.dirname(p), root)
    self_path = '/' if rel == '.' else '/' + rel.replace(os.sep, '/') + '/'
    for href in LINK.findall(s):
        if not href.endswith('/'):
            href = href + '/' if not os.path.splitext(href)[1] else href
        if href != self_path:
            linked.add(href)

orphans = [p for p in pages if p not in in_sitemap and p not in linked]
print(f'pages={len(pages)} in_sitemap={len(in_sitemap)} linked={len(linked)} orphans={len(orphans)}')
for p in sorted(orphans)[:20]:
    print('  ORPHAN', p)
sys.exit(1 if orphans else 0)
