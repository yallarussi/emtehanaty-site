#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الصفحات اللي بلا كرامب ظاهر بتاخده من أبوها — بالأسماء اللي في خريطة المكتب.

المصدر: /downloads/crumb-map-43-2jan-7fbfaf90.json (المكتب، ٢ يناير ٢٠٢٧).
القرار: `/` و`/en/` بس بلا كرامب — مفيش أب ظاهر = مفيش كرامب، وعنصر واحد مش مسار.

بس بيضيف `<div class="crumbs2">`؛ الـBreadcrumbList بيتولّد بعدها من نفس المصفوفة
(`build_breadcrumbs.py`) — مصدر واحد للاتنين.

    python3 scripts/add_missing_crumbs.py <map.json> [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRUMB = re.compile(r'<div class="crumbs2">', re.I)


def crumb_html(parents, leaf):
    parts = ['<a href="%s">%s</a>' % (p['href'], p['name']) for p in parents]
    if leaf:
        parts.append(leaf)
    return '<div class="crumbs2">' + ' / '.join(parts) + '</div>'


def main(argv):
    src = argv[0]
    apply_ = '--apply' in argv
    data = json.load(open(src, encoding='utf-8'))
    pages = data['pages'] if isinstance(data, dict) else data
    todo, done, skip = [], 0, []
    for p in pages:
        if not p.get('gets_crumb', True):
            skip.append(p['path'])
            continue
        rel = p['path'].strip('/')
        f = os.path.join(ROOT, rel, 'index.html') if rel else os.path.join(ROOT, 'index.html')
        if not os.path.exists(f):
            skip.append(p['path'] + ' (مش موجود)')
            continue
        s = open(f, encoding='utf-8').read()
        if CRUMB.search(s):
            skip.append(p['path'] + ' (عنده كرامب)')
            continue
        m = re.search(r'<h1[^>]*>', s)
        if not m:
            skip.append(p['path'] + ' (مفيش h1)')
            continue
        block = crumb_html(p['parents'], p.get('leaf_name') or '')
        todo.append((p['path'], block))
        if apply_:
            s2 = s[:m.start()] + block + s[m.start():]
            open(f, 'w', encoding='utf-8').write(s2)
            done += 1
    print('%s: صفحات هتاخد كرامب %d · اتكتبوا %d · مستثنيين %d'
          % ('APPLY' if apply_ else 'DRY', len(todo), done, len(skip)))
    for path, block in todo[:6]:
        print('  %s -> %s' % (path, block[:90]))
    for s in skip[:8]:
        print('   مستثنى: %s' % s)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
