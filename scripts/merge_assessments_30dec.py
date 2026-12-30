#!/usr/bin/env python3
"""دمج شجرة `/assessments/` في `/g/` — ٣٠ ديسمبر ٢٠٢٦ (قرار المكتب: الخيار ١).

الصفحة الأساسية هي `/g/<صف>/<مادة>/`. التقييمات الأسبوعية اللي كانت على
`/assessments/<صف>/<مادة>/` بتتنقل كروتًا على صفحة `/g/`، والصفحة القديمة بتتحوّل
٣٠١ عليها. السبب: الـbreadcrumbs على الموقع كله بتشاور على `/g/`، فالاتجاه ده بيخلّي
الشجرة واحدة.

اللي بيعمله السكربت (كل حاجة من الشجرة نفسها، مفيش قايمة مكتوبة بالإيد):

  ١. الأزواج: كل `assessments/<صف>/<مادة>/index.html` وليه `g/<صف>/<مادة>/index.html`.
  ٢. الكروت: لينكات `/w/` على صفحة التقييمات، بترتيبها، ورقم الأسبوع من صفحة الورقة.
  ٣. اسم المادة من h1 صفحة التقييمات («تقييمات X — الصف» ← «X»).
  ٤. الهيدر: أول رقم = عدد الكروت اللي الصفحة بترسمها بعد الإضافة.
  ٥. الشرطة في الآخر: كل `href="/g/<صف>/<مادة>"` (بدون /) بتاخد الشرطة.
  ٦. كل لينك على `/assessments/<صف>/<مادة>/` بيتحوّل لصفحة `/g/` التوأم.
  ٧. مجلد `/assessments/<صف>/<مادة>/` بيتشال، و`_redirects` بياخد ٣٠١ للهدف.
  ٨. `data/assessments-merged-30dec.json` = سجل الأزواج للبوابة.

    python3 scripts/merge_assessments_30dec.py --check   # يقيس ويطبع، مش بيكتب
    python3 scripts/merge_assessments_30dec.py --write
"""
import json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'data', 'subject-cards-18-30dec.json')
OUT = os.path.join(ROOT, 'data', 'assessments-merged-30dec.json')
AR = '٠١٢٣٤٥٦٧٨٩'
H2 = '<h2>تقييمات أسبوعية من الوزارة — الترم الأول 2026/2027</h2>'
CARD = ('<div class="file"><a class="file-t" href="%s">تقييم الأسبوع %s · %s · '
        '<span class="dim">وزارة التربية والتعليم</span></a>'
        '<a class="btn btn-s" href="%s">اعرض الملف</a></div>')
ANCHORS = ('كتاب الوزارة', 'مواصفات الامتحان')
SKIP_DIRS = {'.git', 'dist', 'node_modules', 'scripts'}
TEXT_EXT = ('.html', '.json', '.js', '.xml', '.txt', '.csv')


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def read(p):
    return open(p, encoding='utf-8', errors='replace').read()


def write(p, s):
    open(p, 'w', encoding='utf-8').write(s)


def week_of(slug):
    p = os.path.join(ROOT, slug.strip('/'), 'index.html')
    if not os.path.exists(p):
        return None
    m = re.search(r'<h1[^>]*>(.*?)</h1>', read(p), re.S)
    if not m:
        return None
    w = re.search(r'الأسبوع\s*([٠-٩0-9]+)', re.sub('<[^>]+>', '', m.group(1)))
    return w.group(1) if w else None


def h1_of(p):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', read(p), re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else ''


def papers_on(page_html):
    """لينكات /w/ بترتيب ظهورها، من غير تكرار (الكارت فيه لينكين لنفس الملف)."""
    seen, out = set(), []
    for h in re.findall(r'href="(/w/[^"]+)"', page_html):
        k = h.rstrip('/')
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def pairs():
    out = []
    base = os.path.join(ROOT, 'assessments')
    for g in sorted(os.listdir(base)):
        gp = os.path.join(base, g)
        if not os.path.isdir(gp):
            continue
        for s in sorted(os.listdir(gp)):
            ap = os.path.join(gp, s, 'index.html')
            tp = os.path.join(ROOT, 'g', g, s, 'index.html')
            if os.path.isfile(ap) and os.path.isfile(tp):
                out.append((g, s))
    return out


def close_div(html, start):
    i, depth = start, 0
    while i < len(html):
        o, c = html.find('<div', i), html.find('</div>', i)
        if c < 0:
            return -1
        if 0 <= o < c:
            depth += 1
            i = o + 4
        else:
            depth -= 1
            i = c + 6
            if depth == 0:
                return i
    return -1


def insert_point(html):
    """آخر بلوك files تابع لعنوان «كتاب الوزارة»/«مواصفات الامتحان».

    العنوان بيبدأ بالمفتاح، مش أي عنوان فيه الكلمة: «فهرس المنهج من كتاب الوزارة»
    فيه «كتاب الوزارة» ومش بلوك كروت، ولو اتاخد مكانه القسم بيتحط بعد الفهرس.
    """
    pos = -1
    for m in re.finditer(r'<h2[^>]*>(.*?)</h2>', html, re.S):
        txt = re.sub('<[^>]+>', '', m.group(1)).strip()
        if not any(txt.startswith(a) for a in ANCHORS):
            continue
        f = html.find('<div class="files">', m.end())
        if f < 0:
            continue
        c = close_div(html, f)
        if c > 0:
            pos = c
    return pos


def add_cards(html, subject, slugs):
    have = set(papers_on(html))
    missing = [s for s in slugs if s not in have]
    if not missing:
        return html, 0
    block = []
    for slug in missing:
        w = week_of(slug)
        if not w:
            raise SystemExit('FAIL: مفيش رقم أسبوع في %s' % slug)
        href = slug if slug.endswith('/') else slug + '/'
        block.append(CARD % (href, w, subject, href))
    body = ''.join(block)
    if H2 in html:
        i = html.index(H2) + len(H2)
        j = html.index('<div class="files">', i) + len('<div class="files">')
        return html[:j] + body + html[j:], len(block)
    p = insert_point(html)
    if p < 0:
        raise SystemExit('FAIL: مفيش مكان للقسم')
    return html[:p] + '\n' + H2 + '<div class="files">' + body + '</div>\n' + html[p:], len(block)


def set_header(html, want, year='2026/2027'):
    """أول رقم في h2sub = عدد الكروت على الصفحة. الهيدر الفاضي بيتكتب بنفس نمط أخوته."""
    m = re.search(r'(<p class="h2sub">\s*<bdi dir="ltr">)([٠-٩0-9]+)(</bdi>)', html)
    if m:
        return html[:m.start(2)] + ar(want) + html[m.end(2):], True
    e = re.search(r'<p class="h2sub">\s*</p>', html)
    if e:
        head = ('<p class="h2sub"><bdi dir="ltr">%s</bdi> ملفات · كتاب الوزارة '
                '<bdi dir="ltr">%s</bdi></p>' % (ar(want), year))
        return html[:e.start()] + head + html[e.end():], True
    return html, False


def year_of(html):
    m = re.search(r'<bdi dir="ltr">(\d{4}/\d{4})</bdi>', html)
    return m.group(1) if m else '2026/2027'


def walk_text_files():
    for dp, dirs, fn in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(TEXT_EXT):
                yield os.path.join(dp, f)


def fix_slash(write_mode):
    """الشرطة الأخيرة في لينكات /w/ على صفحات الدمج.

    ٣٠ ديسمبر ٢٠٢٦ (مكتب امتحاناتي): الكارت الجديد كان بيبني href من الـslug بعد rstrip('/')،
    فطلع ٧٢٠ لينك على ٢٦ صفحة كلهم ٣٠٨. الرندر القديم بيبني بالشرطة؛ الجديد كان بيشيلها.
    """
    n_pages = n_links = 0
    if not os.path.exists(OUT):
        print('مفيش سجل دمج — مفيش صفحات يتصلح فيها')
        return 0
    for row in json.load(open(OUT, encoding='utf-8'))['pairs']:
        g, s = row['grade'], row['subject_slug']
        p = os.path.join(ROOT, 'g', g, s, 'index.html')
        h = read(p)
        o = h
        h, k = re.subn(r'href="(/w/[^"/]+)"', r'href="\1/"', h)
        if k:
            n_pages += 1
            n_links += k
            if write_mode:
                write(p, h)
    print('%s: %d لينك /w/ بدون شرطة في %d صفحة' % ('اتصلح' if write_mode else 'هيتصلح', n_links, n_pages))
    return n_links


def main(argv):
    write_mode = '--write' in argv
    if '--fix-slash' in argv:
        fix_slash(write_mode)
        return 0
    ps = pairs()
    pkg = {}
    if os.path.exists(PKG):
        for r in json.load(open(PKG, encoding='utf-8'))['rows']:
            p = r['subject_page'].strip('/').split('/')
            pkg[(p[1], p[2])] = r
    rows, problems = [], []
    for g, s in ps:
        ap = os.path.join(ROOT, 'assessments', g, s, 'index.html')
        tp = os.path.join(ROOT, 'g', g, s, 'index.html')
        ahtml, thtml = read(ap), read(tp)
        slugs = papers_on(ahtml)
        title = h1_of(ap)
        subject = re.sub(r'^تقييمات\s+', '', title.split(' — ')[0]).strip()
        if not subject:
            problems.append((g, s, 'مفيش اسم مادة في h1 صفحة التقييمات'))
            continue
        before = len(papers_on(thtml))
        new, added = add_cards(thtml, subject, slugs)
        after = len(papers_on(new))
        if set(slugs) - set(papers_on(new)):
            problems.append((g, s, 'ورق ناقص على صفحة /g/: %s' % sorted(set(slugs) - set(papers_on(new)))[:3]))
            continue
        new, ok = set_header(new, after, year_of(new))
        if not ok:
            problems.append((g, s, 'مفيش هيدر h2sub يتكتب فيه'))
            continue
        pk = pkg.get((g, s))
        note = ''
        if pk:
            if pk['subject'] != subject:
                problems.append((g, s, 'اسم المادة مختلف عن الحزمة: «%s» مقابل «%s»' % (subject, pk['subject'])))
                continue
            if {p.rstrip('/') for p in pk['pages']} != set(slugs):
                problems.append((g, s, 'ورق الحزمة مش مطابق لصفحة التقييمات'))
                continue
            if pk['header_must_equal'] != after:
                problems.append((g, s, 'header_must_equal %d والمرندر %d' % (pk['header_must_equal'], after)))
                continue
            note = 'حزمة'
        rows.append({'grade': g, 'subject_slug': s, 'subject': subject,
                     'assess_page': '/assessments/%s/%s/' % (g, s),
                     'target': '/g/%s/%s/' % (g, s),
                     'papers': slugs, 'cards_before': before, 'cards_after': after,
                     'source': note or 'صفحة التقييمات'})
        if write_mode:
            if new != thtml:
                write(tp, new)
    print('%s: %d زوج · %d كارت' % ('اتنقل' if write_mode else 'هيتنقل', len(rows),
                                    sum(r['cards_after'] - r['cards_before'] for r in rows)))
    for r in rows:
        print('  %s/%s — %s: %d ← %d (بعد: %d)' % (r['grade'], r['subject_slug'], r['subject'],
                                                    r['cards_before'], r['cards_after'] - r['cards_before'],
                                                    r['cards_after']))
    if problems:
        print('FAIL: %d زوج مش متطابق' % len(problems))
        for p in problems:
            print('   %s/%s — %s' % p)
        return 1

    # ٥ + ٦: الشرطة في آخر مسار /g/، واللينكات على /assessments/ تتحوّل للتوأم
    no_slash = fixed_slash = 0
    link_fixed = 0
    for p in walk_text_files():
        s = read(p)
        o = s
        for r in rows:
            t = r['target'].rstrip('/')
            if 'href="%s"' % t in s:
                no_slash += s.count('href="%s"' % t)
                s = s.replace('href="%s"' % t, 'href="%s"' % r['target'])
                fixed_slash += 1
        for r in rows:
            if r['assess_page'] in s and p != os.path.join(ROOT, r['assess_page'].strip('/'), 'index.html'):
                link_fixed += s.count(r['assess_page'])
                s = s.replace(r['assess_page'], r['target'])
        if s != o and write_mode:
            write(p, s)
    print('الشرطة في الآخر: %d لينك بدون شرطة في %d مسار → %d ملف اتعدّل' % (no_slash, len(rows), fixed_slash))
    print('لينكات /assessments/ اتحوّلت للتوأم: %d' % link_fixed)

    # ٧: شيل الصفحات القديمة + ٣٠١
    removed = 0
    for r in rows:
        d = os.path.join(ROOT, r['assess_page'].strip('/'))
        if os.path.isdir(d):
            if write_mode:
                shutil.rmtree(d)
            removed += 1
    red_p = os.path.join(ROOT, '_redirects')
    red = read(red_p)
    have = {l.split()[0] for l in red.splitlines() if l.strip() and not l.startswith('#')}
    add = [r for r in rows if r['assess_page'] not in have]
    if add:
        block = ['# ٣٠ ديسمبر ٢٠٢٦: دمج شجرة التقييمات في صفحات /g/ (قرار المكتب — الخيار ١)']
        block += ['%s  %s  301' % (r['assess_page'], r['target']) for r in add]
        if write_mode:
            write(red_p, red.rstrip('\n') + '\n' + '\n'.join(block) + '\n')
    total_rules = len(have) + len(add)
    print('مجلدات هتتشال: %d · قواعد ٣٠١ جديدة: %d · إجمالي _redirects: %d' % (removed, len(add), total_rules))
    if write_mode:
        json.dump({'generated': '2026-12-30', 'pairs': rows}, open(OUT, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print('اتكتب: %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
