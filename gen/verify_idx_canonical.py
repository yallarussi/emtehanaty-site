#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""After deploy: fetch all 183 pages and confirm the canonical now points at the original.
   Prints the three counts (correct / still self / wrong target / unreachable). Exit 1 if not all correct."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'idx_canonical_map.json')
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
with ThreadPoolExecutor(max_workers=12) as ex:
    res = list(ex.map(one, rows))
import collections
c = collections.Counter(x[0] for x in res)
print('checked %d pages' % len(res))
for k, v in c.most_common(): print('  %-14s %d' % (k, v))
bad = [x for x in res if x[0] != 'correct']
for s, u, cur in bad[:15]: print('  %s | %s | %s' % (s, u[:90], cur[:70]))
sys.exit(0 if c['correct'] == len(res) else 1)
