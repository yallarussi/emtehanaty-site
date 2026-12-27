#!/usr/bin/env python3
"""build_gov_page — صفحة محافظة من CSV، مش من إيد.

    python3 scripts/build_gov_page.py cairo [--apply]

البيانات: data/gov/<slug>-rows.csv — source_page, section, date, subject, duration, time, source_url, source_status
قواعد الصفحة (سبيكة v2):
  - كل بلوك بيسmّى «مقترح» — الصور نفسها عنوانها «مقترح جدول امتحان»، والورقة أصدق من الخبر.
  - ممنوع «معتمد» / «رسمي» / «نهائي» في أي مكان على الصفحة.
  - العداد في الوصف = عدد الصفوف المرسومة، مش رقم مكتوب.
"""
import csv, os, re, sys, html, collections

slug = next((a for a in sys.argv[1:] if not a.startswith('--')), 'cairo')
apply = '--apply' in sys.argv
META = {
 'cairo': dict(name='القاهرة', grade_names={
    'p1-p3': 'الأول والثاني والثالث الابتدائي', 'p4': 'الرابع الابتدائي',
    'g5p-g6p': 'الخامس والسادس الابتدائي', 'g1p': 'الأول الإعدادي',
    'g2p': 'الثاني الإعدادي', 'g1s': 'الأول الثانوي', 'g2s': 'الثاني الثانوي (نظام قديم)'},
    news='https://www.cairomoe.net/محافظ-القاهرة-يعتمد-جداول-امتحانات-الفصل-الدراسي-الأول-20272026',
    news_label='مديرية التربية والتعليم بالقاهرة — الخبر المنشور 17 ديسمبر 2026 (15 صورة)',
    missing=['الثالث الإعدادي — الجدول موحّد من الوزارة، مش من المحافظة.',
             'الثاني الثانوي نظام جديد — المديرية ما نشرتش.',
             'التعليم الفني — ما نشرش.',
             'رياض الأطفال والثالث الثانوي — ما نشرش.']),
}
meta = META[slug]
name = meta['name']
rows = list(csv.DictReader(open('data/gov/%s-rows.csv' % slug, encoding='utf-8-sig')))
# المكتب قرا الـ١٥ صورة: الكود مش إدارة — ده صف + فترة. الفترة هي اللي بتفرّق
# الصفوف على الجدول، مش اسم الإدارة (مفيش ولا اسم إدارة في الصور).
PERIOD = {'c01': 'صباحي', 'c02': 'صباحي', 'c03': 'صباحي', 'c04': 'مسائي', 'c05': 'مسائي',
          'c06': 'مسائي', 'c07': 'صباحي', 'c08': 'مسائي', 'c09': 'صباحي', 'c10': 'مسائي',
          'c11': 'صباحي', 'c12': 'مسائي', 'c13': 'صباحي', 'c14': 'مسائي', 'c15': '—'}
for r in rows:
    r['grade'] = r['source_page'].strip('/').split('/')[-1]
    m = re.search(r'(c\d+)', r['source_status'] or '')
    r['img'] = m.group(1) if m else ''
pub = [r for r in rows if (r.get('source_url') or '').strip()]
# صف مكرر على نفس الجدول = الصفحة بتبان مهملة. المفتاح هو اللي الطالب بيشوفه:
# الصف + اليوم والتاريخ + المادة + الزمن + الوقت + لينك الصورة. التنضيف هنا، في
# البناء، عشان أي إعادة توليد تنضّف معاها.
_seen, _uniq = set(), []
for _r in pub:
    _k = (_r['grade'], _r.get('date',''), _r.get('subject',''), _r.get('duration',''),
          _r.get('time',''))
    if _k in _seen:
        continue
    _seen.add(_k); _uniq.append(_r)
_dups_removed = len(pub) - len(_uniq)
pub = _uniq
no_src = len(rows) - len(pub)

order = [g for g in meta['grade_names'] if any(r['grade'] == g for r in pub)]
by_grade = collections.OrderedDict((g, [r for r in pub if r['grade'] == g]) for g in order)

def esc(x):
    return html.escape(x or '')

def day_key(d):
    m = re.search(r'(\d+)', d or '')
    return int(m.group(1)) if m else 0

n_rows = len(pub)
n_h2 = len(by_grade) + 2
title = 'جدول امتحانات محافظة %s الترم الأول ٢٠٢٧ — كل الصفوف' % name
desc = ('جدول امتحانات محافظة %s الترم الأول ٢٠٢٦/٢٠٢٧ — مقترح المديرية: %d موعد في %d صفوف، '
        'وكل موعد بلينك صورته.' % (name, n_rows, len(by_grade)))
url = 'https://emtehanaty.com/dates/gov/%s/' % slug

tpl = open('dates/g3p/index.html', encoding='utf-8').read()
head, tail = tpl[:tpl.find('<main')], tpl[tpl.find('</main>'):]
head = re.sub(r'<script type="application/ld\+json">\s*\{"@context":"https://schema.org","@type":"FAQPage".*?</script>\s*', '', head, flags=re.S)
head = re.sub(r'<title>.*?</title>', '<title>%s | امتحاناتي</title>' % title, head, flags=re.S)
head = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % desc, head, count=1)
head = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, head, count=1)
for prop in ('og:title', 'twitter:title'):
    head = re.sub(r'<meta (?:property|name)="%s" content="[^"]*">' % prop, '<meta property="%s" content="%s">' % (prop, title), head, count=1)
for prop in ('og:description', 'twitter:description'):
    head = re.sub(r'<meta (?:property|name)="%s" content="[^"]*">' % prop, '<meta property="%s" content="%s">' % (prop, desc), head, count=1)
head = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, head, count=1)

_first = min((r['date'] for r in pub), key=lambda d: day_key(d)) if pub else ''
_first_iso = ''
if pub:
    _d = min(pub, key=lambda r: day_key(r['date']))
    _m = re.search(r'(\d+)\s*(\S+)', _d['date'])
    _MON = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
            'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
    if _m and _m.group(2) in _MON:
        _first_iso = '2027-%02d-%02d' % (_MON[_m.group(2)], int(_m.group(1)))
b = ['<main>', '<div class="wrap">',
     '<h1>جدول امتحانات محافظة %s الترم الأول ٢٠٢٧</h1>' % name,
     # السطر الأول: بوابة gate_lead_line بتقارنه بأول تاريخ في الجدول. كان بيتحط
     # بعد التوليد، فأول إعادة توليد بتمسحه.
     ('<p class="lead" data-lead-date="%s">أول امتحانات %s: %s — المواد اللي ما تضافش للمجموع.</p>'
      % (_first_iso, name, _first)) if _first_iso else '',
     '<p class="muted" style="font-size:13px">الجدول مجمّع من %d صورة من مديرية التربية والتعليم بالقاهرة — '
     'الفترات (صباحي/مسائي) مختلفة، وكل صف مكتوب جنبه فترته ومصدره.</p>' % len({r['img'] for r in pub if r['img']}),
     '<p>مديرية التربية والتعليم بالقاهرة نشرت <b>جداول مقترحة</b> لامتحانات الترم الأول <bdi dir="ltr">٢٠٢٦/٢٠٢٧</bdi>، '
     'من الأول الابتدائي لتاني ثانوي (نظام قديم). اللي تحت <b>%d موعد</b>، كل واحد بلينك صورته من المديرية. '
     '<b>الجداول دي مقترحة من المديرية، ولسه قابلة للتغيير.</b> الصفوف اللي مش عندنا مكتوبة في آخر الصفحة.</p>' % n_rows,
     '<section class="gsec"><h2>الملخص — صف واحد لكل صف دراسي</h2>',
     '<table class="tbl"><tbody><tr><td><b>الصف</b></td><td><b>من</b></td><td><b>إلى</b></td><td><b>مواعيد</b></td><td><b>المصدر</b></td></tr>']
for g, rs in by_grade.items():
    ds = sorted(rs, key=lambda r: day_key(r['date']))
    imgs = sorted({r['img'] for r in rs if r['img']})
    b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%d</td><td style="font-size:12px">%s</td></tr>'
             % (esc(meta['grade_names'][g]), esc(ds[0]['date']), esc(ds[-1]['date']), len(rs),
                esc('صورة ' + ' · '.join(imgs))))
b.append('</tbody></table></section>')

for g, rs in by_grade.items():
    # صف اليوم المكرر: المفتاح هو اللي الطالب بيشوفه في الصف (التاريخ · المادة · الزمن
    # · الوقت)، والمصادر بتتعلّق على الصف الواحد. التنضيف جوه جدول الصف الواحد.
    _s, _u = set(), []
    for _r in rs:
        _k = (_r.get('date',''), _r.get('subject',''), _r.get('duration',''), _r.get('time',''))
        if _k in _s:
            continue
        _s.add(_k); _u.append(_r)
    rs = _u
    b.append('<section class="gsec">')
    b.append('<h2>%s — الجدول المقترح</h2>' % esc(meta['grade_names'][g]))
    b.append('<p class="muted" style="font-size:13px">المصدر: صورة من مديرية التربية والتعليم بالقاهرة — %d موعد. '
             'الجداول مقترحة من المديرية.</p>' % len(rs))
    b.append('<table class="tbl" data-sched="source"><tbody>')
    b.append('<tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td><td><b>الزمن</b></td><td><b>الوقت</b></td>'
             '<td><b>الفترة</b></td><td><b>المصدر</b></td></tr>')
    for r in rs:
        per = PERIOD.get(r['img'], '—')
        b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><bdi dir="ltr">%s</bdi></td><td>%s</td>'
                 '<td><a href="%s" rel="nofollow noopener" style="font-size:12px">%s</a></td></tr>'
                 % (esc(r['date']), esc(r['subject']), esc(r['duration']),
                    '<bdi dir="ltr">%s</bdi>' % esc(r['time']), esc(per),
                    esc(r['source_url']), esc(r['img'] or 'الصورة')))
    b.append('</tbody></table></section>')

b.append('<section class="gsec"><h2>اللي مش عندنا</h2><ul>')
for line in meta['missing']:
    b.append('<li>%s</li>' % esc(line))
if no_src:
    b.append('<li>%d صف مصدره مش مربوط، فمش منشور هنا.</li>' % no_src)
b.append('</ul></section>')

b.append('<section class="gsec"><h2>المصادر</h2><ul>')
b.append('<li><a href="%s" rel="nofollow noopener">%s</a></li>' % (meta['news'], esc(meta['news_label'])))
imgs = sorted({(r['img'], r['source_url']) for r in pub})
b.append('<li>%d صورة من جاليري المديرية: %s</li>' % (len(imgs), ' · '.join(
    '<a href="%s" rel="nofollow noopener">%s</a>' % (esc(u), esc(i)) for i, u in imgs)))
b.append('</ul></section>')
b += ['</div>', '</main>']

page = head + '\n'.join(b) + tail
out = 'dates/gov/%s/index.html' % slug
print('صفوف منشورة: %d | أقسام h2: %d | صفوف لكل صف دراسي: %s | صور: %d | بلا مصدر: %d'
      % (n_rows, n_h2, dict((g, len(rs)) for g, rs in by_grade.items()), len(imgs), no_src))
print('الوصف (%d حرف): %s' % (len(desc), desc))
for bad in ('معتمد', 'رسمي', 'نهائي'):
    if bad in page:
        print('FAIL: اللفظ الممنوع موجود:', bad)
if apply:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    # سنة الترم في النص الظاهر: bdi ltr عشان «٢٠٢٦/٢٠٢٧» متتقلبش في سياق عربي
    head, sep, body = page.partition('</head>')
    body = body.replace('٢٠٢٦/٢٠٢٧', '<bdi dir="ltr">٢٠٢٦/٢٠٢٧</bdi>').replace(
        '<bdi dir="ltr"><bdi dir="ltr">', '<bdi dir="ltr">')
    page = head + sep + body
    if 'other-govs' not in page:
        _rows = sorted(csv.DictReader(open('data/gov/summary.csv', encoding='utf-8-sig')), key=lambda r: r['slug'])
        _sl = [r['slug'] for r in _rows]; _nm = {r['slug']: r['governorate'] for r in _rows}
        if slug in _sl:
            _i = _sl.index(slug); _picks = [_sl[(_i + k) % len(_sl)] for k in range(1, 6)]
            _blk = ('<section class="related" id="other-govs"><h2>محافظات تانية</h2><ul class="rel-nav">'
                    + ''.join('<li><a href="/dates/gov/%s/">%s</a></li>' % (x, html.escape(_nm[x])) for x in _picks)
                    + '</ul></section>')
            page = page.replace('</main>', _blk + '\n</main>', 1)
    open(out, 'w', encoding='utf-8').write(page)
    print('اتكتب:', out)
