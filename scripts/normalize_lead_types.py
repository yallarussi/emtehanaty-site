#!/usr/bin/env python3
"""normalize_lead_types — نوع أول امتحان في سطر الـlead بيتولّد من البيانات.

القاعدة (٢٨ ديسمبر): تاريخ بلا نوع ممنوع. الأنواع خمسة مقفولة:
  أساسية · مستوى رفيع · المواد غير المضافة للمجموع · مكفوفين · صم

النوع بيتحدد من الصف اللي تاريخه = `lead_date` في `data/gov/all-blocks.csv`،
ومش بيتكتب في الـHTML. أي صف نوعه مش في الخمسة = خطأ بيتطبع هنا والبوابة بتفشل.

    python3 scripts/normalize_lead_types.py          # تقرير
    python3 scripts/normalize_lead_types.py --apply  # كتابة
"""
import csv, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TYPES = ('أساسية', 'مستوى رفيع', 'المواد غير المضافة للمجموع', 'مكفوفين', 'صم', 'نوع الامتحان مش مذكور في المصدر')
VARIANTS = ('ما تضافش', 'ما بتتضافش', 'ما تضاف', 'غير المضافة', 'خارج المجموع')


def kind(row):
    t = (row.get('section_title') or '') + ' ' + (row.get('label') or '')
    if 'نوع الامتحان مش مذكور في المصدر' in t:
        return 'نوع الامتحان مش مذكور في المصدر'
    if 'مكفوفين' in t:
        return 'مكفوفين'
    if 'صم' in t or 'ضعاف السمع' in t:
        return 'صم'
    if 'مستوى رفيع' in t or 'المستوى الرفيع' in t:
        return 'مستوى رفيع'
    if any(v in t for v in VARIANTS):
        return 'المواد غير المضافة للمجموع'
    return 'أساسية'


def main(argv):
    apply_ = '--apply' in argv
    blocks = list(csv.DictReader(open(os.path.join(ROOT, 'data/gov/all-blocks.csv'), encoding='utf-8-sig')))
    by = defaultdict(list)
    for r in blocks:
        if r.get('date_from'):
            by[r['governorate_slug']].append(r)
    path = os.path.join(ROOT, 'data/gov/lead.csv')
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    fields = list(rows[0].keys())
    changed, unknown = [], []
    for r in rows:
        d = r.get('lead_date') or ''
        match = [x for x in by.get(r['slug'], []) if x['date_from'] == d]
        if not match:
            continue
        k = kind(match[0])
        if k not in TYPES:
            unknown.append((r['slug'], k))
        line = r['one_line']
        if any(t in line for t in TYPES) or any(v in line for v in VARIANTS):
            continue
        # بنحط النوع بعد أول تاريخ في السطر، قبل أي شرح تاني
        m = re.search(r'(\d{4})', line)
        if not m:
            continue
        new = line.replace('—', '— %s ·' % k, 1) if '—' in line else line.rstrip('.') + ' — %s.' % k
        changed.append((r['slug'], k, new[:100]))
        r['one_line'] = new
    for slug, k, t in changed:
        print('  %s — النوع: %s · %s' % (slug, k, t))
    if unknown:
        print('FAIL: أنواع مش في القايمة: %s' % unknown, file=sys.stderr)
        return 2
    if apply_ and changed:
        with open(path, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print('%s: %d سطر اتغيّر' % ('اتكتب' if apply_ else 'تقرير', len(changed)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
