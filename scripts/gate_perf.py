#!/usr/bin/env python3
"""بوابة الأداء: الصفحة متحمّلش اللي مش محتاجاه قبل ما الزائر يتفاعل.

العيب اللي بتمنعه: `search-index.json` (٨٤ ك.ب) كان بيتحمّل مع كل صفحة،
`exams.json` كان بيتطلب مرتين، وسكريبت الإعلان كان بيوقف بناء الصفحة.

    python3 scripts/gate_perf.py <site-dir>
"""
import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'dist'


def main():
    bad = []
    n = 0
    for dp, dn, fn in os.walk(os.path.join(ROOT, 'w')):
        if 'index.html' not in fn:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8', errors='replace').read()
        n += 1
        rel = os.path.relpath(p, ROOT)
        # ١) الفهرس ميتطلبش غير جوّه indexReady
        fetches = len(re.findall(r"fetch\('/assets/data/search-index\.json'\)", s))
        if fetches and 'function indexReady()' not in s:
            bad.append((rel, 'search-index.json بيتطلب مع الصفحة مش عند التفاعل'))
        if fetches > 1:
            bad.append((rel, 'search-index.json بيتطلب %d مرة' % fetches))
        # ٢) exams.json: طلب واحد + مشاركة مع grade.js
        if "fetch('/assets/data/exams.json'" in s and 'window.__emExams' not in s:
            bad.append((rel, 'exams.json مش متشارك مع grade.js'))
        # ٣) سكريبت الإعلان لازم async
        for m in re.finditer(r'<script([^>]*)src="https://bauval\.org/[^"]+"', s):
            attrs = m.group(1)
            # «async» جوّه «data-cfasync» مش async. لازم تكون سمة لوحدها.
            has = re.search(r'(?:^|\s)(?:async|defer)(?:\s|=|$)', attrs)
            if not has:
                bad.append((rel, 'سكريبت الإعلان بدون async'))
    gj = os.path.join(ROOT, 'assets/js/grade.js')
    if os.path.exists(gj):
        g = open(gj, encoding='utf-8').read()
        if "fetch('/assets/data/exams.json'" in g and 'window.__emExams' not in g:
            bad.append(('assets/js/grade.js', 'grade.js بيطلب exams.json لوحده'))
    if bad:
        print('FAIL: %d مشكلة أداء' % len(bad))
        for p, why in bad[:10]:
            print('  %-40s %s' % (p, why))
        return 1
    print('OK: %d صفحة — الفهرس بيتحمّل عند التفاعل، exams طلب واحد، والإعلان async' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
