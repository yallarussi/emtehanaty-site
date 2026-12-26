#!/usr/bin/env python3
"""بوابة بلوك «نفس المادة في سنين تانية».

البلوك بيتحسب من الصفحات نفسها: نفس المادة + نفس الصف + نفس نوع الملف + نفس المسار
(عادي/دمج)، والسنين التانية هي اللي بتحدد اللينكات. البوابة بتعيد نفس الحساب من
الـHTML المنشور وتقارن:

  ١. مفيش بلوك على صفحة مادتها سنة واحدة (الغياب أنضف من الفراغ).
  ٢. الصفحة اللي ليها سنين تانية فيها بلوك، وفيه لينك لكل سنة، ومفيش سنة زيادة.
  ٣. اللينك بيروح لأول ورقة في المجموعة عند السنة دي، واللي مكتوب هو السنة نفسها.
  ٤. الترتيب: البلوك فوق «ورق تاني من نفس المادة».

الاستثناء: العيوب اللي كانت موجودة قبل ٢٦ ديسمبر ٢٠٢٦ متسجّلة بالاسم في
data/year-block-exceptions.json بعدّاد مقيس. البوابة بتفشل على أي صفحة **مش** في
الاستثناء — يعني أي تراجع جديد أو ورقة جديدة بلا بلوك بتفشل النشر. والاستثناء
مبيتوسّعش لوحده: بيتكتب بـ--write-exceptions وبس، وبيبان في الـdiff بتاريخه وعدده.

    python3 scripts/gate_year_block.py dist
    python3 scripts/gate_year_block.py dist --write-exceptions   # بعد قياس، مش تلقائي
"""
import collections, glob, json, os, re, sys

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

bad = []          # (النوع, id, الرسالة)
with_block = 0
for f, p in sorted(pages.items()):
    block = re.search(r'<section class="years".*?</section>', p['t'], re.S)
    if not all([p['year'], p['subj'], p['grade'], p['typ']]):
        if block:
            bad.append(('no_data', p['id'], 'block on a page with no complete file data'))
        continue
    years = groups[(p['subj'], p['grade'], p['typ'], p['sn'])]
    expected = [(norm_year(y), sorted(years[y])[0]) for y in sorted(years) if y != p['year']]
    if not expected:
        if block:
            bad.append(('extra_block', p['id'], 'block on a page whose subject has one year'))
        continue
    with_block += 1
    if not block:
        bad.append(('missing_block', p['id'], 'no block, expected %d year(s)' % len(expected)))
        continue
    # السنة في اللينك متلفوفة في <bdi> على بعض الصفحات: البوابة بتقرا النص
    # المنشور زي ما هو، مش شكل واحد بعينه.
    got = [(norm_year(re.sub(r'<[^>]+>', '', y)), i) for i, y in
           re.findall(r'<li><a href="/w/([^/"]+)/">(.*?)</a></li>', block.group(0), re.S)]
    if got != expected:
        bad.append(('stale_links', p['id'], 'links are %s, expected %s' % (got, expected)))
        continue
    anchor = p['t'].find('<h2>ورق تاني من نفس المادة</h2>')
    if anchor >= 0 and p['t'].find('<section class="years"') > anchor:
        bad.append(('order', p['id'], 'block sits below the related papers'))

EXC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                       'data', 'year-block-exceptions.json')
write_exc = '--write-exceptions' in sys.argv

kinds = collections.Counter(k for k, _, _ in bad)
by_kind = collections.defaultdict(set)
for k, i, _ in bad:
    by_kind[k].add(i)

if write_exc:
    out = {
        'note': 'عيوب بلوك السنين الموجودة وقت القياس. البوابة بتفشل على أي صفحة مش '
                'مكتوبة هنا. الملف ده بيتكتب بـ--write-exceptions بعد قياس، مش لوحده.',
        'measured_at': '2026-12-26',
        'counts': {k: len(v) for k, v in sorted(by_kind.items())},
        'ids': {k: sorted(v) for k, v in sorted(by_kind.items())},
    }
    os.makedirs(os.path.dirname(EXC_PATH), exist_ok=True)
    json.dump(out, open(EXC_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print('wrote', EXC_PATH, out['counts'])

exc = {}
if os.path.exists(EXC_PATH):
    exc = json.load(open(EXC_PATH, encoding='utf-8')).get('ids', {})
allowed = {k: set(v) for k, v in exc.items()}

new = [b for b in bad if b[1] not in allowed.get(b[0], set())]
exempt = [b for b in bad if b[1] in allowed.get(b[0], set())]
stale = sorted({i for k, ids in allowed.items() for i in ids} - {b[1] for b in bad})

print('paper pages: %d | with a years block: %d | problems: %d | exempt: %d | new: %d'
      % (len(pages), with_block, len(bad), len(exempt), len(new)))
print('by kind: %s' % dict(sorted(kinds.items())))
if exempt:
    print('exempt by kind: %s' % dict(sorted(collections.Counter(k for k, _, _ in exempt).items())))
if stale:
    print('NOTE: %d exception entries no longer fail — شيلهم من الملف: %s'
          % (len(stale), ', '.join(stale[:8])))
for k, i, m in new[:20]:
    print('  - %s: %s' % (i, m))
if new:
    print('FAIL: %d page(s) outside the recorded exception' % len(new))
    sys.exit(1)
print('OK: مفيش عيب جديد برّه الاستثناء المسجّل (%d مسجّل)' % len(exempt))
