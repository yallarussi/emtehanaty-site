#!/usr/bin/env python3
"""build_gov_pages — صفحة واحدة لكل محافظة: «جدول امتحانات محافظة X الترم الأول 2026/2027».

صفحة عميقة واحدة لكل محافظة (مش صفحة لكل صف) لأن اللي بيتكتب في البحث اسم المحافظة لوحده.
البيانات من `data/schedules-jan2027.json` — نفس الملف اللي البلوكات مبنية منه، والصفوف
بتتنشر زي ما هي مع لينك صورة المصدر.

    python3 scripts/build_gov_pages.py [--apply]
"""
import json, os, re, sys, html

DATA = json.load(open('data/schedules-jan2027.json', encoding='utf-8'))
apply = '--apply' in sys.argv
BAD = 'غير مقروء في المصدر'

GOVS = [
    # القليوبية اتشالت ٢٧ ديسمبر: جداولها الـ١٤ اتنقلت لـ/dates/gov/qalyubia/
    # و/gov/qalyubia/ بقى ٣٠١. إعادة توليدها هنا بترجّع العيلة المكررة.
    # الدقهلية اتشالت ٢٩ ديسمبر: صفحتها بقت /dates/gov/dakahlia/ زي الـ٢٣ الباقيين،
    # و/gov/dakahlia/ بقى ٣٠١. إعادة توليدها هنا بترجّع العناية المكررة.
    ('gharbia', 'الغربية', 'الغربية'),
]
GRADE_PAGE = {'الأول الثانوي': 'g1s', 'الثاني الثانوي': 'g2s', 'الأول الثانوي الفني': 'g1s',
              'الثاني الثانوي الفني': 'g2s', 'الأول والثاني الإعدادي': 'g1p',
              'الأول والثاني الإعدادي (عملي وما لا يضاف)': 'g1p',
              'الأول والثاني الإعدادي المهني': 'g1p',
              'شهادة إتمام التعليم الأساسي': 'g3p', 'شهادة إتمام التعليم الأساسي المهني': 'g3p',
              'الأول والثاني الابتدائي': 'p1-p3', 'الثالث الابتدائي': 'p1-p3',
              'الأول والثاني والثالث الابتدائي': 'p1-p3', 'الرابع الابتدائي': 'p4',
              'الرابع والخامس والسادس الابتدائي': 'p4', 'الخامس والسادس الابتدائي': 'g5p-g6p',
              'الثاني الابتدائي': 'p1-p3'}

def t(v):
    v = (v or '').strip()
    return BAD if (not v or 'غير مقروء' in v) else v

def span(r):
    return '<bdi dir="ltr">%s – %s</bdi>' % (t(r['من']), t(r['إلى']))

def table(g):
    rows = []
    # صف مكرر على نفس الجدول = الصفحة بتبان مهملة للطالب ولجوجل. التنضيف هنا في
    # البناء مش في الداتا، عشان أي إعادة توليد تنضّف معاها. المفتاح = اللي الطالب
    # بيشوفه: الفئة + اليوم والتاريخ + المادة + الزمن + المدى + ملاحظة المصدر.
    seen = set()
    uniq = []
    for r in g['rows']:
        k = (g['cat'], r['اليوم والتاريخ'], (r['المادة'] or '').strip(),
             (r['زمن الإجابة'] or '').strip(), (r['من'] or '').strip(),
             (r['إلى'] or '').strip(), (r['ملاحظة'] or '').strip())
        if k in seen:
            continue
        seen.add(k); uniq.append(r)
    g['dups_removed'] = len(g['rows']) - len(uniq)
    for r in uniq:
        note = (r['ملاحظة'] or '').strip()
        if note == 'سطر تحت الجدول':
            note = ''
        cells = [r['اليوم والتاريخ'], t(r['المادة']), r['زمن الإجابة'] or '', span(r), note]
        rows.append('<tr>' + ''.join('<td>%s</td>' % c for c in cells) + '</tr>')
    imgs = ' · '.join('<a href="%s" rel="nofollow noopener">صورة %d</a>' % (s['image'], i + 1)
                      for i, s in enumerate(g['sources']))
    out = ['<section class="gsec">',
           '<h2>%s — %s</h2>' % (g['cat'], g['grade']),
           '<p class="muted" style="font-size:13px">صورة جدول من المديرية: المستند الصادر من مديرية التربية والتعليم، '
           'والصور مستضافة عند صباح مصر (%s)، والتجميع على <a href="%s" rel="nofollow noopener">مرصد</a>.</p>'
           % (imgs, g['sources'][0]['page']),
           '<table class="tbl" data-sched="source"><tbody>',
           '<tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td><td><b>الزمن</b></td><td><b>الوقت</b></td><td><b>ملاحظة</b></td></tr>']
    out += rows + ['</tbody></table>']
    if 'صم وضعاف السمع' in g['cat']:
        out.append('<p>امتحان المجالات المهنية ويستمر ثلاثة أيام لكل مجموعة والزمن (15) ساعة بواقع خمس ساعات يوميًا لحين انتهاء المجموعات.</p>')
        out.append('<p>المدى ده مؤكد بمصدر صحفي مستقل كمان: <a href="https://www.almasryalyoum.com/news/details/4440581" rel="nofollow noopener">المصري اليوم — 17 ديسمبر 2026</a>.</p>')
    if g['gov'] == 'الغربية':
        out.append('<p>المواد اللي لا تضاف للمجموع يوم الأحد 3/1 لجميع المدارس عدا المدارس اللي لا تعمل يوم الأحد فيكون الامتحان السبت 2/1.</p>')
    gp = GRADE_PAGE.get(g['grade'])
    if gp:
        out.append('<p class="muted" style="font-size:13px">المواعيد دي على صفحة الصف كمان: <a href="/dates/%s/">جدول %s</a>.</p>' % (gp, g['grade']))
    out.append('</section>')
    return '\n'.join(out)

def main():
    tpl = open('dates/g3p/index.html', encoding='utf-8').read()
    head_end = tpl.find('<main')
    tail_start = tpl.find('</main>')
    head, tail = tpl[:head_end], tpl[tail_start:]
    # صفحة المحافظة مالهاش قسم أسئلة شائعة، فالـFAQPage schema بتاع التمبليت بيتشال — سكيما بتوعد
    # بأسئلة مش موجودة على الصفحة أسوأ من مفيش سكيما.
    head = re.sub(r'<script type="application/ld\+json">\s*\{"@context":"https://schema.org","@type":"FAQPage".*?</script>\s*', '', head, flags=re.S)
    tail = re.sub(r'<script type="application/ld\+json">\s*\{"@context":"https://schema.org","@type":"FAQPage".*?</script>\s*', '', tail, flags=re.S)

    made = []
    for slug, name, key in GOVS:
        groups = [g for g in DATA['groups'] if g['gov'] == key]
        if not groups:
            print('مفيش بيانات لـ', key); continue
        title = 'جدول امتحانات محافظة %s الترم الأول 2026/2027 | امتحاناتي' % name
        desc = ('جدول امتحانات الترم الأول 2026/2027 في محافظة %s: %d جدول منقولة من صور المستند الصادر من المديرية، '
                'كل صف جنبه مصدره.' % (name, len(groups)))
        url = 'https://emtehanaty.com/gov/%s/' % slug
        h = head
        h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, h, flags=re.S)
        h = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % desc, h, count=1)
        h = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, h, count=1)
        h = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % title, h, count=1)
        h = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % desc, h, count=1)
        h = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, h, count=1)
        body = ['<main>', '<div class="wrap">',
                '<h1>جدول امتحانات محافظة %s — الترم الأول 2026/2027</h1>' % name,
                '<p>جداول امتحانات الترم الأول 2026/2027 في محافظة %s، منقولة من صور المستندات الرسمية الصادرة من المديرية. '
                'الصفوف زي ما هي في الصورة، وأي خانة مش مقروءة مكتوب فيها كده.</p>' % name,
                '<p class="muted" style="font-size:13px">عدد الجداول على الصفحة: %d · '
                '<a href="/dates/">كل المحافظات</a></p>' % len(groups)]
        body += [table(g) for g in groups]
        body += ['</div>', '</main>']
        page = h + '\n'.join(body) + tail
        out = 'gov/%s/index.html' % slug
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if apply:
            open(out, 'w', encoding='utf-8').write(page)
        made.append((slug, name, len(groups), sum(len(g['rows']) for g in groups)))
    for m in made:
        print('%-10s %-10s جداول=%d صفوف=%d' % m)
    print('%d صفحة · %s' % (len(made), 'اتكتبت' if apply else 'تقرير فقط'))


if __name__ == '__main__':
    main()
