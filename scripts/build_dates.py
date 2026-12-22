#!/usr/bin/env python3
"""تاريخ «آخر فحص» على صفحة المواعيد بيتولّد من الـJSON، مش مكتوب بالإيد.

الصفحة كانت بتوصل من المكتب بتاريخ مكتوب جوّاها. لو المصدر اتحدّث والتاريخ فضل
زي ما هو، الصفحة بتكدب على الزائر — والتاريخ اللي بيكدب أسوأ من مفيش تاريخ.

    python3 scripts/build_dates.py            # يحدّث dates/index.html من الـJSON
    python3 scripts/build_dates.py --check    # يفشل لو الاتنين مش متطابقين
"""
import json, re, sys

JSON_PATH = 'assets/data/dates-2027.json'
PAGE = 'dates/index.html'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%d %s %d' % (d, MONTHS[m - 1], y)


def main(argv):
    data = json.load(open(JSON_PATH, encoding='utf-8'))
    iso = data.get('last_checked') or data.get('generated')
    if not iso:
        print('FAIL: no last_checked in %s' % JSON_PATH)
        return 1
    want = arabic_date(iso)
    short = want.rsplit(' ', 1)[0]          # «22 ديسمبر» بلا السنة، للوصف
    s = open(PAGE, encoding='utf-8').read()
    out = s
    # سطر «آخر فحص» الظاهر
    out = re.sub(r'(آخر فحص: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), out)
    # الوصف في الميتا الثلاثة (description / og / twitter)
    out = re.sub(r'(محدّث )\d+ [ء-ي]+', lambda m: m.group(1) + short, out)
    if '--check' in argv:
        if out != s:
            print('FAIL: %s is not generated from %s (would be «%s»)' % (PAGE, JSON_PATH, want))
            return 1
        print('OK: the page date matches %s («%s»)' % (JSON_PATH, want))
        return 0
    if out != s:
        open(PAGE, 'w', encoding='utf-8').write(out)
        print('updated %s to «%s»' % (PAGE, want))
    else:
        print('already «%s»' % want)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
