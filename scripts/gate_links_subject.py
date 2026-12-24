#!/usr/bin/env python3
"""كارت الملف لازم يقول مادة الملف الحقيقي، مش مادة الصفحة اللي هو معروض عليها.

العيب اللي البوابة دي بتمنعه عاش على ١٧ صفحة مادة × ٦ كروت: كارت مكتوب عليه
«النموذج الاسترشادي الأول — اللغة العربية» وبيفتح ملف الدراسات الاجتماعية.
الصفحة كانت شغالة، والكارت كان شكله سليم — الغلط في العلاقة بين العنوان والملف.

    python3 scripts/gate_links_subject.py dist
"""
import glob
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'


def clean(x):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()


def norm(x):
    """اسم المادة من غير الجزء اللي بعده شرطة (اسم الصف) ومن غير «بالصف»."""
    x = (x or '').split('—')[0]
    x = x.replace('بالصف', ' ').replace('  ', ' ')
    # «اللغة الإنجليزية-لغة أجنبية أولى» و«اللغة الإنجليزية» مادة واحدة
    x = re.sub(r'\s*[-–]?\s*لغة أجنبية (أولى|ثانية|ثالثة)', '', x)
    x = re.sub(r'\s+', ' ', x).strip(' -–')
    return x


def file_subject(pid):
    p = os.path.join(root, 'w', pid, 'index.html')
    try:
        s = open(p, encoding='utf-8').read()
    except OSError:
        return None
    m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
    return clean(m.group(1)) if m else None


EXEMPT = set()
try:
    for line in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts/subject-card-exempt.txt'), encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            EXEMPT.add(line)
except OSError:
    pass

SUBJECTS = set()
for f in glob.glob(os.path.join(root, 'w', '*', 'index.html')):
    _s = open(f, encoding='utf-8').read()
    _m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', _s, re.S)
    if _m:
        SUBJECTS.add(clean(_m.group(1)))

CARD = re.compile(r'<div class="file">\s*<a class="file-t" href="/w/([^/]+)/">(.*?)</a>', re.S)
bad = []
other = []
pages = cards = 0
for h in sorted(glob.glob(os.path.join(root, 'g', '*', '*', 'index.html'))):
    s = open(h, encoding='utf-8').read()
    m = re.search(r'<h1>(.*?)</h1>', s, re.S)
    if not m:
        continue
    hub_name = clean(m.group(1))
    hub = norm(hub_name)
    pages += 1
    for pid, title in CARD.findall(s):
        cards += 1
        t = clean(title)
        real = file_subject(pid)
        rel = '/' + os.path.relpath(h, root).replace(os.sep, '/').replace('/index.html', '/')
        if real is None:
            bad.append((rel, t[:70], pid, 'مادة الملف مش معروفة'))
            continue
        # كارت ملفه مادة تانية على صفحة مادة واحدة = فشل. الاستثناءات المكتوبة في
        # scripts/subject-card-exempt.txt (صفحات تجميع، وفروق تسمية لنفس المادة).
        # صفحات المسار («تقييمات المسار …») مستثناة لأنها بتحمل مواد مختلفة بقصد.
        if norm(real) not in hub and hub not in norm(real):
            if hub_name.startswith('تقييمات') or rel in EXEMPT:
                other.append((rel, t[:70], real))
            else:
                bad.append((rel, t[:70], pid, 'الملف مادته %s — مش مادة الصفحة' % real))
        # ولو العنوان بيسند الكارت لمادة صريحة، لازم تكون مادة الملف نفسه
        for seg in [x.strip() for x in t.split('—')[1:]]:
            claim = seg.split('·')[0].strip()
            if claim and claim in SUBJECTS and norm(claim) != norm(real):
                bad.append((rel, t[:70], pid, 'العنوان بيقول %s والملف مادته %s' % (claim, real)))

print('صفحات مواد: %d · كروت ملفات: %d · كروت عنوانها بيقول مادة والملف مادة تانية: %d' % (pages, cards, len(bad)))
print('للعلم (مش فشل): %d كارت على صفحة مادة تانية — محتاج قرار: %s' % (
    len(other), ' · '.join(sorted({o[2] for o in other}))[:200]))
if bad:
    for rel, t, pid, why in bad[:15]:
        print('  %-38s %-52s %s' % (rel, t, why))
    print('FAIL: كارت عنوانه بيقول مادة والملف بتاعه مادة تانية')
    sys.exit(1)
print('OK: كل كارت بيقول مادة ملفه، وكل ملف على صفحة مادته')
