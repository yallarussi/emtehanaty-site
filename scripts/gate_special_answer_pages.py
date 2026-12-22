#!/usr/bin/env python3
"""بوابة نماذج إجابة الدمج: المادة إما جوه نص الترويسة، أو الترويسة عامة واسم الملف متطابق.

    python3 scripts/gate_special_answer_pages.py [root]
"""
import csv, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
CSV = '/downloads/answer-models-22-eb55701c.csv'
HOLD = {'emt-g3s-0263', 'emt-g3s-0283'}
bad, ok = [], 0
for r in csv.DictReader(open(CSV, encoding='utf-8-sig')):
    slug = r['slug']
    if slug in HOLD:
        continue
    p = os.path.join(ROOT, 'w', slug, 'index.html')
    if not os.path.exists(p):
        bad.append((slug, 'page missing'))
        continue
    s = open(p, encoding='utf-8').read()
    subj = r['subject']
    generic = not r['subject_source'].strip().startswith('الترويسة')
    if not generic:
        base = subj.split('(')[0].strip()
        if subj not in r['header_says_verbatim']:
            subj = base
        if subj not in r['header_says_verbatim']:
            bad.append((slug, 'subject not in header text'))
            continue
        if subj not in s:
            bad.append((slug, 'subject not on page'))
            continue
    else:
        if r['filename'] not in r['ministry_url']:
            bad.append((slug, 'filename not in ministry_url'))
            continue
        if r['filename'] not in s:
            bad.append((slug, 'filename not on page'))
            continue
        if r['subject'].split('(')[0].strip() not in s:
            bad.append((slug, 'displayed subject missing'))
            continue
    ok += 1
print(f'ok={ok} bad={len(bad)}')
for b in bad[:8]:
    print(' ', b[0], b[1])
sys.exit(1 if bad else 0)
