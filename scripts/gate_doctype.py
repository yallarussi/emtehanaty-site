#!/usr/bin/env python3
"""A page may only claim a file type that a verified map gives it.

    python3 scripts/gate_doctype.py <site-dir>

Unknown is allowed and must be written as "ورقة". Anything else has to be in
data/doctype-verified.json, which is built from header reads only — never from a
file name or an archive label. A default of "ورقة امتحان" is how three wrong
labels reached the site today.
"""
import json, os, re, sys

KNOWN = {'ورقة'}
def main(root):
    here = os.path.dirname(os.path.abspath(__file__))
    verified = json.load(open(os.path.join(here, '..', 'data', 'doctype-verified.json'), encoding='utf-8'))
    bad = []
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        if not m: continue
        t = m.group(1).strip()
        want = verified.get('/w/%s' % d)
        if want is None and t not in KNOWN:
            bad.append((d, t, 'no verified source'))
        elif want is not None and t != want:
            bad.append((d, t, 'map says %s' % want))
    if bad:
        print('FAIL: %d pages claim a type they cannot prove' % len(bad))
        for d, t, why in bad[:10]:
            print('  /w/%s/  "%s"  (%s)' % (d, t, why))
        return 1
    print('OK: every claimed file type has a verified source (%d verified pages)' % len(verified))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
