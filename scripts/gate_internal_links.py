#!/usr/bin/env python3
"""بوابة اللينكات الداخلية: كل لينك داخلي في dist بيوصل لصفحة موجودة.

السبب (٢ يناير ٢٠٢٧): ٤٠ صفحة `/idx/` كرامبها كان بيروح `/g/bac2/` و`/g/other/`
و`/g/sng*/` — صفوف ملهاش صفحة، فالزائر بيدوس «فوق» ويلاقي ٤٠٤.

    python3 scripts/gate_internal_links.py dist
"""
import glob
import os
import re
import sys

HREF = re.compile(r'href="(/[^"#?]*)')


def main(root='dist'):
    redirects = set()
    rp = os.path.join(root, '_redirects')
    if os.path.exists(rp):
        for line in open(rp, encoding='utf-8'):
            parts = line.split()
            if parts and parts[0].startswith('/'):
                redirects.add(parts[0].rstrip('/'))
    pages = 0
    bad = []
    for p in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
        pages += 1
        s = open(p, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(p, root)
        for m in HREF.finditer(s):
            u = m.group(1)
            if u.startswith(('/assets/', '/files/', '/covers/', '/app/', '/cdn-cgi/')):
                continue
            if os.path.splitext(u)[1] and not u.endswith('.html'):
                continue
            q = u.rstrip('/')
            if q in redirects or u in redirects:
                continue
            target = os.path.join(root, q.lstrip('/'))
            if q == '':
                target = os.path.join(root, 'index.html')
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            if os.path.isfile(target):
                continue
            bad.append((rel, u))
    print('%s: صفحات %d · لينكات داخلية ميتة %d' % ('FAIL' if bad else 'OK', pages, len(bad)))
    for rel, u in bad[:15]:
        print('   ', rel, '->', u)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
