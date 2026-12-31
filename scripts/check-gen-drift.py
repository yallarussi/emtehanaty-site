#!/usr/bin/env python3
"""check-gen-drift — هل المولّد بيطلّع نفس الصفحات اللي على الموقع؟

العيب اللي بيمنعه: صفحات /dates/gov/<gov>/ بتتولّد من build_gov_all، وبعدها بتتغنى
بخطوات تانية (جداول كاملة، حزم المكتب). أول حد يشغّل المولّد من غير ما يشوف، بيمسح
اللي الخطوات دي ضافته — وبيبان كأنه "تحديث". حصل في لينكس متبادلة قبل كده.

بيتولّد في مجلد مؤقت (مش في الشجرة)، وبيقارن بالملفات الحيّة. الفرق ≠ 0 = فشل،
ومعناه: حد يشوف الفرق قبل أي إعادة توليد. البوابة مش بتصلّح، بتوقّف.

    python3 scripts/check-gen-drift.py            # فحص
    python3 scripts/check-gen-drift.py --pages 3  # عيّنة في الخرج
"""
import glob, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(ROOT, 'dates', 'gov', 'cairo', 'index.html')
DATES = os.path.join(ROOT, 'dates', 'index.html')

# /dates/index.html بيتعدّل بالإيد من ٢٦ ديسمبر، ومفيش مولّد شغّال بيطلّعه (build_dates.py
# بيقف بـ«العدّاد مش موجود» قبل ما يكتب). فالبلوكات دي المولّد مش بيعرفها، وأي إعادة
# كتابة للصفحة بتمسحها من غير ما حد ياخد باله.
HAND_BLOCKS = [
    ('بلوك جداول الصفوف (٨ لينكات /dates/<صف>/)',
     ['href="/dates/p1-p3/"', 'href="/dates/p4/"', 'href="/dates/g5p-g6p/"',
      'href="/dates/g1p/"', 'href="/dates/g2p/"', 'href="/dates/g3p/"',
      'href="/dates/g1s/"', 'href="/dates/g2s/"']),
    ('بانر ١٩ يناير', ['href="/dates/19jan/"']),
]
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
DATES = os.path.join(ROOT, 'dates', 'index.html')

# /dates/index.html بيتعدّل بالإيد من ٢٦ ديسمبر، والمولّد build_dates.py بقى بيدوّر على
# جملة عدّاد مش موجودة في الصفحة الحالية (بيقف بـ«العدّاد مش موجود»). فالبلوكات دي
# المولّد مش بيعرفها، وأي إعادة كتابة للصفحة بتمسحها من غير ما حد ياخد باله.
HAND_BLOCKS = [
    ('بلوك جداول الصفوف (٨ لينكات /dates/<صف>/)',
     ['href="/dates/p1-p3/"', 'href="/dates/p4/"', 'href="/dates/g5p-g6p/"',
      'href="/dates/g1p/"', 'href="/dates/g2p/"', 'href="/dates/g3p/"',
      'href="/dates/g1s/"', 'href="/dates/g2s/"']),
    ('بانر ١٩ يناير', ['href="/dates/19jan/"']),
]


def dates_page_problems():
    """سؤال /dates/: البلوكات اللي المولّد مش بيعرفها لسه موجودة؟ والتاريخ متولّد من البيانات؟"""
    if not os.path.isfile(DATES):
        return ['/dates/index.html مش موجود']
    page = open(DATES, encoding='utf-8').read()
    problems = []
    for name, marks in HAND_BLOCKS:
        missing = [m for m in marks if m not in page]
        if missing:
            problems.append('%s — ناقص: %s' % (name, ', '.join(missing[:3])))
    try:
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import importlib
        bd = importlib.import_module('build_dates')
        cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            iso = bd.last_data_edit()
            want = bd.arabic_date(iso) if iso else None
        finally:
            os.chdir(cwd)
        if want and ('آخر فحص: <bdi dir="ltr">%s</bdi>' % want) not in page:
            problems.append('«آخر فحص» مش متولّد من sources_reviewed — لازم «%s»' % want)
    except Exception as e:  # noqa: BLE001 — الفحص بيفشل بصوت عالي، مش بيسكت
        problems.append('مش قادر أقرا sources_reviewed: %s' % e)
    return problems


def build_in_tmp():
    tmp = tempfile.mkdtemp(prefix='gendrift-')
    # data/ بالسيملينك: المولّد بيقرا منه بس، وبيوصل لملفات مش في data/gov
    os.symlink(os.path.join(ROOT, 'data'), os.path.join(tmp, 'data'))
    shutil.copytree(os.path.join(ROOT, 'scripts'), os.path.join(tmp, 'scripts'),
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    os.makedirs(os.path.join(tmp, 'dates', 'gov', 'cairo'))
    shutil.copy2(SHELL, os.path.join(tmp, 'dates', 'gov', 'cairo', 'index.html'))
    env = dict(os.environ, GEN_DRIFT_INNER='1')  # من غير الحارس، وإلا ندور على نفسنا
    r = subprocess.run([sys.executable, 'scripts/build_gov_all.py', '--apply'],
                       cwd=tmp, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        print('FAIL check-gen-drift: المولّد نفسه وقع')
        print((r.stderr or r.stdout).strip()[-600:])
        sys.exit(1)
    return tmp


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%d %s %d' % (d, MONTHS[m - 1], y)


def iso_of(day, rest):
    """«31 ديسمبر 2026» → 2026-12-31، وأي حاجة مش مفهومة → None."""
    try:
        parts = rest.split()
        year = int(parts[-1])
        return '%04d-%02d-%02d' % (year, MONTHS.index(' '.join(parts[:-1])) + 1, int(day))
    except Exception:
        return None


def dates_page_problems():
    """سؤال /dates/: البلوكات اللي المولّد مش بيعرفها لسه موجودة؟ والتواريخ مكتوبة صح؟

    التاريخ بيتقاس بالحقيقة اللي تحته: «آخر تحديث» = آخر كوميت لمس الصفحة (من git).
    «آخر فحص» = يوم مراجعة المصادر، ومفيش له قيمة واحدة في البيانات لكل الصفحات
    (الصفحات فيها ٢٤ و٣٠ و٣١ ديسمبر، والبيانات فيها ٢٥)، فبيتأكد إنه مش في المستقبل بس.
    """
    if not os.path.isfile(DATES):
        return ['/dates/index.html مش موجود']
    page = open(DATES, encoding='utf-8').read()
    problems = []
    for name, marks in HAND_BLOCKS:
        missing = [m for m in marks if m not in page]
        if missing:
            problems.append('%s — ناقص: %s' % (name, ', '.join(missing[:3])))
    m = re.search(r'آخر تحديث: <bdi dir="ltr">([^<]*)</bdi>', page)
    if m:
        last = subprocess.run(['git', 'log', '-1', '--format=%ad', '--date=format:%Y-%m-%d', '--', DATES],
                              cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if last and m.group(1).strip() != arabic_date(last):
            problems.append('«آخر تحديث» مكتوب «%s» وآخر كوميت للصفحة %s — لازم «%s»'
                            % (m.group(1).strip(), last, arabic_date(last)))
    today = subprocess.run(['git', 'log', '-1', '--format=%ad', '--date=format:%Y-%m-%d'],
                           cwd=ROOT, capture_output=True, text=True).stdout.strip() or '9999-12-31'
    for f in sorted(glob.glob(os.path.join(ROOT, 'dates', '**', 'index.html'), recursive=True)):
        t = open(f, encoding='utf-8').read()
        for mm in re.finditer(r'آخر (فحص|تحديث): <bdi dir="ltr">(\d+) ([^<]*)</bdi>', t):
            iso = iso_of(mm.group(2), mm.group(3))
            if iso and iso > today:
                problems.append('%s: «آخر %s» في المستقبل (%s)' % (os.path.relpath(f, ROOT), mm.group(1), iso))
    return problems


def main():
    sample = 3
    if '--pages' in sys.argv:
        sample = int(sys.argv[sys.argv.index('--pages') + 1])
    if not os.path.exists(SHELL):
        print('FAIL check-gen-drift: مفيش قالب %s' % SHELL)
        sys.exit(1)
    tmp = build_in_tmp()
    try:
        rows, worst = [], []
        for slug in sorted(os.listdir(os.path.join(tmp, 'dates', 'gov'))):
            gen = os.path.join(tmp, 'dates', 'gov', slug, 'index.html')
            live = os.path.join(ROOT, 'dates', 'gov', slug, 'index.html')
            if not os.path.isfile(gen) or not os.path.isfile(live):
                continue
            a = open(live, encoding='utf-8').read()
            b = open(gen, encoding='utf-8').read()
            if a == b:
                continue
            al, bl = a.splitlines(), b.splitlines()
            import difflib
            add = dele = 0
            for line in difflib.unified_diff(al, bl, lineterm='', n=0):
                if line.startswith('+') and not line.startswith('+++'):
                    add += 1
                elif line.startswith('-') and not line.startswith('---'):
                    dele += 1
            # المحتوى اللي هيتشال: صفوف جدول في الحيّ مش في المولّد
            lost = a.count('<tr>') - b.count('<tr>')
            rows.append((slug, add, dele, a.count('<table'), b.count('<table'), lost))
            worst.append((abs(add) + abs(dele), slug))
        dp = dates_page_problems()
        if not rows and not dp:
            print('OK: المولّد بيطلّع نفس الـ%d صفحة بالحرف · /dates/ فيه بلوكاته وتاريخه متولّد من البيانات'
                  % len(os.listdir(os.path.join(tmp, 'dates', 'gov'))))
            return 0
        if dp:
            print('FAIL check-gen-drift: /dates/index.html مش زي اللي المفروض')
            for x in dp:
                print('  - %s' % x)
            print('  البلوكات دي بتتضاف بعد التوليد — إعادة كتابة الصفحة بتمسحها.')
        if not rows:
            return 1
        print('FAIL check-gen-drift: %d صفحة في الحيّ مش زي المولّد' % len(rows))
        print('  %-16s %6s %6s %10s %8s' % ('الصفحة', '+', '−', 'جداول حيّ→مولّد', 'صفوف ضايعة'))
        for slug, add, dele, ta, tb, lost in rows:
            print('  %-16s %6d %6d %10s %8s' % (slug, add, dele, '%d→%d' % (ta, tb),
                                                ('−%d' % lost) if lost > 0 else ('+%d' % -lost if lost < 0 else '0')))
        worst.sort(reverse=True)
        print('  أكبر فرق: %s' % ', '.join('%s (%d سطر)' % (s, n) for n, s in worst[:sample]))
        print('  مش هتصلّح تلقائيًا: أي إعادة توليد هتمسح اللي الخطوات اللي بعدها ضافته.')
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
