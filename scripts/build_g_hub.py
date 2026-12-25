#!/usr/bin/env python3
"""build_g_hub — صفحة `/g/` الحقيقية: كل صفوف الموقع في مكان واحد.

`/g/` كان ٤٠٤، و١٢ صفحة صف ملهاش أب. الصفحة دي بتجمعهم بمجموعة المرحلة،
وكل صف عليه عدد أوراقه وآخر سنة عليها ورق — الرقم من `search-index.json` مش مكتوب بإيد.

    python3 scripts/build_g_hub.py [--dry]
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(ROOT, 'g', 'p2', 'index.html')
INDEX = os.path.join(ROOT, 'assets', 'data', 'search-index.json')
OUT = os.path.join(ROOT, 'g', 'index.html')

STAGES = [
    ('الابتدائي', ['p1', 'p2', 'p3', 'p4', 'g5p', 'g6p']),
    ('الإعدادي', ['g1p', 'g2p', 'g3p']),
    ('الثانوي', ['g1s', 'g2s', 'g3s']),
]
AR = {'الثالث الثانوي': 'g3s'}


def ar(n):
    return str(n).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))


def grade_of(r):
    g = (r.get('g') or '').strip()
    if g in AR:
        return AR[g]
    if g and re.fullmatch(r'[a-z0-9]+', g):
        return g
    m = re.match(r'/w/emt-([a-z0-9]+)-[0-9a-f]{6}/', r['p'])
    return m.group(1) if m else '?'


def main():
    dry = '--dry' in sys.argv
    rows = [r for r in json.load(open(INDEX, encoding='utf-8'))
            if (r.get('p') or '').startswith('/w/')]
    stats = {}
    for r in rows:
        g = grade_of(r)
        st = stats.setdefault(g, {'n': 0, 'years': []})
        st['n'] += 1
        y = (r.get('y') or '').strip()
        if re.fullmatch(r'\d{4}-\d{4}', y):
            st['years'].append(y)

    items = []
    total = 0
    for stage, grades in STAGES:
        lis = []
        for g in grades:
            page = os.path.join(ROOT, 'g', g, 'index.html')
            if not os.path.exists(page):
                print('SKIP: /g/%s/ مفيش صفحة' % g)
                continue
            src = open(page, encoding='utf-8').read()
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', src, re.S)
            name = re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else g
            st = stats.get(g, {'n': 0, 'years': []})
            total += st['n']
            last = max(st['years']) if st['years'] else ''
            meta = '%s ورقة' % ar(st['n'])
            if last:
                meta += ' · آخر سنة عليها ورق <bdi dir="ltr">%s</bdi>' % last
            lis.append('<li><a href="/g/%s/">%s</a> <span class="rel-meta">%s</span></li>'
                       % (g, html.escape(name), meta))
        items.append('<section class="related"><h2>%s</h2><ul class="rel-list">%s</ul></section>'
                     % (stage, '\n'.join(lis)))

    # البكالوريا المصرية: مش صف بمسار واحد، ليها صفحتها /bac/ — والطالب لازم يلاقيها هنا
    bac = stats.get('bac2', {'n': 0})
    items.append('<section class="related"><h2>البكالوريا</h2><ul class="rel-list">'
                 '<li><a href="/bac/">البكالوريا المصرية — مسارات</a> '
                 '<span class="rel-meta">%s ورقة</span></li></ul></section>' % ar(bac['n']))
    total += bac['n']
    # صفحات تحت /g/ مش صفوف — بتتساب تحت، وموسيقى لأ لأنها ٣٠١
    others = []
    for d, label in [('abroad-specs', 'مواصفات أوراق المصريين بالخارج'),
                     ('library-skills', 'المهارات المكتبية — كل الصفوف')]:
        pg = os.path.join(ROOT, 'g', d, 'index.html')
        if os.path.exists(pg):
            others.append('<li><a href="/g/%s/">%s</a></li>' % (d, html.escape(label)))
    if others:
        items.append('<section class="related"><h2>صفحات تانية</h2><ul class="rel-nav">%s</ul></section>'
                     % ''.join(others))

    body = ('<h1>كل الصفوف</h1>\n'
            '<p>مكتبة أوراق امتحاناتي مقسّمة على الصفوف. كل صف عليه عدد أوراقه وآخر سنة '
            'عليها ورق، والرابط بيوديك لصفحة الصف.</p>\n'
            + '\n'.join(items) +
            '\n<p class="small">المجموع: %s ورقة في %s صف.</p>' % (ar(total), ar(sum(1 for s in STAGES for g in s[1] if os.path.exists(os.path.join(ROOT, 'g', g, 'index.html'))))))

    shell = open(SHELL, encoding='utf-8').read()
    title = 'كل الصفوف — مكتبة أوراق الامتحانات | امتحاناتي'
    desc = 'كل صفوف مكتبة امتحاناتي في صفحة واحدة: عدد الأوراق وآخر سنة عليها ورق، والرابط لصفحة كل صف.'
    page = shell
    page = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, page, count=1)
    page = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="%s">' % desc, page, count=1)
    page = page.replace('<link rel="canonical" href="https://emtehanaty.com/g/p2/">',
                        '<link rel="canonical" href="https://emtehanaty.com/g/">')
    page = page.replace('<meta property="og:title" content="الثاني الابتدائي — ملفات الوزارة | امتحاناتي">',
                        '<meta property="og:title" content="%s">' % title)
    page = page.replace('<meta property="og:description" content="نماذج امتحانات الثاني الابتدائي بروابط وزارة التربية والتعليم الرسمية.">',
                        '<meta property="og:description" content="%s">' % desc)
    page = page.replace('<meta property="og:url" content="https://emtehanaty.com/g/p2/">',
                        '<meta property="og:url" content="https://emtehanaty.com/g/">')
    page = re.sub(r'<main>.*?</main>', '<main>\n%s\n</main>' % body, page, count=1, flags=re.S)
    if dry:
        print('DRY: /g/ · %d بايت · %d صف · %d ورقة' % (len(page.encode()), sum(1 for s in STAGES for g in s[1] if os.path.exists(os.path.join(ROOT, 'g', g, 'index.html'))), total))
        return 0
    # ?v= بتاع style.css بيتغيّر في الـdist قبل الصفحة دي؛ ناخده من صفحة صف اتحدّثت
    sib = os.path.join(ROOT, 'dist', 'g', 'p2', 'index.html')
    if os.path.exists(sib):
        m = re.search(r'style\.css\?v=([0-9a-f]+)', open(sib, encoding='utf-8').read())
        if m:
            page = re.sub(r'style\.css\?v=[0-9a-f]+', 'style.css?v=' + m.group(1), page)
    open(OUT, 'w', encoding='utf-8').write(page)
    dist = os.path.join(ROOT, 'dist', 'g')
    os.makedirs(dist, exist_ok=True)
    open(os.path.join(dist, 'index.html'), 'w', encoding='utf-8').write(page)
    print('/g/ اتكتب: %d بايت · %d ورقة (المصدر والـdist)' % (len(page.encode()), total))
    return 0


if __name__ == '__main__':
    sys.exit(main())
