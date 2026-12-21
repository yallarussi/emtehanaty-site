#!/usr/bin/env python3
"""يبني صفحات أوراق من حزمة بيانات (pages.json) على قالب الصفحات الموجودة.

الصفحة مش بتتكتب بالإيد: كل حقل من الحزمة، والقالب هو صفحة ورقة موجودة
(الهيدر والفوتر والـCSS والبحث)، والوسط بيتبني من بيانات الصف.

    python3 scripts/build_pages.py <package-dir> [--dry]
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'w', 'emt-g1p-033dce', 'index.html')
HUBS = os.path.join(ROOT, 'scripts', 'subject-hubs.json')


def esc(s):
    return html.escape(s or '', quote=True)


def load_template():
    s = open(TEMPLATE, encoding='utf-8').read()
    head = s[:s.index('<div class="crumbs2">')]
    tail = s[s.index('</main>'):]
    return head, tail


def hubs():
    return json.load(open(HUBS, encoding='utf-8'))


def hub_for(grade_code, subject):
    return (hubs().get(grade_code) or {}).get(subject)


def grade_label_of(grade_code):
    for x in json.load(open(os.path.join(ROOT, 'scripts', 'hubs.json'), encoding='utf-8')):
        if x.get('grade') == grade_code:
            return x.get('grade_label') or grade_code
    return grade_code


def replace_head(head, title, desc, url):
    head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), head, count=1, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="%s">' % esc(desc), head, count=1)
    head = re.sub(r'<link rel="canonical" href="[^"]*">',
                  '<link rel="canonical" href="%s">' % esc(url), head, count=1)
    head = re.sub(r'<meta property="og:title" content="[^"]*">',
                  '<meta property="og:title" content="%s">' % esc(title), head, count=1)
    head = re.sub(r'<meta property="og:description" content="[^"]*">',
                  '<meta property="og:description" content="%s">' % esc(desc), head, count=1)
    head = re.sub(r'<meta property="og:url" content="[^"]*">',
                  '<meta property="og:url" content="%s">' % esc(url), head, count=1)
    return head


def jsonld(r, title, url):
    d = {"@context": "https://schema.org", "@type": "DigitalDocument",
         "name": title, "url": url, "inLanguage": "ar",
         "about": r['subject'], "educationalLevel": r['grade'],
         "publisher": {"@type": "GovernmentOrganization", "name": "وزارة التربية والتعليم"},
         "isPartOf": {"@type": "WebSite", "name": "امتحاناتي", "url": "https://emtehanaty.com/"}}
    return '<script type="application/ld+json">%s</script>' % json.dumps(d, ensure_ascii=False)


def page_html(r, head, tail, prev_row, next_row, siblings):
    path = r['p'].rstrip('/') + '/'
    url = 'https://emtehanaty.com' + path
    grade_label = grade_label_of(r['grade_code'])
    pkg_title = r['new'].replace(r['grade'], grade_label)
    grade_hub = '/g/%s/' % r['grade_code']
    shub = hub_for(r['grade_code'], r['subject'])
    plain_title = re.sub(r'\s*—\s*%s' % re.escape(grade_label), '', pkg_title).strip()
    plain_title = re.sub(r'\s*·\s*\d{4}/\d{4}$', '', plain_title).strip()
    title = '%s | امتحاناتي' % pkg_title
    desc = '%s — %s · %s · %s · الملف الرسمي من وزارة التربية والتعليم' % (
        plain_title, grade_label, r['year'].replace('/', '-'), r['doc_type'])
    head = replace_head(head, title, desc, url)
    head = head.replace('</head>', jsonld(r, title, url) + '\n</head>')

    sub_el = ('<a href="https://emtehanaty.com%s">%s</a>' % (shub, esc(r['subject']))
              if shub else esc(r['subject']))
    src = r['source_url']
    body = []
    body.append('<div class="crumbs2"><a href="/">الصفوف</a> / <a href="%s">%s</a> / %s</div>'
                % (grade_hub, esc(grade_label), sub_el))
    body.append('<h1 class="paper-title">%s</h1>' % esc(plain_title))
    body.append('<p class="h2sub">%s — %s</p>' % (esc(r['subject']), esc(grade_label)))
    body.append('<ul class="chips paper-chips"><li class="chip"><bdi dir="ltr">%s</bdi></li>'
                '<li class="chip chip--plain">%s</li><li class="chip chip--plain">%s</li>'
                '<li class="chip chip--plain">PDF</li></ul>'
                % (esc(r['year'].replace('/', '-')), esc(r['doc_type']), esc('الأسبوع ' + str(r['week']))))
    body.append('<div class="reader"><div class="reader__frame is-loaded">'
                '<iframe src="%s" title="%s" loading="lazy" referrerpolicy="no-referrer"></iframe>'
                '</div><p class="reader__note"><a href="%s" target="_blank" rel="noopener">'
                'افتح الملف في تاب جديد</a></p></div>' % (esc(src), esc(plain_title), esc(src)))
    body.append('<h2>بيانات الملف</h2><table class="facts">')
    for label, val in (('الصف', grade_label), ('المادة', r['subject']),
                       ('نوع الملف', r['doc_type']), ('الأسبوع', str(r['week'])),
                       ('المحتوى', r.get('contents') or 'غير محدد'),
                       ('الفصل الدراسي', r.get('term') or ''),
                       ('العام الدراسي', r['year'].replace('/', '-')),
                       ('اسم الملف', (r.get('files') or [''])[0]),
                       ('المصدر', None)):
        if not val and label != 'المصدر':
            continue
        cell = ('<a href="%s" target="_blank" rel="noopener">موقع وزارة التربية والتعليم</a>' % esc(src)
                if label == 'المصدر' else
                ('<bdi dir="ltr">%s</bdi>' % esc(val) if label == 'اسم الملف' else esc(val)))
        body.append('<tr><th>%s</th><td>%s</td></tr>' % (esc(label), cell))
    body.append('</table>')
    nav = []
    if prev_row:
        nav.append('<a href="%s">→ الأسبوع %s</a>' % (prev_row['p'], esc(str(prev_row['week']))))
    if next_row:
        nav.append('<a href="%s">الأسبوع %s ←</a>' % (next_row['p'], esc(str(next_row['week']))))
    if nav:
        body.append('<p class="paper-nav">%s</p>' % ' · '.join(nav))
    others = [s for s in siblings if s['p'] != r['p']]
    if others:
        body.append('<h2>أسابيع تانية من %s — %s</h2><ul class="rel">' % (esc(r['subject']), esc(grade_label)))
        for s2 in others:
            body.append('<li><a href="%s">%s</a><span class="meta">%s · الأسبوع %s</span></li>'
                        % (s2['p'], esc(re.sub(r'\s*—.*$', '', s2['new'])), esc(s2['doc_type']), esc(str(s2['week']))))
        body.append('</ul>')
        if shub:
            body.append('<p class="dim"><a href="https://emtehanaty.com%s">كل أوراق %s — %s</a></p>'
                        % (shub, esc(r['subject']), esc(grade_label)))
    body.append('<p class="empty-note"><a href="/rights/">حقوق الملفات</a> · <a href="/contact/">بلّغ عن خطأ</a></p>')
    return head + '\n'.join(body) + '\n' + tail


def main(pkg, dry):
    rows = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    head, tail = load_template()
    by = {}
    for r in rows:
        by.setdefault((r['grade_code'], r['subject']), []).append(r)
    for k in by:
        by[k].sort(key=lambda r: (r.get('term', ''), int(r['week']) if str(r['week']).isdigit() else 0))
    written = 0
    for r in rows:
        sib = by[(r['grade_code'], r['subject'])]
        i = sib.index(r)
        prev_row = sib[i - 1] if i > 0 else None
        next_row = sib[i + 1] if i + 1 < len(sib) else None
        h = page_html(r, head, tail, prev_row, next_row, sib)
        d = os.path.join(ROOT, r['p'].strip('/'))
        if not dry:
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)
        written += 1
    print('pages built: %d%s | (grade × subject) groups: %d' % (written, ' (dry)' if dry else '', len(by)))


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
