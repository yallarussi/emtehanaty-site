#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-stop build step: rewrite the canonical of the 183 duplicated /idx/ pages.

   Usage:
     python3 run_idx_canonical.py --build-dir <dir> [--dry-run]

   Reads  : data/idx_canonical_map.json  (only rows with a non-null "canonical" are applied)
   Writes : <build-dir>/idx/<grade>/<subject>/index.html  (in place, all-or-nothing)

   Behaviour:
     * every target file is read, patched and re-checked IN MEMORY first;
     * if a single one fails (file missing, no canonical tag, tag pointing outside /idx/,
       or the rewrite not reading back correctly) NOTHING is written and the exit code is 1;
     * no noindex, no redirect, no other byte of the page is touched.

   Exit codes: 0 = all 183 applied (or dry-run clean) · 1 = stopped, nothing written.
"""
import argparse, json, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, '..', 'data', 'idx_canonical_map.json')

def local_path(build_dir, url):
    p = urllib.parse.urlparse(url).path          # /idx/bac2/<arabic>/
    rel = urllib.parse.unquote(p).strip('/')     # idx/bac2/<arabic>
    return os.path.join(build_dir, rel, 'index.html')

def patch(html, target):
    import re
    tag = re.search(r'<link rel="canonical" href="([^"]*)"', html)
    if not tag:
        return None, 'no canonical tag'
    cur = tag.group(1)
    if cur.rstrip('/') == target.rstrip('/'):
        return html, 'already'          # idempotent: a second build is a no-op, not a failure
    if '/idx/' not in cur:
        return None, 'canonical points outside /idx/: %s' % cur[:80]
    out = html[:tag.start(1)] + target + html[tag.end(1):]
    got = re.search(r'<link rel="canonical" href="([^"]*)"', out).group(1)
    if got != target:
        return None, 'rewrite did not read back'
    return out, 'rewritten'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build-dir', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    rows = [r for r in json.load(open(MAP, encoding='utf-8')) if r.get('canonical')]
    staged, failures, stats = [], [], {'rewritten': 0, 'already': 0}
    for r in rows:
        path = local_path(a.build_dir, r['idx'])
        if not os.path.exists(path):
            failures.append((r['idx'], 'file not in build: ' + path)); continue
        html = open(path, encoding='utf-8').read()
        out, status = patch(html, r['canonical'])
        if out is None:
            failures.append((r['idx'], status)); continue
        stats[status] = stats.get(status, 0) + 1
        if status == 'rewritten':
            staged.append((path, out))
    print('rows with a canonical: %d' % len(rows))
    print('rewritten: %d · already correct: %d · failures: %d' % (stats.get('rewritten', 0), stats.get('already', 0), len(failures)))
    if failures:
        print('\nSTOPPED — nothing was written. Failures:')
        for u, why in failures[:40]:
            print('  %s\n     %s' % (u, why))
        if len(failures) > 40:
            print('  ... and %d more' % (len(failures) - 40))
        return 1
    if a.dry_run:
        print('\ndry-run: clean, no file written')
        return 0
    for path, out in staged:
        open(path, 'w', encoding='utf-8').write(out)
    print('\nwritten: %d files' % len(staged))
    print('verify after deploy:  python3 verify_idx_canonical.py')
    return 0

if __name__ == '__main__':
    sys.exit(main())
