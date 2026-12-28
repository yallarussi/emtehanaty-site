#!/usr/bin/env python3
"""build_year_pages — صفحات /year/ من بيانات صفحات الورق نفسها.

قبل كده مفيش مولّد لصفحات السنة في الريبو: الأداة اللي ولّدتها كانت برّه، فالعيلة
كلها بقت من غير مالك — و٥٠ ورقة موجودة على الموقع ومش موصولة من صفحة سنتها.

المصدر (مش mirror-list — ده مش متسق مع الصفحات: بيقول ٢٨ ورقة في ٢٠١٦-٢٠١٧
والصفحة ١٧ والمصدر ٤٢): صفحة الورقة نفسها.
  * السنة  = صف «العام الدراسي»، أو الـchip لو الصف مش موجود.
  * الصف   = آخر جزء من فتات التنقّل «امتحانات X — الثالث الثانوي».
  * الفئة  = آخر جزء في فتات التنقّل («إعاقة بصرية»، «كفيف»، «شلل دماغي»، «فيزياء»…).
  * الملف  = صف «اسم الملف».

الترتيب: الأقسام أبجديًا، والبطاقات نازل باسم الملف — ده اللي الصفحات بتعمله دلوقتي،
مسجّل كسؤال مفتوح في DECISIONS.md (مش معروف لو مقصود).

    python3 scripts/build_year_pages.py --dry [--year 2019]
    python3 scripts/build_year_pages.py --write
"""
import html, os, re, sys, tempfile, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TPL = open(os.path.join(HERE, 'year-page.tpl'), encoding='utf-8').read()
AR = '٠١٢٣٤٥٦٧٨٩'
ARABIC = re.compile(r'[ء-ي]')


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def papers():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'w', '*', 'index.html'))):
        i = os.path.basename(os.path.dirname(f))
        s = open(f, encoding='utf-8', errors='replace').read()
        y = None
        m = re.search(r'<tr><th>العام الدراسي</th><td>(.*?)</td></tr>', s, re.S)
        if m:
            t = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            if re.fullmatch(r'\d{4}(-\d{4})?', t):
                y = t
        if not y:
            c = re.search(r'<li class="chip"><bdi dir="ltr">(\d{4}(?:/\d{4})?)</bdi></li>', s)
            if c:
                y = c.group(1).replace('/', '-')
        if not y:
            continue
        crumb = re.search(r'<div class="crumbs2">(.*?)</div>', s, re.S)
        if not crumb:
            continue
        flat = []
        for x in re.split(r'</a>', crumb.group(1)):
            for part in re.sub(r'<[^>]+>', '', x).split('/'):
                part = html.unescape(part).strip()
                if part:
                    flat.append(part)
        segs = [x for x in flat if x not in ('الصفوف', 'ذوي الاحتياجات', 'الصف الثالث الثانوي')]
        grade = None
        for x in segs:
            if '—' in x:
                grade = x.split('—')[-1].strip()
        cat = segs[-1] if segs else None
        if cat and cat.startswith('/'):
            cat = cat.strip('/ ').strip()
        fm = re.search(r'<tr><th>اسم الملف</th><td>(.*?)</td></tr>', s, re.S)
        fname = re.sub(r'<[^>]+>', '', fm.group(1)).strip() if fm else ''
        # بدائل: مش كل الصفحات فتاتها بنفس الشكل (صفحات المدرسة والدمج مثلًا).
        h2 = re.search(r'<p class="h2sub">(.*?)</p>', s, re.S)
        h2t = html.unescape(re.sub(r'<[^>]+>', '', h2.group(1))).strip() if h2 else ''
        dis = re.search(r'<p class="dis-line">(.*?)</p>', s, re.S)
        dist = html.unescape(re.sub(r'<[^>]+>', '', dis.group(1))).strip() if dis else ''
        if not grade:
            if '—' in h2t:
                grade = h2t.split('—')[-1].strip()
            elif len(segs) >= 2:
                # فتات من غير شرطة: «الصفوف / الأول الثانوي / اللغة العربية» — الصف قبل الأخير.
                grade = segs[-2]
        if not cat:
            if dist and '—' in dist:
                cat = [x.strip() for x in dist.split('—') if x.strip()][0]
            elif '—' in h2t:
                cat = h2t.split('—')[0].strip()
        if not fname:
            dl = re.search(r'href="(/files/[^"]+)"', s)
            fname = os.path.basename(dl.group(1)) if dl else ''
        if not (grade and cat and fname):
            out.append({'id': i, 'year': y, 'grade': grade, 'cat': cat, 'file': fname, 'broken': True})
            continue
        out.append({'id': i, 'year': y, 'grade': grade, 'cat': cat, 'file': fname})
    return out


def render(year, rows):
    grades = {}
    for r in rows:
        grades.setdefault(r['grade'], {}).setdefault(r['cat'], []).append(r)
    n = len(rows)
    label = year
    gnames = ' و'.join(grades) if len(grades) == 2 else '، '.join(grades)
    plural = 'أوراق' if 3 <= n <= 10 else 'ورقة'
    title = 'امتحانات %s — %s | امتحاناتي' % (label, ' وال'.join(g.split()[-1] for g in grades) if len(grades) == 2 else gnames)
    def for_name(x):
        return 'لل' + x[2:] if x.startswith('ال') else 'لـ' + x
    if len(grades) == 1:
        gdesc = for_name(gnames)
    else:
        parts = sorted(grades)
        gdesc = 'لـ' + ' و'.join(p[2:] if p.startswith('ال') else p for p in parts)
    desc = 'أرشيف امتحانات %s: %s %s بروابطها الرسمية %s، كل ورقة في صفحتها.' % (ar(label), ar(n), plural, gdesc)
    body = ['<h1>امتحانات %s</h1>' % label,
            '<p class="dim"><strong>%s ورقة</strong> في %s صف · <a href="/year/">كل السنين</a></p>' % (ar(n), ar(len(grades)))]
    for g in sorted(grades):
        cats = grades[g]
        gn = sum(len(v) for v in cats.values())
        body.append('<section class="year__grade"><h2>%s <span class="emt-badge">%d ورقة</span></h2>' % (g, gn))
        for c in sorted(cats):
            items = sorted(cats[c], key=lambda r: r['file'], reverse=True)
            k = len(items)
            body.append('<h3>%s <span class="emt-badge">%d</span></h3><ul class="files">' % (c, k))
            for idx, r in enumerate(items, 1):
                lab = '%s · %d من %d' % (c, idx, k) if k > 1 else c
                body.append('<li class="file"><a class="file-t" href="/w/%s/" title="%s">%s</a></li>'
                            % (r['id'], html.escape(r['file']), lab))
            body.append('</ul>')
        body.append('</section>')
    return (TPL.replace('{{TITLE}}', title).replace('{{DESC}}', desc)
               .replace('{{URL}}', 'https://emtehanaty.com/year/%s/' % year)
               .replace('{{BODY}}', '\n'.join(body)))


def main(argv):
    dry = '--dry' in argv
    only = None
    if '--year' in argv:
        only = argv[argv.index('--year') + 1]
    rows = papers()
    by = {}
    for r in rows:
        by.setdefault(r['year'], []).append(r)
    print('أوراق بمصدر سنة: %d | سنوات: %d' % (len(rows), len(by)))
    out = tempfile.mkdtemp() if dry else ROOT
    for y in sorted(by):
        if only and y != only:
            continue
        h = render(y, by[y])
        if dry:
            p = os.path.join(out, '%s.html' % y)
            open(p, 'w', encoding='utf-8').write(h)
            print('  %-12s %4d ورقة → %s' % (y, len(by[y]), p))
        else:
            d = os.path.join(ROOT, 'year', y)
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)
            print('  %-12s %4d ورقة → year/%s/index.html' % (y, len(by[y]), y))


if __name__ == '__main__':
    main(sys.argv[1:])
