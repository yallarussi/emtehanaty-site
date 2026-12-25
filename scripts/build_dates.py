#!/usr/bin/env python3
"""تاريخ «آخر فحص» على صفحة المواعيد بيتولّد من الـJSON، مش مكتوب بالإيد.

الصفحة كانت بتوصل من المكتب بتاريخ مكتوب جوّاها. لو المصدر اتحدّث والتاريخ فضل
زي ما هو، الصفحة بتكدب على الزائر — والتاريخ اللي بيكدب أسوأ من مفيش تاريخ.

    python3 scripts/build_dates.py            # يحدّث dates/index.html من الـJSON
    python3 scripts/build_dates.py --check    # يفشل لو الاتنين مش متطابقين
"""
import json, re, sys

JSON_PATH = 'assets/data/dates-2027.json'
GOVS_PATH = 'assets/data/dates-govs.json'
AR = '٠١٢٣٤٥٦٧٨٩'


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def counter_from_data():
    """العدّاد بيتحسب من data/dates-govs.json، مش مكتوب في الـHTML.

    أول محافظة تعلن بكرة بتتغيّر في الملف، والعدّاد بيتولّد صح في البناء.
    """
    govs = json.load(open(GOVS_PATH, encoding='utf-8'))['governorates']
    total = len(govs)
    on = [g for g in govs if g['class'] != 'waiting']
    kinds = {'official': 0, 'statement': 0, 'news': 0}
    for g in on:
        kinds[g['class']] = kinds.get(g['class'], 0) + 1
    waiting = [g['name'] for g in govs if g['class'] == 'waiting']
    return total, len(on), kinds['official'], kinds['statement'], kinds['news'], waiting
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
    total, on, official, statement, news, waiting = counter_from_data()
    pat = re.compile(r'[٠-٩0-9]+ محافظة، <b>[٠-٩0-9]+ أعلنت</b>: <b>[٠-٩0-9]+</b> عندهم <b>جدول رسمي</b>.*?<b>[٠-٩0-9]+</b> عندهم <b>بيان أو تغطية صحفية</b>.*?<b>[٠-٩0-9]+</b> عندهم <b>خبر اعتماد</b>', re.S)
    def repl(m):
        return '%s محافظة، <b>%s أعلنت</b>: <b>%s</b> عندهم <b>جدول رسمي</b>' % (ar(total), ar(on), ar(official))
    # الجزء اللي بعد كده من الجملة بيتساب زي ما هو (النص) — الأرقام بس هي اللي بتتغيّر
    m = pat.search(out)
    if not m:
        print('FAIL: العدّاد مش موجود في %s' % PAGE)
        return 1
    seg = m.group(0)
    spans = [(x.start(), x.end()) for x in re.finditer(r'[٠-٩0-9]+', seg)]
    if len(spans) >= 5:
        # الاستبدال بالمكان، مش بالنص: «٢٧» بتتكرر في الجملة، والاستبدال النصي بيحط الرقم في الخانة الغلط
        seg2 = seg
        for (a, b), new in sorted(zip(spans[:5], [ar(total), ar(on), ar(official), ar(statement), ar(news)]), reverse=True):
            seg2 = seg2[:a] + new + seg2[b:]
        out = out.replace(seg, seg2)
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
