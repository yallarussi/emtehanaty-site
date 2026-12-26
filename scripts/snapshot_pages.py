#!/usr/bin/env python3
"""صورة قبل/بعد لصفحات حزمة: العنوان، الـh1، النوع، المادة، الوصف.

    python3 scripts/snapshot_pages.py <package-dir> <out.json>

تتنفّذ قبل التطبيق وبعده، والفرق بين الصورتين هو تقرير التحقق.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def field(s, label):
    m = re.search(r'<th>' + label + r'</th>\s*<td>(.*?)</td>', s, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def grab(p):
    s = open(p, encoding='utf-8').read()
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    h = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    return {
        'title': re.sub(r'<[^>]+>', '', t.group(1)).strip() if t else '',
        'h1': re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else '',
        'type': field(s, 'نوع الملف'),
        'subject': field(s, 'المادة'),
        'desc': d.group(1) if d else '',
    }


def main(pkg, out):
    rows = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    snap = {}
    for r in rows:
        p = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        snap[r['p']] = grab(p) if os.path.exists(p) else {'missing': True}
    json.dump(snap, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('صورة: %d صفحة ← %s' % (len(snap), out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
