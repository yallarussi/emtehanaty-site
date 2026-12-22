#!/usr/bin/env python3
"""فحص أداء على اللايف: ٥ صفحات عشوائية من كل موقع.

بيقيس اللي اتصلح فعلاً:
  - search-index.json مبيتطلبش مع الصفحة (بيتحمّل عند التفاعل)
  - exams.json طلب واحد (مش اتنين)
  - سكريبت الإعلان عليه async

    python3 scripts/check_perf_live.py
"""
import random, re, subprocess, sys, urllib.request

SITES = [
    ('emtehanaty', 'https://emtehanaty.com', ['/w/emt-g3p-6dacb2/', '/w/emt-p1-116543/', '/w/emt-g5p-0540ff/',
                                              '/w/emt-g1p-63188d/', '/w/emt-g2p-1fe8bd/', '/w/emt-g3s-0322/',
                                              '/w/emt-bac-066ede/', '/w/emt-g1s-0355/']),
    ('yallarussi', 'https://yallarussi.com', ['/en/russian-letter-a', '/en/russian-letter-o', '/tr/rusca-a-harfi',
                                              '/tr/rusca-o-harfi', '/en/alphabet', '/en/', '/tr/']),
]


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (perf-check)'})
    return urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'replace')


def check(site, base, path):
    s = get(base + path)
    issues = []
    if 'search-index.json' in s:
        if 'function indexReady()' not in s and 'indexReady' not in s:
            issues.append('search-index مع الصفحة')
    if s.count("fetch('/assets/data/exams.json'") > 1:
        issues.append('exams.json أكتر من طلب')
    for m in re.finditer(r'<script([^>]*)src="https://bauval\.org/', s):
        if not re.search(r'(?:^|\s)(?:async|defer)(?:\s|=|$)', m.group(1)):
            issues.append('سكريبت الإعلان بلا async')
    return issues


def main():
    random.seed()
    bad = []
    for name, base, paths in SITES:
        for path in random.sample(paths, min(5, len(paths))):
            try:
                issues = check(name, base, path)
            except Exception as e:
                issues = ['فشل الطلب: %s' % type(e).__name__]
            if issues:
                bad.append((name + path, issues))
    if bad:
        print('FAIL: %d صفحة رجّعت مشكلة أداء' % len(bad))
        for p, why in bad[:10]:
            print('  %-40s %s' % (p, ', '.join(why)))
        return 1
    print('OK: ٥ صفحات من كل موقع — search-index عند التفاعل، exams مرة واحدة، الإعلان async')
    return 0


if __name__ == '__main__':
    sys.exit(main())
