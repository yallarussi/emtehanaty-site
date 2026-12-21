#!/usr/bin/env python3
"""بوابة العناوين: بتحمل المادة · بتنتهي بالبراند · مفيش تكرار جديد.

التكرار الموجود قبل البوابة مسجّل في scripts/title-baseline.txt: بيتطبع كل
تشغيل كرقم متتبَّع، ومش بيمنع. أي تكرار جديد — أو صفحة عنوانها مبيحملش
مادتها ومالهاش في الباسلاين — بيمنع.

    python3 scripts/gate_titles.py <site-dir>
"""
import collections, os, re, sys

from plan_titles import BRAND, field_of
from subject_canon import contains

CAP = 75


def main(root):
    here = os.path.dirname(os.path.abspath(__file__))
    base = set()
    bp = os.path.join(here, 'title-baseline.txt')
    if os.path.exists(bp):
        base = {l.strip() for l in open(bp, encoding='utf-8') if l.strip()}

    # صفحة بترد ٣٠١ لصفحة تانية مش صفحة: عنوانها مش بيوصل لحد.
    # مسموح بس اللي في redirect-exempt.txt وبسبب مكتوب.
    gone = set()
    ex = os.path.join(here, 'redirect-exempt.txt')
    exempt = set()
    if os.path.exists(ex):
        for line in open(ex, encoding='utf-8'):
            line = line.split('#')[0].strip()
            if line:
                exempt.add(line.split()[0])
    rp = os.path.join(root, '_redirects')
    if os.path.exists(rp):
        for line in open(rp, encoding='utf-8'):
            p = line.split()
            if len(p) >= 2 and p[0].startswith('/w/'):
                gone.add(p[0].strip('/').split('/')[-1])
    bad = collections.defaultdict(list)
    tracked = collections.defaultdict(list)
    titles = collections.defaultdict(list)
    over = []

    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p):
            continue
        if d in gone:
            if d not in exempt:
                bad['redirects away'].append((d, ''))
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        field = field_of(s)
        if not t or not field:
            bad['no title or field'].append((d, ''))
            continue
        title = t.group(1).strip()
        titles[title].append(d)
        bucket = tracked if d in base else bad
        if not title.endswith(BRAND.strip()):
            bucket['no brand'].append((d, title[:60]))
        plain = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', title).strip()
        if not contains(plain, field):
            bucket['subject missing'].append((d, title[:60], field[:40]))
        if len(plain) > CAP:
            over.append((d, len(plain)))

    for title, dirs in titles.items():
        if len(dirs) < 2:
            continue
        if all(x in base for x in dirs):
            tracked['duplicate'].append((title[:60], len(dirs)))
        else:
            bad['duplicate'].append((title[:60], dirs[:3]))

    tcount = sum(len(v) for v in tracked.values())
    if tcount:
        print('tracked: %d known title issue(s) in the baseline — not blocking' % tcount)
    if over:
        print('note: %d title(s) over %d chars (target, not a blocker)' % (len(over), CAP))
    total = sum(len(v) for v in bad.values())
    if not total:
        print('OK: كل عنوان جديد بيحمل مادته، بينتهي بالبراند، ومفيش تكرار جديد')
        return 0
    print('FAIL: %d new' % total)
    for k, v in bad.items():
        if not v:
            continue
        print('  %s: %d' % (k, len(v)))
        for x in v[:6]:
            print('    ', x)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
