#!/usr/bin/env python3
"""build_gov_kit — صفحة الجيزة (إدارات) وصفحة قنا (مديرية) من كايت ٢٦ ديسمبر."""
import csv, html, os, re, sys

S = 'data/gov/'
YR = '<bdi dir="ltr">٢٠٢٦/٢٠٢٧</bdi>'
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']

def esc(s): return html.escape(s or '', quote=True)
def day_of(txt):
    m = re.search(r'(\d{1,2})\s+(\S+)', txt or '')
    if not m: return txt or ''
    import datetime
    dt = datetime.date(2027, MON.index(m.group(2))+1, int(m.group(1)))
    return '%s %d %s %d' % (WD[dt.weekday()], dt.day, MON[dt.month-1], dt.year)

GIZA_SRC = {'p13':'https://shbabbek.com/show/292032','p46':'https://shbabbek.com/show/292033',
            'prep1':'https://shbabbek.com/show/292036','prep2':'https://shbabbek.com/show/292038',
            'sec1':'https://shbabbek.com/show/292051'}

def table(headers, rows, src, label):
    out = ['<p class="muted" style="font-size:13px">اللافتة: <b>%s</b> · <a href="%s" rel="nofollow noopener">المصدر — شبابيك 22 ديسمبر 2026</a></p>' % (esc(label), esc(src))]
    out.append('<div class="tw"><table class="tbl"><tbody><tr>' + ''.join('<td><b>%s</b></td>' % esc(h) for h in headers) + '</tr>')
    for r in rows:
        out.append('<tr>' + ''.join('<td>%s</td>' % c for c in r) + '</tr>')
    out.append('</tbody></table></div>')
    return '\n'.join(out)

def build_giza(shell):
    b = ['<h1>جدول امتحانات محافظة الجيزة الترم الأول %s — جداول الإدارات</h1>' % YR]
    b.append('<p><b>مديرية الجيزة ما نشرتش جدول موحّد. الجداول دي لإدارات بعينها. لو مدرستك في إدارة تانية، اسأل مدرستك.</b></p>')
    b.append('<h2>جدول إدارة العياط التعليمية — الأول–الثالث الابتدائي</h2>')
    b.append('<h4>المواد غير المضافة للمجموع</h4>')
    b.append(table(['اليوم','المادة','الوقت','الزمن'],
        [['السبت 2 يناير 2027','التربية الدينية','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف']], GIZA_SRC['p13'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    b.append('<h4>المواد الأساسية</h4>')
    b.append(table(['اليوم','المادة','الوقت','الزمن'],
        [['السبت 9 يناير 2027','اللغة العربية','<bdi dir="ltr">9:00 – 11:00</bdi>','ساعتان'],
         ['السبت 9 يناير 2027','الرياضيات','<bdi dir="ltr">11:30 – 1:00</bdi>','ساعة ونصف'],
         ['الأحد 10 يناير 2027','اللغة الإنجليزية','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف']], GIZA_SRC['p13'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    b.append('<h2>جدول إدارة العياط التعليمية — الرابع–السادس الابتدائي</h2>')
    b.append('<h4>المواد غير المضافة للمجموع</h4>')
    b.append(table(['اليوم','المادة','الوقت','الزمن'],
        [['الأحد 3 يناير 2027','التربية الدينية','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف'],
         ['الاثنين 4 يناير 2027','ICT','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف']], GIZA_SRC['p46'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    b.append('<h4>المواد الأساسية</h4>')
    b.append(table(['اليوم','المادة','الوقت','الزمن'],
        [['الاثنين 11 يناير 2027','اللغة العربية','<bdi dir="ltr">9:00 – 11:30</bdi>','ساعتان ونصف'],
         ['الاثنين 11 يناير 2027','الدراسات الاجتماعية','<bdi dir="ltr">12:00 – 1:30</bdi>','ساعة ونصف'],
         ['الثلاثاء 12 يناير 2027','العلوم','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف'],
         ['الثلاثاء 12 يناير 2027','اللغة الإنجليزية','<bdi dir="ltr">11:00 – 12:30</bdi>','ساعة ونصف'],
         ['الأربعاء 13 يناير 2027','الرياضيات','<bdi dir="ltr">9:00 – 10:30</bdi>','ساعة ونصف']], GIZA_SRC['p46'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    prep = [['السبت 9 يناير 2027','اللغة العربية والخط (20 دقيقة إملاء)','<bdi dir="ltr">9:00 – 11:30</bdi>','<bdi dir="ltr">12:00 – 2:30</bdi>'],
            ['الأحد 10 يناير 2027','اللغة الأجنبية','<bdi dir="ltr">9:00 – 11:00</bdi>','<bdi dir="ltr">12:00 – 2:00</bdi>'],
            ['الاثنين 11 يناير 2027','العلوم','<bdi dir="ltr">9:00 – 11:00</bdi>','<bdi dir="ltr">12:00 – 2:00</bdi>'],
            ['الثلاثاء 12 يناير 2027','الرياضيات','<bdi dir="ltr">9:00 – 11:00</bdi>','<bdi dir="ltr">12:00 – 2:00</bdi>'],
            ['الأربعاء 13 يناير 2027','الدراسات الاجتماعية','<bdi dir="ltr">9:00 – 11:00</bdi>','<bdi dir="ltr">12:00 – 2:00</bdi>']]
    b.append('<h2>جدول إدارة العياط التعليمية — الأول الإعدادي</h2>')
    b.append(table(['اليوم','المادة','صباحي','مسائي'], prep, GIZA_SRC['prep1'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    prep2 = [list(r) for r in prep]
    prep2[2][1] = 'الرياضيات'; prep2[3][1] = 'العلوم'; prep2[4][1] = 'الدراسات الاجتماعية'
    b.append('<h2>جدول إدارة العياط التعليمية — الثاني الإعدادي</h2>')
    b.append(table(['اليوم','المادة','صباحي','مسائي'], prep2, GIZA_SRC['prep2'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    b.append('<h2>جدول إدارة بولاق الدكرور التعليمية — الأول الثانوي</h2>')
    b.append('<h4>المواد الأساسية</h4>')
    b.append(table(['اليوم','المادة','الوقت'],
        [['السبت 9 يناير 2027','اللغة العربية','<bdi dir="ltr">8:30 – 11:30</bdi>'],
         ['الأحد 10 يناير 2027','اللغة الأجنبية الأولى','—'],
         ['الاثنين 11 يناير 2027','الرياضيات','—'],
         ['الثلاثاء 12 يناير 2027','التاريخ والفلسفة','—'],
         ['الأربعاء 13 يناير 2027','العلوم المتكاملة','—']], GIZA_SRC['sec1'], 'تغطية صحفية — جدول إدارة، مش جدول المحافظة'))
    b.append('<p><b>المواد غير المضافة للمجموع:</b> إدارة بولاق الدكرور نشرت نسختين من جدول المواد غير المضافة بمواعيد مختلفة، والمقال بيعرض نسخة واحدة. راجع مدرستك — إحنا مش هنختار نسخة. (<a href="%s" rel="nofollow noopener">المصدر</a>)</p>' % GIZA_SRC['sec1'])
    return '\n'.join(b)

def build_qena(shell):
    rows = list(csv.DictReader(open(S+'qena-rows.csv', encoding='utf-8-sig')))
    b = ['<h1>جدول امتحانات محافظة قنا الترم الأول %s — المواعيد الرسمية المعلنة</h1>' % YR]
    b.append('<p><b>النشرة الرسمية الصادرة عن مديرية قنا فيها أخطاء مطبعية في السنة (٢٠٣٦ بدل ٢٠٢٦، و٢٠٣٧ بدل ٢٠٢٧، و٢٠٣٤ بدل ٢٠٢٤). نقلنا المواعيد والمواد كما هي، وصحّحنا السنة فقط.</b></p>')
    grades = []
    for r in rows:
        if r['grade'] not in grades: grades.append(r['grade'])
    for grade in grades:
        grp_all = [r for r in rows if r['grade'] == grade]
        shifts = sorted({r['shift'] for r in grp_all})
        for shift in shifts:
            grp_s = [r for r in grp_all if r['shift'] == shift]
            title = grade + ((' — ' + shift) if len(shifts) > 1 else '')
            b.append('<h2>%s</h2>' % esc(title))
            for section in ['خارج المجموع', 'داخل المجموع']:
                grp = [r for r in grp_s if r['section'] == section]
                if not grp: continue
                b.append('<h4>%s</h4>' % esc(section))
                b.append('<p class="muted" style="font-size:13px">اللافتة: <b>تغطية صحفية عن نشرة المديرية</b> · <a href="%s" rel="nofollow noopener">المصدر — مديرية قنا، 20 ديسمبر 2026</a></p>' % esc(grp[0]['source_url']))
                b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td><td><b>الزمن</b></td><td><b>الوقت</b></td></tr>')
                for r in sorted(grp, key=lambda x: day_of(x['date'])):
                    b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><bdi dir="ltr">%s</bdi></td></tr>' % (esc(day_of(r['date'])), esc(r['subject']), esc(r['duration']), esc(r['time'])))
                b.append('</tbody></table></div>')
    return '\n'.join(b)

AD_SLOT = ('<div class="ad-slot"><div class="ad-inner"><script>\n'
           "  atOptions = { 'key' : '48ccd67ad2223a1a03cfc9fc9bf06224', 'format' : 'iframe', "
           "'height' : 250, 'width' : 300, 'params' : {} };\n"
           '</script>\n'
           '<script data-cfasync="false" src="https://bauval.org/22/48ccd67ad2223a1a03cfc9fc9bf06224">'
           '</script></div></div>')
def gov_xlinks(slug):
    """٥ لينكات لمحافظات تانية — الصفحة اللي الهايب بس بيوصلها على بعد خطوة من الضياع."""
    rows = sorted(csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig')), key=lambda r: r['slug'])
    slugs = [r['slug'] for r in rows]
    names = {r['slug']: r['governorate'] for r in rows}
    if slug not in slugs:
        return ''
    i = slugs.index(slug)
    picks = [slugs[(i + k) % len(slugs)] for k in range(1, 6)]
    lis = ''.join('<li><a href="/dates/gov/%s/">%s</a></li>' % (x, esc(names[x])) for x in picks)
    return ('<section class="related" id="other-govs"><h2>محافظات تانية</h2>'
            '<ul class="rel-nav">%s</ul></section>' % lis)
GRADES_BLOCK = ('<section class="related related--grades" aria-labelledby="grades-h">\n'
 '<h2 id="grades-h">ورق صفك</h2>\n<ul class="rel-nav">\n' +
 ''.join('    <li><a href="/g/%s/">كل ورق %s</a></li>\n' % (sl, nm) for sl, nm in
         [('p1','الأول الابتدائي'),('p2','الثاني الابتدائي'),('p3','الثالث الابتدائي'),
          ('p4','الرابع الابتدائي'),('g5p','الخامس الابتدائي'),('g6p','السادس الابتدائي'),
          ('g1p','الأول الإعدادي'),('g2p','الثاني الإعدادي'),('g3p','الثالث الإعدادي'),
          ('g1s','الأول الثانوي'),('g2s','الثاني الثانوي'),('g3s','الثالث الثانوي')]) +
 '</ul>\n</section>')


def main(apply=False):
    shell = open('dates/gov/cairo/index.html', encoding='utf-8').read()
    head = shell.split('<main', 1)[0]; tail = '</main>' + shell.split('</main>', 1)[1]
    STYLE = ('<style id="govfit">main{max-width:100%;overflow-wrap:anywhere}'
             'main h1,main h2,main h4,main p{overflow-wrap:anywhere;word-break:break-word}'
             '.tw{max-width:100%;overflow-x:auto}'
             '@media(max-width:700px){.tw .tbl{min-width:560px}'
             '.tw::after{content:"اسحب الجدول لليسار تشوف المصدر";display:block;font-size:11px;color:#8a6d3b;margin:2px 0 10px;text-align:center}}</style>')
    head = head.replace('</head>', STYLE + '</head>', 1)
    # الهيد من بيانات المحافظة نفسها: الشل هو قالب الشكل بس. قبل كده canonical
    # وog:url وog:title والوصف كانوا بيفضلوا بتوع القاهرة، فالصفحة كانت بتقول لجوجل
    # إنها القاهرة — وده اللي خلّى ٤٩ لينك في «alternate page with proper canonical».
    meta = {r['slug']: r for r in csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig'))}
    leads = {}
    if os.path.exists(S+'lead.csv'):
        for r in csv.DictReader(open(S+'lead.csv', encoding='utf-8-sig')):
            leads[r['slug']] = r
    for slug, fn, title in [('giza', build_giza, 'جدول امتحانات محافظة الجيزة'), ('qena', build_qena, 'جدول امتحانات محافظة قنا')]:
        body = fn(shell)
        # بلوك «ورق صفك» جزء من الصفحة المولّدة: من غيره الصفحة بتخلص عند الجدول.
        body = body + GRADES_BLOCK + gov_xlinks(slug) + AD_SLOT
        page = head + '<main>' + body + tail
        page = re.sub(r'<title>.*?</title>', '<title>%s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد الرسمية المعلنة | امتحاناتي</title>' % title, page, count=1)
        m = meta.get(slug, {})
        own = 'https://emtehanaty.com/dates/gov/%s/' % slug
        OGT = (m.get('og_title') or '').strip() or ('%s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد المعلنة' % title)
        DESC = (m.get('description') or '').strip()
        H1 = (m.get('h1') or '').strip()
        page = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda x: x.group(1) + own + x.group(2), page, count=1)
        page = re.sub(r'(property="og:url" content=")[^"]*(")', lambda x: x.group(1) + own + x.group(2), page, count=1)
        if DESC:
            for pat in (r'(name="description" content=")(.*?)(")', r'(property="og:description" content=")(.*?)(")',
                        r'(property="twitter:description" content=")(.*?)(")'):
                page = re.sub(pat, lambda x: x.group(1) + html.escape(DESC, quote=True) + x.group(3), page, count=1)
        for pat in (r'(property="og:title" content=")(.*?)(")', r'(property="twitter:title" content=")(.*?)(")'):
            page = re.sub(pat, lambda x: x.group(1) + html.escape(OGT, quote=True) + x.group(3), page, count=1)
        if H1:
            page = re.sub(r'(<h1[^>]*>)(.*?)(</h1>)', lambda x: x.group(1) + html.escape(H1) + x.group(3), page, count=1)
        # السطر الأول: تاريخه في attribute، والبوابة بتقارن تواريخ مش نثر
        L = leads.get(slug)
        if L and (L.get('lead_date') or '').strip():
            attrs = ' data-lead-date="%s"' % html.escape(L['lead_date'].strip(), quote=True)
            if (L.get('lead_most') or '').strip():
                attrs += ' data-lead-most="%s"' % html.escape(L['lead_most'].strip(), quote=True)
            para = '<p class="lead"%s>%s</p>' % (attrs, html.escape(L.get('one_line') or '', quote=False))
            page = re.sub(r'</h1>', lambda x: '</h1>\n' + para, page, count=1)
        dst = 'dates/gov/%s/index.html' % slug
        if apply:
            open(dst, 'w', encoding='utf-8').write(page)
        print(slug, '| بايت', len(page))
    print('APPLY' if apply else 'DRY')

if __name__ == '__main__':
    main('--apply' in sys.argv)
