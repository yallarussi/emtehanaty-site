#!/usr/bin/env python3
"""بوابة لينك السنة: كل ورقة على صفحات السنين لازم صف «العام الدراسي» فيها يبقى لينك على سنتها هي."""
import re, sys, os, glob, collections

YEARS = {'2016-2017', '2017-2018', '2018-2019', '2019', '2019-2020', '2022', '2022-2023'}
root = sys.argv[1] if len(sys.argv) > 1 else '.'
allow_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known-bad-year-rows.txt')
allow = set()
if os.path.exists(allow_path):
    for line in open(allow_path, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line:
            allow.add(line)

row_rx = re.compile(r'<th>العام الدراسي</th><td><bdi dir="ltr">(.*?)</bdi></td>', re.S)
link_rx = re.compile(r'<a href="/year/([^"]+)/">([^<]+)</a>')

# كل ورقة معروضة على صفحة سنة
cards = []
for p in sorted(glob.glob(os.path.join(root, 'year', '*', 'index.html'))):
    t = open(p, encoding='utf-8').read()
    for m in re.finditer(r'<li class="file"><a class="file-t" href="(/w/[^"]+)"', t):
        cards.append(m.group(1).strip('/').split('/')[-1])
cards = list(dict.fromkeys(cards))

bad, ok, allowed = [], 0, 0
for wid in cards:
    f = os.path.join(root, 'w', wid, 'index.html')
    if not os.path.exists(f):
        bad.append('%s: page missing' % wid); continue
    t = open(f, encoding='utf-8').read()
    m = row_rx.search(t)
    if not m:
        bad.append('%s: no <th>العام الدراسي</th> row' % wid); continue
    inner = m.group(1)
    plain = re.sub(r'<[^>]+>', '', inner).strip()
    lm = link_rx.search(inner)
    if plain in YEARS:
        if not lm:
            bad.append('%s: year %s is not linked' % (wid, plain))
        elif lm.group(1) != plain:
            bad.append('%s: link goes to %s but the row says %s' % (wid, lm.group(1), plain))
        else:
            ok += 1
    else:
        # سنة برّه السبعة: الورقة نفسها فيها عيب بيانات، مش اللينك
        if wid in allow:
            allowed += 1
        else:
            bad.append('%s: year row says %s, which is not one of the seven' % (wid, plain))

# وأي لينك سنة في أي صفحة ورقة لازم يطابق صفّه
mismatched = 0
for f in glob.glob(os.path.join(root, 'w', '*', 'index.html')):
    t = open(f, encoding='utf-8').read()
    m = row_rx.search(t)
    if not m: continue
    lm = link_rx.search(m.group(1))
    if lm and lm.group(1) != re.sub(r'<[^>]+>', '', m.group(1)).strip():
        mismatched += 1
if mismatched:
    bad.append('%d pages have a year link that does not match their own row' % mismatched)

print('papers on year pages: %d, linked and matching: %d, allowlisted known-bad: %d' % (len(cards), ok, allowed))
if bad:
    print('FAIL:')
    for b in bad[:40]:
        print('  -', b)
    if len(bad) > 40:
        print('  ... and %d more' % (len(bad) - 40))
    sys.exit(1)
print('OK: every paper on a year page links its own year from its own table row')
