#!/usr/bin/env python3
"""check-gen-drift — البوابة اليومية على /dates/ بعد ما المولّد اتجمّد.

كانت بتقارن صفحات /dates/gov/ بمخرَج build_gov_all. المقارنة دي اتشالت ٣١ ديسمبر ٢٠٢٦
لأن المولّد اتجمّد: الصفحات الحيّة أغنى منه (صور مستندات وصفوف وقسم كامل مش في المولّد)،
وكانت بتفشل كل يوم على ١٩ صفحة من غير إن حد يقدر يعمل حاجة. القياس وقت التجميد:
البحيرة ١ صورة · القليوبية ١ صورة + ٧ صفوف + قسم «المرحلة الابتدائية — تغطية صحفية» ·
المنيا ٥ صور — كلهم على اللايف ومش في المولّد.

اللي بتفحصه دلوقتي — /dates/index.html:
  ١. بلوك «جداول الصفوف» (٨ لينكات /dates/<صف>/) لسه موجود. المولّد مش بيعرفه.
  ٢. بانر ١٩ يناير لسه موجود.
  ٣. «آخر تحديث» = آخر كوميت لمس الصفحة (من git)، مش رقم مكتوب بالإيد.
  ٤. مفيش «آخر فحص»/«آخر تحديث» في المستقبل على أي صفحة مواعيد.

    python3 scripts/check-gen-drift.py
Exit 0 = الصفحة زي ما هي، Exit 1 = حد غيّر حاجة والرسالة بتقول إيه بالاسم.
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATES = os.path.join(ROOT, 'dates', 'index.html')

# بلوكات بتتضاف على /dates/ بالإيد بعد التوليد، ومفيش مولّد شغّال بيطلّعها.
HAND_BLOCKS = [
    ('بلوك جداول الصفوف (٨ لينكات /dates/<صف>/)',
     ['href="/dates/p1-p3/"', 'href="/dates/p4/"', 'href="/dates/g5p-g6p/"',
      'href="/dates/g1p/"', 'href="/dates/g2p/"', 'href="/dates/g3p/"',
      'href="/dates/g1s/"', 'href="/dates/g2s/"']),
    ('بانر ١٩ يناير', ['href="/dates/19jan/"']),
]
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%d %s %d' % (d, MONTHS[m - 1], y)


def iso_of(day, rest):
    """«31 ديسمبر 2026» → 2026-12-31، وأي حاجة مش مفهومة → None."""
    try:
        parts = rest.split()
        return '%04d-%02d-%02d' % (int(parts[-1]), MONTHS.index(' '.join(parts[:-1])) + 1, int(day))
    except Exception:
        return None


def git_date(path):
    return subprocess.run(['git', 'log', '-1', '--format=%ad', '--date=format:%Y-%m-%d', '--', path],
                          cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    if not os.path.isfile(DATES):
        print('FAIL check-gen-drift: /dates/index.html مش موجود')
        return 1
    page = open(DATES, encoding='utf-8').read()
    problems = []
    for name, marks in HAND_BLOCKS:
        missing = [m for m in marks if m not in page]
        if missing:
            problems.append('%s — ناقص: %s' % (name, ', '.join(missing[:3])))
    m = re.search(r'آخر تحديث: <bdi dir="ltr">([^<]*)</bdi>', page)
    if not m:
        problems.append('مفيش «آخر تحديث» على الصفحة — التاريخ اللي بيقول للزائر امتى اتعدّلت اختفى')
    else:
        last = git_date(DATES)
        if last and m.group(1).strip() != arabic_date(last):
            problems.append('«آخر تحديث» مكتوب «%s» وآخر كوميت للصفحة %s — لازم «%s»'
                            % (m.group(1).strip(), last, arabic_date(last)))
    today = git_date('.') or '9999-12-31'
    for f in sorted(glob.glob(os.path.join(ROOT, 'dates', '**', 'index.html'), recursive=True)):
        t = open(f, encoding='utf-8').read()
        for mm in re.finditer(r'آخر (فحص|تحديث): <bdi dir="ltr">(\d+) ([^<]*)</bdi>', t):
            iso = iso_of(mm.group(2), mm.group(3))
            if iso and iso > today:
                problems.append('%s: «آخر %s» في المستقبل (%s)'
                                % (os.path.relpath(f, ROOT), mm.group(1), iso))
    if problems:
        print('FAIL check-gen-drift: /dates/index.html مش زي اللي المفروض')
        for x in problems:
            print('  - %s' % x)
        print('  البلوكات دي بتتضاف بعد التوليد — إعادة كتابة الصفحة بتمسحها.')
        return 1
    print('OK: /dates/ فيه بلوكاته، و«آخر تحديث» = آخر كوميت للصفحة، ومفيش تاريخ في المستقبل')
    return 0


if __name__ == '__main__':
    sys.exit(main())
