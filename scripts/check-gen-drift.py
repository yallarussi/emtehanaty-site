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
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(ROOT, 'dates', 'gov', 'cairo', 'index.html')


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
        if not rows:
            print('OK: المولّد بيطلّع نفس الـ%d صفحة بالحرف' % len(os.listdir(os.path.join(tmp, 'dates', 'gov'))))
            return 0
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
