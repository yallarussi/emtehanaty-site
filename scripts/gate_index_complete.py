#!/usr/bin/env python3
"""gate_index_complete — كل مجلد فيه index.html لازم يوصل لكل صفحة جواه.

بوابة بتقرا الهيكل مش المحتوى، فبتشتغل على أي قسم جديد من غير ما حد يفتكرها.
الاستثناءات في `scripts/index-complete-exempt.txt` — كل سطر مسار وسبب مكتوب.

    python3 scripts/gate_index_complete.py [dist]
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXEMPT = os.path.join(ROOT, 'scripts', 'index-complete-exempt.txt')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dist = args[0] if args else os.path.join(ROOT, 'dist')
    if not os.path.isabs(dist):
        dist = os.path.join(ROOT, dist)
    exempt = set()
    if os.path.exists(EXEMPT):
        for line in open(EXEMPT, encoding='utf-8'):
            line = line.split('#')[0].strip()
            if line:
                exempt.add(line if line.endswith('/') else line + '/')
    bad = []
    for dp, _, fn in os.walk(dist):
        if 'index.html' not in fn:
            continue
        r0 = os.path.relpath(dp, dist).replace(os.sep, '/')
        rel = '/' if r0 == '.' else '/' + r0.strip('/') + '/'
        if rel in exempt:
            continue
        s = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='ignore').read()
        hrefs = {h if h.endswith('/') else h + '/' for h in re.findall(r'href="(/[^"#?:]*)"', s)}
        missing = []
        for sub, _, subfn in os.walk(dp):
            if 'index.html' in subfn and os.path.abspath(sub) != os.path.abspath(dp):
                r = '/' + os.path.relpath(sub, dist).replace(os.sep, '/') + '/'
                if r not in hrefs:
                    missing.append(r)
        if missing:
            bad.append((rel, sorted(missing)))
    total_missing = sum(len(m) for _, m in bad)
    print('gate_index_complete: %d فهرس فيه صفحات مش موصولة · %d صفحة ناقصة' % (len(bad), total_missing))
    for rel, m in bad[:10]:
        print('  %s — ناقص %d: %s' % (rel, len(m), ', '.join(m[:5])))
    if bad:
        print('FAIL: فيه فهرس مش بيعرض ولاده')
        return 1
    print('OK: كل فهرس بيوصل لكل صفحة جواه')
    return 0


if __name__ == '__main__':
    sys.exit(main())
