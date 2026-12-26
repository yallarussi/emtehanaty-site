#!/usr/bin/env python3
"""يبني صفحات أوراق من حزمة بيانات (pages.json) على قالب الصفحات الموجودة.

الصفحة مش بتتكتب بالإيد: كل حقل من الحزمة، والقالب هو صفحة ورقة موجودة
(الهيدر والفوتر والـCSS والبحث)، والوسط بيتبني من بيانات الصف.

    python3 scripts/build_pages.py <package-dir> [--dry]

JSON-LD (application/ld+json) بيتحقن من هنا — من `replace_head`/البناء — مش مكتوب في HTML
الصفحات. يعني البحث في ملفات `.html` في الريبو عن `application/ld+json` بيرجّع صفر وهو غلط:
السكيما موجودة على ٢٣٠٤ صفحة من ٢٧٤٠ في `dist/`. لو بتفحص «هل الصفحة فيها سكيما»، افحص الـHTML
المرندر من اللايف أو `dist/`، مش المصدر.
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'w', 'emt-g1p-033dce', 'index.html')
HUBS = os.path.join(ROOT, 'scripts', 'subject-hubs.json')


UNKNOWN = ('مش معروف', 'غير معروف', 'غير محدد', '')


def contents_html(r):
    c = contents_of(r)
    note = (r.get('contents_note') or '').strip()
    return '%s<br><span class="small">%s</span>' % (esc(c), esc(note)) if note else esc(c)


def contents_of(r):
    """المحتوى بالحرف زي الحزمة، و«مش معروف» بتتكتب «غير محدد» ومبتتعمّمش."""
    c = (r.get('contents') or '').strip()
    return 'غير محدد' if c in UNKNOWN else c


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


ORDINAL = {'أولى': 'الأول', 'اولى': 'الأول', 'تانية': 'الثاني', 'ثانية': 'الثاني',
           'تالتة': 'الثالث', 'ثالثة': 'الثالث', 'رابعة': 'الرابع', 'رابع': 'الرابع',
           'خامسة': 'الخامس', 'خامس': 'الخامس', 'سادسة': 'السادس', 'سادس': 'السادس'}


def normalize_grade(label):
    """«أولى ابتدائي» و«الأول الابتدائي» صف واحد — نستخدم صيغة الموقع."""
    for w, rep in ORDINAL.items():
        if label.startswith(w + ' '):
            rest = label[len(w) + 1:]
            if not rest.startswith('ال'):
                rest = 'ال' + rest
            return rep + ' ' + rest
    return label


def grade_label_of(grade_code, fallback=''):
    for x in json.load(open(os.path.join(ROOT, 'scripts', 'hubs.json'), encoding='utf-8')):
        if x.get('grade') == grade_code:
            return x.get('grade_label') or fallback or grade_code
    return fallback or grade_code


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
    grade_label = normalize_grade(grade_label_of(r['grade_code'], r['grade']))
    pkg_title = r['new'].replace(r['grade'], grade_label)
    pkg_title = re.sub(r'\s*—\s*' + re.escape(normalize_grade(r['grade'])) + r'\s*·', ' — %s ·' % grade_label, pkg_title)
    grade_hub = '/g/%s/' % r['grade_code']
    hub_exists = os.path.isdir(os.path.join(ROOT, 'g', r['grade_code']))
    if not hub_exists:
        grade_label = normalize_grade(r['grade'])
    shub = hub_for(r['grade_code'], r['subject'])
    plain_title = re.sub(r'\s*—\s*%s' % re.escape(grade_label), '', pkg_title).strip()
    plain_title = re.sub(r'\s*·\s*\d{4}/\d{4}$', '', plain_title).strip()
    title = '%s | امتحاناتي' % pkg_title
    # الوصف جملة من الحقول مرة واحدة. الشكل القديم كان يحط plain_title (وفيه
    # المادة والقسم) وبعده grade_label وdoc_type تانيين، فيطلع قسم مكرر مرتين
    # و«ورقة ورقة امتحان». scripts/gate_desc_quality.py بيفشل النشر على الأشكال دي.
    _parts = [r['doc_type'].strip(), r['subject'].strip()]
    desc = ' '.join(x for x in _parts if x)
    if grade_label:
        desc += ' — %s' % grade_label
    if r.get('year'):
        desc += '، العام الدراسي %s' % r['year'].replace('/', '-')
    desc += '. الملف الرسمي من وزارة التربية والتعليم مع رابط التحميل.'
    if len(desc) > 155:
        desc = ' '.join(x for x in _parts if x) + ((' — %s' % grade_label) if grade_label else '') + '. الملف الرسمي من وزارة التربية والتعليم.'
    head = replace_head(head, title, desc, url)
    head = head.replace('</head>', jsonld(r, title, url) + '\n</head>')

    sub_el = ('<a href="https://emtehanaty.com%s">%s</a>' % (shub, esc(r['subject']))
              if shub else esc(r['subject']))
    src = r['source_url']
    body = []
    grade_el = ('<a href="%s">%s</a>' % (grade_hub, esc(grade_label))
                if hub_exists else esc(grade_label))
    body.append('<div class="crumbs2"><a href="/">الصفوف</a> / %s / %s</div>' % (grade_el, sub_el))
    # الـh1 هو نص العنوان من غير «| امتحاناتي» — من غير قص. الشكل القديم كان بيشيل
    # الصف وسنة الدراسة من الـh1، ف١٨٧ مجموعة و١٠٤٨ صفحة كانوا بيعرضوا نفس العنوان
    # الظاهر. القص اتجرّب ورفض: سقف ٧٥ حرف طلّع ١٥ مجموعة و١٨٩ صفحة مكررة.
    h1_text = re.sub(r'(?<![\d/])((?:1[89]|20)\d{2})-((?:1[89]|20)\d{2})(?![\d/])',
                     lambda m: ('<bdi>%s/%s</bdi>' % (m.group(1), m.group(2))
                                if int(m.group(2)) == int(m.group(1)) + 1 else m.group(0)),
                     esc(pkg_title))
    body.append('<h1 class="paper-title">%s</h1>' % h1_text)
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
                       ('المحتوى', contents_html(r)),
                       ('الفصل الدراسي', r.get('term') or ''),
                       ('العام الدراسي', r['year'].replace('/', '-')),
                       ('اسم الملف', (r.get('files') or [''])[0]),
                       ('المصدر', None)):
        if not val and label != 'المصدر':
            continue
        cell = ('<a href="%s" target="_blank" rel="noopener">موقع وزارة التربية والتعليم</a>' % esc(src)
                if label == 'المصدر' else
                val if label == 'المحتوى' else
                ('<bdi dir="ltr" style="overflow-wrap:anywhere;word-break:break-all">%s</bdi>' % esc(val)
                 if label == 'اسم الملف' else esc(val)))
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
    # السنة: العنوان بيحملها دايمًا، ومصدرها في الداتا. لو المصدرين اختلفوا، وقف.
    for r in rows:
        cy = r.get('cover_year')
        if cy and r.get('year') and cy != r['year']:
            print('STOP: year sources disagree on %s — %r vs %r' % (r['p'], r['year'], cy))
            return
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
