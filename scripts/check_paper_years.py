#!/usr/bin/env python3
"""بوابة سنين الورق — تفحص المكان الصح.

الاستخدام:
    python3 check_paper_years.py <مجلد صفحات /w/>
    python3 check_paper_years.py --urls urls.txt

بتفشل لو:
  ١. الـchip والجدول مختلفين (الريندر بيقص المدى).
  ٢. الجدول فاضي والـchip فيه سنة.
  ٣. صف «العام الدراسي» مفيهوش لينك سنة، أو اللينك مش رايح للسنة المكتوبة في نفس الصف.

الفحص في الصف نفسه — مش في `span.meta` (ده بلوك «ورق تاني من نفس المادة»).
"""
import sys, os, re, subprocess

CHIP = re.compile(r'<li class="chip"><bdi dir="ltr">(\d{4}(?:-\d{4})?)</bdi></li>')
ROW = re.compile(r'<tr><th>العام الدراسي</th><td>(.*?)</td></tr>', re.S)
CELL_TEXT = re.compile(r'>([^<>]*)<')
CELL_LINK = re.compile(r'<a[^>]+href="([^"]+)"')
YEAR = re.compile(r'^\d{4}(-\d{4})?$')


def read_page(path=None, url=None):
    if path:
        return open(path, encoding='utf-8', errors='replace').read()
    r = subprocess.run(['curl', '-s', '--max-time', '25', url], capture_output=True, text=True)
    return r.stdout


def check(html):
    chips = CHIP.findall(html)
    chip = chips[0] if chips else ''
    m = ROW.search(html)
    if not m:
        return 'SKIP', 'مفيش صف العام الدراسي'
    cell = m.group(1)
    value = ''.join(CELL_TEXT.findall(cell)).strip()
    link = CELL_LINK.search(cell)
    problems = []
    if chip and value and value != chip:
        problems.append('جدول=%s · chip=%s' % (value, chip))
    if chip and not value:
        problems.append('الجدول فاضي والـchip=%s' % chip)
    if not chip and not value:
        return 'FAIL', 'مفيش سنة في الـchip ولا في الجدول'
    if value:
        # الرابط لاتيني دايماً، والنص المعروض عربي: «٢٠١٧-٢٠١٨» → «2017-2018»
        want = '/year/%s/' % value.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
        if not link:
            problems.append('مفيش لينك سنة في الصف')
        elif link.group(1) != want:
            problems.append('اللينك رايح %s بدل %s' % (link.group(1), want))
    if problems:
        return 'FAIL', ' · '.join(problems)
    return 'OK', value


def main(argv):
    urls_file = None
    target = None
    if '--urls' in argv:
        urls_file = argv[argv.index('--urls') + 1]
        rest = [a for a in argv if a not in ('--urls', urls_file)]
        target = rest[0] if rest else None
    else:
        target = argv[0] if argv else None
    if not target and not urls_file:
        print('محتاج مجلد أو --urls'); return 2

    pages = []
    if target and os.path.isdir(target):
        for f in sorted(os.listdir(target)):
            if f.endswith('.html'):
                pages.append((f, read_page(path=os.path.join(target, f))))
    if urls_file:
        for u in open(urls_file, encoding='utf-8').read().split():
            pages.append((u, read_page(url=u)))
    if target and not os.path.isdir(target) and not urls_file:
        pages.append((target, read_page(url=target)))

    bad = ok = 0
    for name, html in pages:
        status, note = check(html)
        if status == 'FAIL':
            bad += 1
            print('FAIL  %s  %s' % (name, note))
        elif status == 'OK':
            ok += 1
    print('--- %d صفحة · سليم %d · فاشل %d' % (len(pages), ok, bad))
    if '--expect' in argv:
        want = int(argv[argv.index('--expect') + 1])
        if len(pages) != want:
            print('FAIL  عدد الصفحات %d مش %d' % (len(pages), want))
            bad += 1
    print('RESULT: %s' % ('FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
