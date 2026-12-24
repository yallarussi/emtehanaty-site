#!/usr/bin/env python3
"""لغة الكارت لازم تكون لغة الملف — «بالعربية» مش تنفع على ملف فرنساوي.

    python3 scripts/gate_links_language.py dist
"""
import glob, os, re, sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
LANGS = [
    ('ar', ('باللغة العربية', 'بالعربي', '(عربي)')),
    ('en', ('باللغة الانجليزية', 'باللغة الإنجليزية', '(إنجليزي)', '(انجليزي)', 'بالانجليزية', 'بالانجليزي')),
    ('fr', ('باللغة الفرنسية', '(فرنسي)', '(فرنساوي)', 'بالفرنسية')),
    ('de', ('باللغة الألمانية', '(ألماني)', '(الماني)')),
    ('it', ('باللغة الإيطالية', '(إيطالي)')),
    ('es', ('باللغة الإسبانية', '(إسباني)')),
    ('zh', ('باللغة الصينية', '(صيني)')),
]

def langs(text):
    out = set()
    for code, markers in LANGS:
        if any(m in text for m in markers):
            out.add(code)
    return out

def subject(pid):
    try:
        s = open(os.path.join(root, 'w', pid, 'index.html'), encoding='utf-8').read()
    except OSError:
        return ''
    m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else ''

CARD = re.compile(r'<div class="file">\s*<a class="file-t" href="/w/([^/]+)/">(.*?)</a>', re.S)
bad = []
cards = 0
for h in sorted(glob.glob(os.path.join(root, 'g', '*', '*', 'index.html'))):
    s = open(h, encoding='utf-8').read()
    rel = '/' + os.path.relpath(h, root).replace(os.sep, '/').replace('/index.html', '/')
    for pid, title in CARD.findall(s):
        cards += 1
        t = re.sub('<[^>]+>', ' ', title)
        claim, real = langs(t), langs(subject(pid))
        if claim and real and not (claim & real):
            bad.append((rel, t.strip()[:58], sorted(claim), sorted(real)))
print('كروت: %d · لغة الكارت تخالف لغة الملف: %d' % (cards, len(bad)))
if bad:
    for rel, t, c, r in bad[:12]:
        print('  %-30s %-50s الكارت %s والملف %s' % (rel, t, c, r))
    print('FAIL: كارت بيقول لغة والملف بلغة تانية')
    sys.exit(1)
print('OK: كل كارت لغته هي لغة ملفه')
