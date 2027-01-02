#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BreadcrumbList بيتولّد من نفس مصفوفة الكرامب الظاهر.

قرار المكتب (٢ يناير ٢٠٢٧): الموقع بيوري المسار للزائر وساكت عنه لجوجل على ٢٧١٨ صفحة.
الـschema مش مكتوب بالإيد ومش منفصل عن الظاهر: بيتقرا من `<div class="crumbs2">` نفسه،
والاسم الأخير = الـ`h1` الظاهر زي ما هو — مفيش قص ولا تحسين.

الصفحات اللي مالهاش كرامب ظاهر (الجذر و/en/) مالهاش BreadcrumbList: مفيش أب ظاهر =
مفيش مسار، وعنصر واحد مش مسار.

    python3 scripts/build_breadcrumbs.py dist [--apply]
"""
import json
import os
import re
import sys

BASE = 'https://emtehanaty.com'
CRUMB = re.compile(r'<div class="crumbs2">(.*?)</div>', re.S)
ANCHOR = re.compile(r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')
LD = re.compile(r'\s*<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', re.S)


def text(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h)).strip()


def absolute(href):
    if href.startswith('http'):
        return href
    return BASE + href


def page_url(rel, s):
    m = CANON.search(s)
    if m:
        return m.group(1)
    rel = rel[:-len('index.html')] if rel.endswith('index.html') else rel
    return BASE + '/' + rel


def build(s, rel):
    """يرجّع JSON-LD أو None لو مفيش كرامب ظاهر."""
    m = CRUMB.search(s)
    if not m:
        return None
    items = [{'@type': 'ListItem', 'position': i + 1, 'name': text(t), 'item': absolute(h)}
             for i, (h, t) in enumerate(ANCHOR.findall(m.group(1)))]
    h1 = H1.search(s)
    if h1 and text(h1.group(1)):
        items.append({'@type': 'ListItem', 'position': len(items) + 1,
                      'name': text(h1.group(1)), 'item': page_url(rel, s)})
    if len(items) < 2:
        return None
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': items}


def strip_old(s):
    def repl(m):
        try:
            d = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        if isinstance(d, dict) and d.get('@type') == 'BreadcrumbList':
            return ''
        return m.group(0)
    return LD.sub(repl, s)


def main(argv):
    root = argv[0] if argv else 'dist'
    apply_ = '--apply' in argv
    pages = added = changed = 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in ('dist', '.git', 'node_modules'))
        if 'index.html' not in files:
            continue
        f = os.path.join(dirpath, 'index.html')
        rel = os.path.relpath(f, root)
        s = open(f, encoding='utf-8', errors='replace').read()
        pages += 1
        ld = build(s, rel)
        if ld is None:
            continue
        block = '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False)
        s2 = strip_old(s)
        if '</head>' not in s2:
            continue
        s2 = s2.replace('</head>', '  ' + block + '\n</head>', 1)
        if s2 == s:
            continue
        if '</head>' in s and block in s:
            changed += 0
        added += 1
        if apply_:
            open(f, 'w', encoding='utf-8').write(s2)
    print('%s: صفحات %d · فيها BreadcrumbList متولّد من الظاهر %d' % ('APPLY' if apply_ else 'DRY', pages, added))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
