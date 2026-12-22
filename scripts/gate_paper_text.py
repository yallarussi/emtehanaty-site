#!/usr/bin/env python3
"""بوابة نص الورقة: القسم اللي موجود لازم ≥١٥٠ كلمة ومعاه سطر التنبيه. الصفحة المسح بتقول إنها مسح."""
import glob, os, re, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
MARK = '<!-- paper text (extracted) -->'
SCAN = '<!-- paper text (scan) -->'
DISC = 'النص مستخرج آليًا من الملف'
bad, ok, scans = [], 0, 0
for p in glob.glob(os.path.join(ROOT, 'w/*/index.html')):
    s = open(p, encoding='utf-8').read()
    if MARK in s:
        seg = s[s.index(MARK):]
        seg = seg[:seg.index('</section>')]
        words = len(re.findall(r'\S+', re.sub('<[^>]+>', ' ', seg)))
        if words < 150:
            bad.append((p, f'{words} words'))
        elif DISC not in s:
            bad.append((p, 'disclaimer missing'))
        else:
            ok += 1
    if SCAN in s:
        scans += 1
print(f'with text ok={ok} scans={scans} bad={len(bad)}')
for b in bad[:6]:
    print(' ', b)
sys.exit(1 if bad else 0)
