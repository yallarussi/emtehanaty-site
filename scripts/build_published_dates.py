#!/usr/bin/env python3
"""build_published_dates — datePublished على الصفحة من تاريخ حقيقي، مش من وقت البناء.

المكتب قاس ٨٠ صفحة (٤٠ مفهرسة + ٤٠ مرفوضة): **صفر** صفحة فيها `datePublished`.
ولمّا دخل جوجل ملقاش تاريخ نشر، بيعتمد على اللي شايفه — وده بيأخّر الفهرسة.

القاعدة:
  * تاريخ النشر = أول كوميت فيه المسار (`data/page-dates.json`).
  * صفحة ورقة (/w/) الورقة نفسها ليها سنة من المصدر (data/mirror-list.json) —
    بنستخدمها لو سنة صحيحة ومش بعد أول ظهور.
  * مفيش تاريخ = مفيش تاج. ممنوع يتحط وقت البناء أو تاريخ مخترع.

البيتكتب: مفتاح `datePublished` جوه الـJSON-LD الموجود (٢٢٧٣ صفحة عندها)، أو بلوك
`WebPage` جديد للصفحات اللي مفيهاش. بيتشغّل من deploy.yml على dist بعد توليد كل
الصفحات، فإعادة التوليد مش بتمسحه.

    python3 scripts/build_published_dates.py dist
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
YEAR = re.compile(r'^(19|20)\d\d$')


def load():
    dates = json.load(open(os.path.join(ROOT, 'data/page-dates.json'), encoding='utf-8'))['paths']
    years = {}
    f = os.path.join(ROOT, 'data/mirror-list.json')
    if os.path.isfile(f):
        for row in json.load(open(f, encoding='utf-8')):
            y = str(row.get('year', '') or '').strip()
            if row.get('page') and YEAR.match(y):
                years[row['page'].rstrip('/') + '/'] = y
    return dates, years


def expected(rel, dates, years):
    d = dates.get(rel)
    if not d:
        return None
    first = d['first']
    page = '/' + rel[:-len('index.html')] if rel.endswith('index.html') else '/' + rel
    y = years.get(page)
    if y and int(y) <= int(first[:4]):
        return y
    return first


def inject(html, value):
    blocks = list(LD.finditer(html))
    if blocks:
        m = blocks[0]
        try:
            obj = json.loads(m.group(2))
        except Exception:
            return None
        if not isinstance(obj, dict):
            return None
        obj.pop('datePublished', None)
        obj['datePublished'] = value
        new = m.group(1) + json.dumps(obj, ensure_ascii=False, separators=(', ', ': ')) + m.group(3)
        return html[:m.start()] + new + html[m.end():]
    block = ('<script type="application/ld+json">'
             + json.dumps({'@context': 'https://schema.org', '@type': 'WebPage', 'datePublished': value},
                          ensure_ascii=False)
             + '</script>')
    if '</head>' not in html:
        return None
    return html.replace('</head>', '  ' + block + '\n</head>', 1)


def main(root='dist'):
    dates, years = load()
    written, skipped_unknown, failed, paper_year = 0, 0, [], 0
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
            val = expected(rel, dates, years)
            if not val:
                skipped_unknown += 1
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8', errors='replace').read()
            new = inject(s, val)
            if new is None:
                failed.append(rel)
                continue
            if new != s:
                open(p, 'w', encoding='utf-8').write(new)
                written += 1
            if len(val) == 4:
                paper_year += 1
    print(json.dumps({'date_published_written': written, 'unknown_first_seen_no_tag': skipped_unknown,
                      'paper_year_used': paper_year, 'failed': len(failed)}, ensure_ascii=False))
    for rel in failed[:10]:
        print('  FAIL %s — مفيش JSON-LD سليم ومفيش مكان أحطه' % rel, file=sys.stderr)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
