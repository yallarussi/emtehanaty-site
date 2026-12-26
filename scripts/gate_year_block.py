#!/usr/bin/env python3
"""بوابة بلوك «نفس المادة في سنين تانية».

البلوك بيتحسب من الصفحات نفسها: نفس المادة + نفس الصف + نفس نوع الملف + نفس المسار
(عادي/دمج)، والسنين التانية هي اللي بتحدد اللينكات. البوابة بتعيد نفس الحساب من
الـHTML المنشور وتقارن:

  ١. مفيش بلوك على صفحة مادتها سنة واحدة (الغياب أنضف من الفراغ).
  ٢. الصفحة اللي ليها سنين تانية فيها بلوك، وفيه لينك لكل سنة، ومفيش سنة زيادة.
  ٣. اللينك بيروح لأول ورقة في المجموعة عند السنة دي، واللي مكتوب هو السنة نفسها.
  ٤. الترتيب: البلوك فوق «ورق تاني من نفس المادة».

    python3 scripts/gate_year_block.py dist
"""
import os, re, sys, glob, collections

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}


def norm_year(y):
    """السنة بتتكتب بصيغتين على الموقع: 2016-2017 و2016/2017. نفس السنة."""
    return (y or '').replace('/', '-').strip()


def cell(t, label):
    m = re.search(r'<tr><th>%s</th><td>(.*?)</td></tr>' % label, t, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else None


pages = {}
for f in glob.glob(os.path.join(root, 'w', '*', 'index.html')):
    t = open(f, encoding='utf-8', errors='replace').read()
    pages[f] = dict(t=t, id=f.split(os.sep)[-2], year=cell(t, 'العام الدراسي'),
                    subj=cell(t, 'المادة'), grade=cell(t, 'الصف'),
                    typ=cell(t, 'نوع الملف'), sn='/special-needs/' in t)

groups = collections.defaultdict(lambda: collections.defaultdict(list))
for f, p in pages.items():
    if all([p['year'], p['subj'], p['grade'], p['typ']]):
        groups[(p['subj'], p['grade'], p['typ'], p['sn'])][p['year']].append(p['id'])

bad = []
with_block = 0
for f, p in sorted(pages.items()):
    block = re.search(r'<section class="years".*?</section>', p['t'], re.S)
    if not all([p['year'], p['subj'], p['grade'], p['typ']]):
        if block:
            bad.append('%s: block on a page with no complete file data' % p['id'])
        continue
    years = groups[(p['subj'], p['grade'], p['typ'], p['sn'])]
    expected = [(norm_year(y), sorted(years[y])[0]) for y in sorted(years) if y != p['year']]
    if not expected:
        if block:
            bad.append('%s: block on a page whose subject has one year' % p['id'])
        continue
    with_block += 1
    if not block:
        bad.append('%s: no block, expected %d year(s)' % (p['id'], len(expected)))
        continue
    # السنة في اللينك متلفوفة في <bdi> على بعض الصفحات: البوابة بتقرا النص
    # المنشور زي ما هو، مش شكل واحد بعينه.
    got = [(norm_year(re.sub(r'<[^>]+>', '', y)), i) for i, y in
           re.findall(r'<li><a href="/w/([^/"]+)/">(.*?)</a></li>', block.group(0), re.S)]
    if got != expected:
        bad.append('%s: links are %s, expected %s' % (p['id'], got, expected))
        continue
    anchor = p['t'].find('<h2>ورق تاني من نفس المادة</h2>')
    if anchor >= 0 and p['t'].find('<section class="years"') > anchor:
        bad.append('%s: block sits below the related papers' % p['id'])

print('paper pages: %d | with a years block: %d | problems: %d' % (len(pages), with_block, len(bad)))
for b in bad[:20]:
    print('  -', b)
if bad:
    print('FAIL: the years block does not match the papers it links')
    sys.exit(1)
print('OK: every page links exactly the other years of its own subject, and nothing else')
