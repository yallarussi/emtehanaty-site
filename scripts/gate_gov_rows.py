#!/usr/bin/env python3
"""بوابة صفوف المحافظات: صف مش بيتشال من الهايب ولا من صفحة المحافظة في صمت.

العيب اللي بيمنعه (٢٧ ديسمبر ٢٠٢٦): إعادة توليد الهايب من `data/gov/all-blocks.csv`
شالت صفوف كانت مكتوبة في الـHTML بس ومش في الـCSV — الغربية «المواد اللي ما تضافش
للمجموع (كل صفوف النقل) الأحد ٣ يناير»، والإسماعيلية صفين. الصفحة بقت بتقول
٤ يناير والصف اللي بيقول ٣ يناير اختفى.

القاعدة: `data/gov/all-blocks.csv` هو المصدر الوحيد، والعدّاد محفوظ في
`data/gov-row-baseline.json` بعد آخر استرجاع. البوابة بتفشل لو:
  ١. عدد صفوف محافظة على الهايب قلّ عن الأساس.
  ٢. عدد صفوف محافظة على صفحتها قلّ عن الأساس.
  ٣. المصدر فيه لمحافظة صفوف أكتر من صفوف الهايب (والهايب بيعرض جدول لها).

    python3 scripts/gate_gov_rows.py dist [--write-baseline]
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, 'data', 'gov', 'all-blocks.csv')
BASE = os.path.join(ROOT, 'data', 'gov-row-baseline.json')


def hub_rows(root):
    hub = open(os.path.join(root, 'dates', 'index.html'), encoding='utf-8').read()
    idx = [(m.start(), m.group(1)) for m in re.finditer(r'<h2 id="([a-z]+)"', hub)]
    out = {}
    for i, (pos, slug) in enumerate(idx):
        end = idx[i + 1][0] if i + 1 < len(idx) else len(hub)
        body = hub[pos:end]
        out[slug] = len(re.findall(r'<tr[ >]', body)) - len(re.findall(r'<th[ >]', body))
    return out


def page_rows(root, slug):
    p = os.path.join(root, 'dates', 'gov', slug, 'index.html')
    if not os.path.exists(p):
        return None
    s = open(p, encoding='utf-8').read()
    return len(re.findall(r'<tr[ >]', s)) - len(re.findall(r'<th[ >]', s))


def csv_rows():
    out = {}
    for r in csv.DictReader(open(CSV_PATH, encoding='utf-8-sig')):
        out[r['governorate_slug']] = out.get(r['governorate_slug'], 0) + 1
    return out


def main(root, write):
    hub, src = hub_rows(root), csv_rows()
    pages = {s: page_rows(root, s) for s in hub}
    if write:
        json.dump({'measured_at': '2026-12-27',
                   'note': 'عدّاد صفوف كل محافظة على الهايب وصفحتها بعد استرجاع صفوف ٢٧ ديسمبر. أي نقص بعد كده = صف اتشال.',
                   'hub': hub, 'page': {k: v for k, v in pages.items() if v is not None},
                   'source': src}, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('baseline written:', len(hub), 'governorates')
        return 0
    warn = '--warn' in sys.argv
    if not os.path.exists(BASE):
        print('WARN (بلا أساس): محافظات %d · صفوف المصدر %d · مفيش أساس لسه — البوابة بتحذّر مش بتفشل'
              % (len(hub), sum(src.values())))
        return 0
    base = json.load(open(BASE, encoding='utf-8'))
    drops, short = [], []
    for slug, n in base['hub'].items():
        if hub.get(slug, 0) < n:
            drops.append(('hub', slug, n, hub.get(slug, 0)))
    for slug, n in base['page'].items():
        cur = pages.get(slug)
        if cur is not None and cur < n:
            drops.append(('page', slug, n, cur))
    for slug, c in src.items():
        if hub.get(slug, 0) and hub[slug] < c:
            short.append((slug, c, hub[slug]))
    print('محافظات: %d · صفوف المصدر: %d · نقص عن الأساس: %d · المصدر أكتر من الهايب: %d'
          % (len(hub), sum(src.values()), len(drops), len(short)))
    for d in drops[:8]:
        print('   نقص:', d)
    for s in short[:8]:
        print('   المصدر أكتر من الهايب:', s)
    if drops or short:
        if warn:
            print('WARN (وضع تحذير — مش بيفشل النشر لحد ما الصفوف تتراجع واحد واحد)')
            return 0
        print('FAIL: صف محافظة اتشال أو مش منشور')
        return 1
    print('OK: صفوف المحافظات زي أساسها، وكل صف في المصدر ظاهر على الهايب')
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(args[0] if args else 'dist', '--write-baseline' in sys.argv))
