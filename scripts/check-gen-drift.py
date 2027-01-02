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
  ٣. «آخر تحديث للبيانات» = `sources_reviewed` في بيانات المواعيد، مش رقم مكتوب
     بالإيد ومش تاريخ كوميت الصفحة. الاسم بيقول هو بيقيس إيه: تاريخ الداتا.
  ٤. مفيش «آخر فحص»/«آخر تحديث» في المستقبل على أي صفحة مواعيد.

    python3 scripts/check-gen-drift.py
Exit 0 = الصفحة زي ما هي، Exit 1 = حد غيّر حاجة والرسالة بتقول إيه بالاسم.
"""
import glob, json, os, re, subprocess, sys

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


AR = '٠١٢٣٤٥٦٧٨٩'


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%s %s %s' % (str(d).translate(str.maketrans('0123456789', AR)),
                         MONTHS[m - 1],
                         str(y).translate(str.maketrans('0123456789', AR)))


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
    # السطر بيقيس الداتا مش الصفحة. المقارنة بالداتا (sources_reviewed) — لو اتقارن
    # بالكوميت، أي كوميت بيلمس الصفحة بيخلّيه غلط، والبوابة بتفضل حمرا على حاجة مش عيب.
    m = re.search(r'آخر تحديث للبيانات: <bdi dir="ltr">([^<]*)</bdi>', page)
    try:
        reviewed = json.load(open(os.path.join(ROOT, 'assets/data/dates-2027.json'),
                                  encoding='utf-8')).get('sources_reviewed')
    except Exception:
        reviewed = None
    if not m:
        problems.append('مفيش سطر «آخر تحديث للبيانات» على الصفحة — التاريخ اللي بيقول للزائر امتى اتغيّرت البيانات اختفى')
    elif not reviewed:
        problems.append('مفيش sources_reviewed في بيانات المواعيد — مفيش حاجة يتقاس عليها السطر')
    elif m.group(1).strip() != arabic_date(reviewed):
        problems.append('«آخر تحديث للبيانات» مكتوب «%s» والبيانات بتقول «%s» (sources_reviewed = %s)'
                        % (m.group(1).strip(), arabic_date(reviewed), reviewed))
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
    print('OK: /dates/ فيه بلوكاته، و«آخر تحديث للبيانات» = sources_reviewed، ومفيش تاريخ في المستقبل')
    return 0


if __name__ == '__main__':
    sys.exit(main())
