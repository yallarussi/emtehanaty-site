#!/usr/bin/env python3
"""build_schedules — بلوكات جداول المحافظات اللي اتقرأت من صور رسمية (يناير 2027).

البيانات في `data/schedules-jan2027.json`، وهي منقولة حرفيًا من الملف اللي جاله من المكتب
(١٣٩ صف). السكربت بيعمل تلات حاجات في كل صفحة:

  ١) صف في جدول «المواعيد في كل محافظة» لكل محافظة بقى عندها جدول، والمصدر «صورة».
  ٢) بلوك `<section class="gsec">` بعنوان صريح (محافظة — فئة — مسار) وجدول تحته.
  ٣) يشيل المحافظة من قايمة «مفيش جدول عندنا» لأنها بقت في إيدينا.

كل بلوك بين علامتين `<!-- sched:KEY:start/end -->`، فالتشغيل تاني بيستبدل مش بيضيف.

    python3 scripts/build_schedules.py            # تقرير
    python3 scripts/build_schedules.py --apply
"""
import json, re, sys

DATA = json.load(open('data/schedules-jan2027.json', encoding='utf-8'))
G = {(g['gov'], g['cat'], g['grade']): g for g in DATA['groups']}

# صفحة → [(مفتاح، عنوان البلوك، (محافظة، فئة، صف))]
PLAN = {
 'dates/g1s/index.html': [
   ('dak-g1s-am',  'الدقهلية — الفترة الصباحية — الأول الثانوي',            ('الدقهلية','عام عربي/لغات — صباحي','الأول الثانوي')),
   ('dak-g1s-pm',  'الدقهلية — خدمات/منازل — الفترة المسائية',              ('الدقهلية','خدمات/منازل — مسائي','الأول الثانوي')),
   ('qal-blind-1s','القليوبية — مكفوفين — الأول الثانوي',                    ('القليوبية','مكفوفين','الأول الثانوي')),
   ('qal-deaf-tech1','القليوبية — صم وضعاف السمع — الثانوي الفني (الأول)',   ('القليوبية','صم وضعاف السمع','الأول الثانوي الفني')),
 ],
 'dates/g2s/index.html': [
   ('dak-g2s-old', 'الدقهلية — نظام قديم — الفترة المسائية',                ('الدقهلية','نظام قديم — مسائي','الثاني الثانوي')),
   ('qal-deaf-tech2','القليوبية — صم وضعاف السمع — الثانوي الفني (الثاني)', ('القليوبية','صم وضعاف السمع','الثاني الثانوي الفني')),
 ],
 'dates/g1p/index.html': [
   ('qal-blind-prep','القليوبية — مكفوفين — الأول والثاني الإعدادي',         ('القليوبية','مكفوفين','الأول والثاني الإعدادي')),
   ('qal-blind-prac','القليوبية — مكفوفين — الأول والثاني الإعدادي (عملي وما لا يضاف للمجموع)', ('القليوبية','مكفوفين','الأول والثاني الإعدادي (عملي وما لا يضاف)')),
   ('qal-deaf-voc','القليوبية — صم وضعاف السمع — الأول والثاني الإعدادي المهني', ('القليوبية','صم وضعاف السمع','الأول والثاني الإعدادي المهني')),
 ],
 'dates/g2p/index.html': [
   ('qal-blind-prep','القليوبية — مكفوفين — الأول والثاني الإعدادي',         ('القليوبية','مكفوفين','الأول والثاني الإعدادي')),
   ('qal-blind-prac','القليوبية — مكفوفين — الأول والثاني الإعدادي (عملي وما لا يضاف للمجموع)', ('القليوبية','مكفوفين','الأول والثاني الإعدادي (عملي وما لا يضاف)')),
   ('qal-deaf-voc','القليوبية — صم وضعاف السمع — الأول والثاني الإعدادي المهني', ('القليوبية','صم وضعاف السمع','الأول والثاني الإعدادي المهني')),
 ],
 'dates/g3p/index.html': [
   ('qal-deaf-basic','القليوبية — صم وضعاف السمع — شهادة إتمام التعليم الأساسي المهني', ('القليوبية','صم وضعاف السمع','شهادة إتمام التعليم الأساسي المهني')),
   ('qal-blind-basic','القليوبية — مكفوفين — شهادة إتمام التعليم الأساسي',   ('القليوبية','مكفوفين','شهادة إتمام التعليم الأساسي')),
 ],
 'dates/p1-p3/index.html': [
   ('qal-deaf-p123','القليوبية — صم وضعاف السمع — الأول والثاني والثالث الابتدائي', ('القليوبية','صم وضعاف السمع','الأول والثاني والثالث الابتدائي')),
   ('qal-blind-p12','القليوبية — مكفوفين — الأول والثاني الابتدائي',         ('القليوبية','مكفوفين','الأول والثاني الابتدائي')),
   ('qal-blind-p3', 'القليوبية — مكفوفين — الثالث الابتدائي',                ('القليوبية','مكفوفين','الثالث الابتدائي')),
   ('gh-comm-am',   'الغربية — التعليم المجتمعي — الفترة الصباحية — الثاني الابتدائي', ('الغربية','تعليم مجتمعي (فصل واحد) - صباحي','الثاني الابتدائي')),
   ('gh-comm-pm',   'الغربية — التعليم المجتمعي — الفترة المسائية — الثاني الابتدائي', ('الغربية','تعليم مجتمعي (فصل واحد) - مسائي','الثاني الابتدائي')),
 ],
 'dates/p4/index.html': [
   ('qal-deaf-p4',  'القليوبية — صم وضعاف السمع — الرابع الابتدائي',         ('القليوبية','صم وضعاف السمع','الرابع الابتدائي')),
   ('qal-blind-p456','القليوبية — مكفوفين — الرابع والخامس والسادس الابتدائي', ('القليوبية','مكفوفين','الرابع والخامس والسادس الابتدائي')),
 ],
 'dates/g5p-g6p/index.html': [
   ('qal-deaf-p56', 'القليوبية — صم وضعاف السمع — الخامس والسادس الابتدائي',  ('القليوبية','صم وضعاف السمع','الخامس والسادس الابتدائي')),
   ('qal-blind-p456','القليوبية — مكفوفين — الرابع والخامس والسادس الابتدائي', ('القليوبية','مكفوفين','الرابع والخامس والسادس الابتدائي')),
 ],
}

# جملة رسمية متكررة في كل مستندات الصم، بالنص اللي في المستند
VOC_SENTENCE = ('امتحان المجالات المهنية ويستمر ثلاثة أيام لكل مجموعة والزمن (15) ساعة '
                'بواقع خمس ساعات يوميًا لحين انتهاء المجموعات.')
# الأرقام على صفحات /dates/ لاتينية كلها (قاعدة الموقع) — (15) في النص الرسمي بتتكتب (15)
# استثناء مكتوب تحت جدول الغربية، جزء من الجدول مش هامش
GHARBIA_EXC = ('المواد اللي لا تضاف للمجموع يوم الأحد 3/1 لجميع المدارس عدا المدارس اللي '
               'لا تعمل يوم الأحد فيكون الامتحان السبت 2/1.')
BAD = 'غير مقروء في المصدر'

def t(v):
    v = (v or '').strip()
    # «غير مقروء» في الملف بتتكتب على الصفحة «غير مقروء في المصدر» — القارئ يعرف إن النقص في الصورة
    if not v or 'غير مقروء' in v:
        return BAD
    return v

def span(r):
    a, b = t(r['من']), t(r['إلى'])
    # وقتين لاتينيين في خانة عربية: من غير bdi الـ«–» بيتقري في آخر الخانة بدل ما بينهم
    return '<bdi dir="ltr">%s – %s</bdi>' % (a, b)

AMY = 'https://www.almasryalyoum.com/news/details/4440581'
GOV_SLUG = {'القليوبية': 'qalyubia', 'الدقهلية': 'dakahlia', 'الغربية': 'gharbia'}

def block_html(title, g):
    rows = []
    for r in g['rows']:
        note = (r['ملاحظة'] or '').strip()
        if note == 'سطر تحت الجدول':
            note = ''
        cells = [r['اليوم والتاريخ'], t(r['المادة']), r['زمن الإجابة'] or '', span(r), note]
        rows.append('  <tr>' + ''.join('<td>%s</td>' % c for c in cells) + '</tr>')
    imgs = ' · '.join('<a href="%s" rel="nofollow noopener">صورة %d</a>' % (s['image'], i + 1)
                      for i, s in enumerate(g['sources']))
    page = g['sources'][0]['page']
    out = ['<section class="gsec">',
           '<h3>%s</h3>' % title,
           '<p class="muted" style="font-size:13px">صورة جدول من المديرية: المستند مختوم وموقّع من مديرية التربية والتعليم، '
           'والصور مستضافة عند صباح مصر (%s)، والتجميع على <a href="%s" rel="nofollow noopener">مرصد</a>. '
           'الصفوف منقولة من الصور زي ما هي، وأي خانة مش مقروءة مكتوب فيها كده.</p>' % (imgs, page),
           '<table class="tbl" data-sched="source"><tbody>',
           '  <tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td><td><b>الزمن</b></td><td><b>الوقت</b></td><td><b>ملاحظة</b></td></tr>']
    out += rows
    out += ['</tbody></table>']
    if 'صم وضعاف السمع' in title:
        out.append('<p>%s</p>' % VOC_SENTENCE)
        out.append('<p>المدى ده مؤكد بمصدر صحفي مستقل كمان: '
                   '<a href="%s" rel="nofollow noopener">المصري اليوم — 17 ديسمبر 2026</a>.</p>' % AMY)
    if 'الغربية' in title:
        out.append('<p>%s</p>' % GHARBIA_EXC)
    gov = title.split(' — ')[0]
    if gov in GOV_SLUG:
        out.append('<p class="muted" style="font-size:13px">كل جداول %s في صفحة واحدة: <a href="/gov/%s/">جدول امتحانات محافظة %s</a>.</p>' % (gov, GOV_SLUG[gov], gov))
    out.append('</section>')
    return '\n'.join(out)

def dates_of(g):
    ds = []
    for r in g['rows']:
        m = re.search(r'(\d{4})/(\d{1,2})/(\d{1,2})', r['اليوم والتاريخ'])
        if m:
            ds.append(tuple(int(x) for x in m.groups()))
    return min(ds), max(ds)

AR_MONTH = {1:'يناير',2:'فبراير',3:'مارس',4:'أبريل',5:'مايو',6:'يونيو',7:'يوليو',8:'أغسطس',9:'سبتمبر',10:'أكتوبر',11:'نوفمبر',12:'ديسمبر'}
def fmt(d):
    return '<bdi dir="ltr">%d</bdi> %s <bdi dir="ltr">%d</bdi>' % (d[2], AR_MONTH[d[1]], d[0])

def main():
    apply = '--apply' in sys.argv
    total_blocks = total_rows = 0
    for page, items in PLAN.items():
        s = open(page, encoding='utf-8').read()
        orig = s
        govs = []
        chunks = []
        for key, title, sel in items:
            g = G.get(sel)
            if not g:
                print('MISSING GROUP', sel); continue
            html = block_html(title, g)
            chunks.append('<!-- sched:%s:start -->\n%s\n<!-- sched:%s:end -->' % (key, html, key))
            total_blocks += 1
            total_rows += len(g['rows'])
            if g['gov'] not in govs:
                govs.append(g['gov'])
        # ١) شيل البلوكات القديمة بنفس المفاتيح
        for key, _, _ in items:
            s = re.sub(r'<!-- sched:%s:start -->.*?<!-- sched:%s:end -->\n?' % (key, key), '', s, flags=re.S)
        # ٢) حط البلوكات قبل قسم «محافظات معلنة بس مفيش جدول» أو قبل «الأيام اللي مفيش فيها امتحانات»
        m = re.search(r'<section class="gsec">\s*<h2>محافظات معلنة بس مفيش جدول', s)
        if not m:
            m = re.search(r'<section class="gsec">\s*<h2>الأيام اللي مفيش فيها امتحانات', s)
        if not m:
            print('NO ANCHOR', page); continue
        s = s[:m.start()] + '\n'.join(chunks) + '\n\n' + s[m.start():]
        # ٣) صفوف في جدول «المواعيد في كل محافظة» + شيل المحافظات من قايمة «مفيش جدول»
        rows_html = []
        for gov in govs:
            sel = [it[2] for it in items if it[2][0] == gov]
            lo = min(dates_of(G[x])[0] for x in sel)
            hi = max(dates_of(G[x])[1] for x in sel)
            rows_html.append('  <tr><td>%s</td><td>%s ← %s</td><td style="font-size:12px;white-space:nowrap;'
                             'color:#1d5c22">صورة</td></tr>' % (gov, fmt(lo), fmt(hi)))
        h = s.find('<h2>المواعيد في كل محافظة</h2>')
        if h < 0:
            print('NO SUMMARY TABLE', page)
        else:
            j = s.find('</tbody></table>', h)
            s = s[:j] + '\n'.join(rows_html) + '\n  ' + s[j:]
        # قايمة «مفيش جدول عندنا»: نشيل بس المحافظات اللي بقى عندها جدول على الصفحة دي
        m2 = re.search(r'(<h2>محافظات معلنة بس مفيش جدول[^<]*</h2>.*?)(</section>)', s, re.S)
        if m2:
            seg = m2.group(1)

            def drop(mm):
                names = [x.strip() for x in mm.group(1).split('·')]
                names = [x for x in names if x not in govs]
                return ' · '.join(names)
            seg2 = re.sub(r'<p>([^<>]*·[^<>]*)</p>', drop, seg)
            s = s.replace(seg, seg2, 1)
        if s != orig:
            print('%-28s blocks=%d rows=%d govs=%s' % (page, len(chunks), sum(len(G[i[2]]['rows']) for i in items), ','.join(govs)))
            if apply:
                open(page, 'w', encoding='utf-8').write(s)
    print('TOTAL blocks=%d rows=%d' % (total_blocks, total_rows))

main()
