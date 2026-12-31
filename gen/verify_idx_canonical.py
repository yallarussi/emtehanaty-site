#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""After deploy: fetch all 183 pages and confirm the canonical now points at the original.
   Prints the three counts (correct / still self / wrong target / unreachable). Exit 1 if not all correct."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
MAP = os.environ.get('IDX_VERIFY_MAP') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'idx_canonical_map.json')
rows = [r for r in json.load(open(MAP, encoding='utf-8')) if r.get('canonical')]
def one(r):
    h = subprocess.run(['curl', '-s', '-m', '25', r['idx'] + '?cb=verify'], capture_output=True, text=True).stdout
    if len(h) < 300: return ('unreachable', r['idx'], '')
    tag = re.search(r'<link rel="canonical" href="([^"]*)"', h)
    if not tag: return ('no tag', r['idx'], '')
    cur = tag.group(1)
    if cur.rstrip('/') == r['canonical'].rstrip('/'): return ('correct', r['idx'], cur)
    if '/idx/' in cur: return ('still self', r['idx'], cur)
    return ('wrong target', r['idx'], cur)
import collections
def pass_over(subset):
    with ThreadPoolExecutor(max_workers=12) as ex:
        return list(ex.map(one, subset))
# Pages حوالين النشر بتحتاج وقت تنتشر على الـPoPs: أول فحص بعد ثواني من
# "Deployment complete" بيرجّع ١٤٨/١٨٣ صح و٣٥ لسه self. إعادة الفحص على
# الصفحات اللي مش صح بس — الشرط النهائي زي ما هو: كل الـ١٨٣ لازم يبقوا صح.
res = pass_over(rows)
c = collections.Counter(x[0] for x in res)
print('checked %d pages' % len(res))
for k, v in c.most_common(): print('  %-14s %d' % (k, v))
for attempt in range(1, 4):
    bad = [x for x in res if x[0] != 'correct']
    if not bad: break
    print('  إعادة فحص %d/%d بعد %ds (اللي مش صح: %d)' % (attempt, 3, 20, len(bad)))
    time.sleep(20)
    fix = pass_over([r for r in rows if r['idx'] in {b[1] for b in bad}])
    d = {x[1]: x for x in fix}
    res = [d.get(x[1], x) for x in res]
    c = collections.Counter(x[0] for x in res)
    print('  checked %d pages' % len(res))
    for k, v in c.most_common(): print('    %-14s %d' % (k, v))
for k, v in c.most_common(): print('  %-14s %d' % (k, v))
bad = [x for x in res if x[0] != 'correct']
for s, u, cur in bad[:15]: print('  %s | %s | %s' % (s, u[:90], cur[:70]))
sys.exit(0 if c['correct'] == len(res) else 1)
