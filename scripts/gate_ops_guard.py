#!/usr/bin/env python3
"""بوابة: كل صفحة كان فيها بيكن لازم يبقى فيها حمّال محروس واحد، ومفيش تاج بيكن خام.

تفشل لو:
- صفحة فيها سكريبت beacon.min.js خام (يعني زياراتنا هتتحسب)
- صفحة فيها أكتر من حمّال محروس (يعني البيكن هيتحمّل مرتين)
- الحمّال مفيهوش شرط الكوكي
- صفحة من غير حمّال خالص (زياراتها مش بتتعد أصلاً)
"""
import glob, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else '.'
os.chdir(ROOT)

MARK = '<!-- analytics (guarded) -->'
RAW = re.compile(r'<script[^>]*src=[\'"]https://static\.cloudflareinsights\.com/beacon\.min\.js', re.S)
COOKIE = re.compile(r'emt_ops\|yr_ops')

files = [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('.git')]
raw, multi, nocookie, missing, guarded = [], [], [], [], 0
for p in files:
    s = open(p, encoding='utf-8').read()
    n_mark = s.count(MARK)
    if RAW.search(s):
        raw.append(p)
    if n_mark > 1:
        multi.append(p)
    if n_mark == 0:
        missing.append(p)
    if n_mark == 1:
        guarded += 1
        seg = s[s.index(MARK):s.index(MARK) + 900]
        if 'emt_ops' not in seg:
            nocookie.append(p)

bad = raw + multi + nocookie + missing
print(f'pages={len(files)} guarded={guarded} raw={len(raw)} multi={len(multi)} nocookie={len(nocookie)} missing={len(missing)}')
for label, lst in (('RAW', raw), ('MULTI', multi), ('NOCOOKIE', nocookie), ('MISSING', missing)):
    for p in lst[:5]:
        print(' ', label, p)
sys.exit(1 if bad else 0)
