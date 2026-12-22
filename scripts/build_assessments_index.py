#!/usr/bin/env python3
"""صفحة فهرس للتقييمات الأسبوعية: الصف → المواد → عدد التقييمات.

الصفحات كانت موجودة ومحدش بيوصلها: مفيش صفحة أم تجمعها، والوحيد اللي كان
بيوصلها هي الأوراق. «التقييمات الأسبوعية» كلمة بتتدوّر، فلازم يكون لها صفحة.

بتتبني من الشجرة نفسها: كل مجلد تحت assessments/<صف>/<مادة>/ صفحة تقييمات،
وعدد أوراقها من لينكات /w/ اللي جوّاها.

    python3 scripts/build_assessments_index.py <site-dir> [--dry]
"""
import glob, html, os, re, sys

ORDER = ['p1', 'p2', 'p3', 'p4', 'g5p', 'g6p', 'g1p', 'g2p', 'g3p', 'g1s', 'g2s', 'g3s']
AR = '٠١٢٣٤٥٦٧٨٩'


def ar(n):
    return ''.join(AR[int(c)] for c in str(n))


def ar_count(n, one, two, few, many):
    if n == 1: w = one
    elif n == 2: w = two
    elif 3 <= n <= 10: w = few
    else: w = many
    return '<bdi dir="ltr">%s</bdi> %s' % (ar(n), w)


def collect(root):
    grades = {}
    for p in sorted(glob.glob(os.path.join(root, 'assessments', '*', '*', 'index.html'))):
        grade, slug = p.split(os.sep)[-3:-1]
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<title>تقييمات (.+?) — (.+?)(?: \| امتحاناتي)?</title>', s)
        if not m:
            continue
        subject, grade_label = m.group(1).strip(), m.group(2).strip()
        # اسم الصف من صفحة الصف نفسها (/g/<code>/)، مش من عنوان صفحة التقييمات:
        # عناوين التقييمات كانت بتكتب الكود (p1) بدل الاسم في ١١ صفحة.
        hub = os.path.join(root, 'g', grade, 'index.html')
        if os.path.exists(hub):
            hm = re.search(r'<title>(.+?) — ملفات الوزارة', open(hub, encoding='utf-8').read())
            if hm:
                grade_label = hm.group(1).strip()
        elif grade == 'bac2':
            grade_label = 'الثاني الثانوي (البكالوريا)'
        n = len(set(re.findall(r'href="(/w/[^"]+)"', s)))
        grades.setdefault(grade, {'label': grade_label, 'subs': []})['subs'].append((subject, slug, n))
    return grades


def build(root):
    grades = collect(root)
    total = sum(len(g['subs']) for g in grades.values())
    total_papers = sum(n for g in grades.values() for _, _, n in g['subs'])
    keys = [g for g in ORDER if g in grades] + [g for g in grades if g not in ORDER]

    out = ['<h1>التقييمات الأسبوعية من الوزارة</h1>',
           '<p class="h2sub">%s على %s · من الأسبوع الأول لآخر أسبوع نزلته الوزارة، بملفاته وروابطه الرسمية.</p>'
           % (ar_count(total_papers, 'تقييم', 'تقييمان', 'تقييم', 'تقييم'),
              ar_count(total, 'صفحة مادة', 'صفحتين مواد', 'صفحات مواد', 'صفحة مادة'))]
    for g in keys:
        subs = sorted(grades[g]['subs'], key=lambda x: (-x[2], x[0]))
        n_g = sum(n for _, _, n in subs)
        out.append('<section class="year__grade"><h2>%s <span class="emt-badge">%s</span></h2>'
                   % (html.escape(grades[g]['label']), ar_count(n_g, 'تقييم', 'تقييمان', 'تقييمات', 'تقييماً')))
        out.append('<ul class="subjects">')
        for subject, slug, n in subs:
            out.append(
                '<li><a class="subject" href="/assessments/%s/%s/"><span class="subject__body">'
                '<span class="subject__name">%s</span><span class="subject__meta">تقييمات أسبوعية</span></span>'
                '<span class="subject__count">%s<small>تقييم</small></span></a></li>'
                % (g, slug, html.escape(subject), ar(n)))
        out.append('</ul></section>')
    return '\n'.join(out), total, total_papers


def main(root, dry):
    body, total, papers = build(root)
    tpl_path = os.path.join(root, 'year', 'index.html')
    s = open(tpl_path, encoding='utf-8').read()
    title = 'التقييمات الأسبوعية من الوزارة — كل الصفوف والمواد | امتحاناتي'
    desc = 'التقييمات الأسبوعية اللي بتنزلها الوزارة لكل صف ومادة: %s صفحة مادة، %s تقييم، بروابطها الرسمية.' % (ar(total), ar(papers))
    s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, s, count=1)
    s = re.sub(r'<meta name="description" content=".*?">', '<meta name="description" content="%s">' % desc, s, count=1)
    s = re.sub(r'<link rel="canonical" href=".*?">', '<link rel="canonical" href="https://emtehanaty.com/assessments/">', s, count=1)
    s = re.sub(r'<meta property="og:title" content=".*?">', '<meta property="og:title" content="%s">' % title, s, count=1)
    s = re.sub(r'<meta property="og:description" content=".*?">', '<meta property="og:description" content="%s">' % desc, s, count=1)
    s = re.sub(r'<meta property="og:url" content=".*?">', '<meta property="og:url" content="https://emtehanaty.com/assessments/">', s, count=1)
    s = re.sub(r'<meta name="twitter:title" content=".*?">', '<meta name="twitter:title" content="%s">' % title, s, count=1)
    s = re.sub(r'<meta name="twitter:description" content=".*?">', '<meta name="twitter:description" content="%s">' % desc, s, count=1)
    # the page body: everything between the opening wrap and the ad slot
    a = s.index('<main><div class="wrap">') + len('<main><div class="wrap">')
    b = s.index('<div class="ad-slot">')
    s = s[:a] + '\n' + body + '\n</div>\n' + s[b:]
    out = os.path.join(root, 'assessments', 'index.html')
    if not dry:
        open(out, 'w', encoding='utf-8').write(s)
    print('%s: %d subject pages, %d assessments' % (out, total, papers), '(dry)' if dry else '')
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(args[0] if args else '.', '--dry' in sys.argv))
