#!/usr/bin/env python3
"""يصلّح صف «العام الدراسي» في صفحة الورقة.

    python3 fix_paper_year_row.py <مجلد صفحات /w/>           # عرض بس
    python3 fix_paper_year_row.py <مجلد صفحات /w/> --write    # كتابة

بيعمل حاجتين، وبس، جوه الصف ده:
  ١. القيمة تبقى المدى الكامل من الـchip (الـchip هو المصدر، مش حاجة تتقص).
  ٢. القيمة نفسها تبقى لينك لصفحة السنة: <a href="/year/<السنة>/">.

مش بيلمس `span.meta` ولا أي بلوك تاني. الورقة اللي مفيهاش سنة خالص بتتساب زي ما هي.
"""
import sys, os, re

CHIP = re.compile(r'<li class="chip"><bdi dir="ltr">(\d{4}(?:-\d{4})?)</bdi></li>')
ROW = re.compile(r'(<tr><th>العام الدراسي</th><td>)(.*?)(</td></tr>)', re.S)
CELL_TEXT = re.compile(r'>([^<>]*)<')
CELL_LINK = re.compile(r'<a[^>]+href="([^"]+)"')
YEAR = re.compile(r'^\d{4}(-\d{4})?$')


def fix(html):
    chips = CHIP.findall(html)
    chip = chips[0] if chips else ''
    m = ROW.search(html)
    if not m:
        return html, None
    cell = m.group(2)
    value = ''.join(CELL_TEXT.findall(cell)).strip()
    year = chip if (chip and YEAR.match(chip)) else value
    if not year or not YEAR.match(year):
        return html, None
    want = '<bdi dir="ltr"><a href="/year/%s/">%s</a></bdi>' % (year, year)
    if cell.strip() == want:
        return html, None
    new = m.group(1) + want + m.group(3)
    return html[:m.start()] + new + html[m.end():], (value or '(فاضي)', year)


def main(argv):
    target = argv[0]
    write = '--write' in argv
    n = 0
    for f in sorted(os.listdir(target)):
        if not f.endswith('.html'):
            continue
        p = os.path.join(target, f)
        html = open(p, encoding='utf-8', errors='replace').read()
        new, change = fix(html)
        if change:
            n += 1
            print('%s  «%s» → «%s» + لينك' % (f, change[0], change[1]))
            if write:
                open(p, 'w', encoding='utf-8').write(new)
    print('--- %d صفحة %s' % (n, 'اتصلحت' if write else 'محتاجة إصلاح (عرض فقط)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
