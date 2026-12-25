#!/usr/bin/env python3
"""build_grade_nav — بلوك «المواعيد والتقييمات» على كل `/g/<صف>/`.

صفحات المواعيد الـ٨ وصفحات التقييم الـ٦٩ كان كل واحدة عليها لينك داخل جاي واحد بس.
البلوك ده بيوصل من صفحة الصف على المسار الكامل `/dates/<الصف>/` (مش أنكور) وعلى
صفحات التقييم الموجودة فعلًا للصف. مفيش صفحات جديدة، ومفيش لينك على مسار مش موجود.

    python3 scripts/build_grade_nav.py [--dry]
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN, CLOSE = '<!-- gradenav:start -->', '<!-- gradenav:end -->'
DATES = {'g1p': '/dates/g1p/', 'g1s': '/dates/g1s/', 'g2p': '/dates/g2p/', 'g2s': '/dates/g2s/',
         'g3p': '/dates/g3p/', 'g5p': '/dates/g5p-g6p/', 'g6p': '/dates/g5p-g6p/',
         'p1': '/dates/p1-p3/', 'p2': '/dates/p1-p3/', 'p3': '/dates/p1-p3/', 'p4': '/dates/p4/'}


def esc(s):
    return html.escape(s or '', quote=True)


def h1(path):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', open(path, encoding='utf-8').read(), re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def main():
    dry = '--dry' in sys.argv
    written = 0
    for d in sorted(os.listdir(os.path.join(ROOT, 'g'))):
        page = os.path.join(ROOT, 'g', d, 'index.html')
        if not os.path.exists(page) or d in ('abroad-specs', 'library-skills'):
            continue
        lis = []
        dp = DATES.get(d)
        if dp and os.path.exists(os.path.join(ROOT, dp.strip('/'), 'index.html')):
            lis.append('<li><a href="%s">مواعيد امتحانات الترم الأول ٢٠٢٧</a></li>' % dp)
        adir = os.path.join(ROOT, 'assessments', d)
        if os.path.isdir(adir):
            for a in sorted(os.listdir(adir)):
                ap = os.path.join(adir, a, 'index.html')
                if os.path.exists(ap):
                    lis.append('<li><a href="/assessments/%s/%s/">%s</a></li>' % (d, a, esc(h1(ap))))
        # صفحات امتحانات الدمج/الإعاقة للصف ده نفسه — اللينك من صفحة صفه هو أقرب مكان سياقي
        sn = os.path.join(ROOT, 'special-needs')
        if os.path.isdir(sn):
            for t in sorted(os.listdir(sn)):
                sp = os.path.join(sn, t, d, 'index.html')
                if os.path.exists(sp):
                    lis.append('<li><a href="/special-needs/%s/%s/">%s</a></li>' % (t, d, esc(h1(sp))))
        if not lis:
            continue
        blk = (OPEN + '\n<section class="related"><h2>المواعيد والتقييمات</h2>'
               '<ul class="rel-nav">\n' + '\n'.join(lis) + '\n</ul></section>\n' + CLOSE)
        for base in ['', 'dist/']:
            p = os.path.join(ROOT, base, 'g', d, 'index.html')
            if not os.path.exists(p):
                continue
            s = open(p, encoding='utf-8').read()
            base_s = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE) + r'\n?', '', s, flags=re.S)
            if '</main>' not in base_s:
                print('SKIP: %s مفيش </main>' % p)
                continue
            if not dry:
                open(p, 'w', encoding='utf-8').write(base_s.replace('</main>', blk + '\n</main>', 1))
        written += 1
        print('/g/%s/: %d لينك (%s)' % (d, len(lis), 'مواعيد + تقييمات' if dp else 'تقييمات بس'))
    print('%s: %d صفحة صف' % ('DRY' if dry else 'WRITE', written))
    return 0


if __name__ == '__main__':
    sys.exit(main())
