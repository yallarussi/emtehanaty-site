#!/usr/bin/env python3
"""check_counts — واجهة تحليل صفحة واحدة، من نفس قاعدة `gate_counts`.

مفيش قاعدة تانية هنا: `gate_counts.analyze(rel, html, root)` هي اللي بتعدّ الهيدر
مقابل العناصر، والواجهة دي بس بتسمّي النتيجة بالشكل اللي الجاردات بتقراه
(header · items · types · problems). لو القاعدة اتغيّرت، تتغيّر في `gate_counts` بس.

    import check_counts
    check_counts.analyze('/g/g1s/', html)      # dist الافتراضي
    check_counts.check('/g/g1s/', html)        # exit-code style: True لو سليمة
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gate_counts

DIST = os.environ.get('COUNTS_DIST', 'dist')


def rel_of(path):
    """مسار الصفحة زي ما `gate_counts` بيتوقعه: g/<x>/index.html."""
    p = path.split('?')[0]
    if not p.endswith('.html'):
        p = p.rstrip('/') + '/index.html'
    return p.lstrip('/')


def analyze(path, html, root=None):
    r = gate_counts.analyze(rel_of(path), html, root or DIST)
    if not r:
        return {}
    problems = ['%s: الهيدر %d والعناصر %d' % w for w in r['wrong']]
    return {'path': path, 'header': r['header'], 'items': r['items'],
            'types': r['types'], 'problems': problems}


def check(path, html=None, root=None):
    if html is None:
        html = open(path, encoding='utf-8', errors='replace').read()
    return not analyze(path, html, root).get('problems')
