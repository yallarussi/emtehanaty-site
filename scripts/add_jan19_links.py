#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""لينك داخلي لصفحة ١٩ يناير من كل صفحة صف — في نص الصفحة، مش في الفوتر.

السبب (٢ يناير ٢٠٢٧): `/dates/19jan/` كان عندها لينكين داخليين بس، وجوجل ما زارهاش
ولا مرة — الصفحة مش داخلة السباق أصلاً. باقي صفحات الموقع اتزحفت واترفضت، ودي ما
اتزحفتش.

    python3 scripts/add_jan19_links.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = '/dates/19jan/'
LINE = ('<p class="dim"><a href="/dates/19jan/">مواعيد امتحانات يناير ٢٠٢٧</a>'
        ' — يوم ١٩ يناير عيد الغطاس، مفيش امتحان فيه.</p>')

DATES = ['g1p', 'g1s', 'g2p', 'g2s', 'g3p', 'g5p-g6p', 'p1-p3', 'p4']
GRADES = ['g1p', 'g1s', 'g2p', 'g2s', 'g3p', 'g3s']


def targets():
    out = []
    for g in DATES:
        out.append(os.path.join(ROOT, 'dates', g, 'index.html'))
    for g in GRADES:
        out.append(os.path.join(ROOT, 'g', g, 'index.html'))
    out.append(os.path.join(ROOT, 'index.html'))
    return out


def insert(s):
    """بعد فقرة h2sub (أو الـlede في الهوم) — في نص الصفحة."""
    for pat in (r'(<p class="h2sub">.*?</p>)', r'(<p class="lede">.*?</p>)'):
        m = re.search(pat, s, re.S)
        if m:
            return s[:m.end()] + '\n' + LINE + s[m.end():]
    return None


def main(argv):
    apply_ = '--apply' in argv
    done, skipped = [], []
    for f in targets():
        rel = os.path.relpath(f, ROOT)
        if not os.path.exists(f):
            skipped.append(rel + ' (مش موجود)')
            continue
        s = open(f, encoding='utf-8').read()
        if TARGET in s:
            skipped.append(rel + ' (عنده لينك)')
            continue
        s2 = insert(s)
        if s2 is None:
            skipped.append(rel + ' (مفيش مكان)')
            continue
        done.append(rel)
        if apply_:
            open(f, 'w', encoding='utf-8').write(s2)
    print('%s: صفحات هتاخد لينك %d · متخطّية %d' % ('APPLY' if apply_ else 'DRY', len(done), len(skipped)))
    for d in done:
        print('   +', d)
    for s in skipped:
        print('   -', s)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
