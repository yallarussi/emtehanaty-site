#!/usr/bin/env python3
"""مفيش صفحة بتدّعي إننا مش بنستضيف نسخة، والواقع إن فيه ٣٧٩ ملف في /files/moe/.

الجملة كانت على ٤٢٧ فوتر + /rights/ + ١٥١ صفحة ورقة، والموقع بيستضيف ٢٤٣ ميجا.
الجملة دي مش خطأ إملائي: هي ادعاء عن الموقع نفسه، وواحد بس من الاتنين ممكن يكون صح.
البوابة بتمنع رجوعها من أي قالب أو patch.

    python3 scripts/gate_rights_claims.py dist
"""
import glob
import os
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github', 'node_modules', '__pycache__'}
BAD = ['لا نستضيف', 'ولا نستضيفها', 'روابط إليها فقط']
hits = []
pages = 0
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    if rel.split('/')[0] in SKIP:
        continue
    pages += 1
    t = open(f, encoding='utf-8', errors='replace').read()
    for b in BAD:
        if b in t:
            hits.append('%s: %s' % (rel, b))
            break
print('pages checked: %d | pages claiming we do not host a copy: %d' % (pages, len(hits)))
for h in hits[:10]:
    print('  -', h)
if hits:
    print('FAIL: the page denies hosting while /files/moe/ holds the files')
    sys.exit(1)
print('OK: no page claims we do not host a copy')
