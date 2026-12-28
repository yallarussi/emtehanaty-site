#!/usr/bin/env python3
"""أقسام المحافظات في /dates/ بتتولّد من نفس الملفات اللي الصفحات بتتبني منها.

العيب اللي بيمنعه: الهايب كان بيقول للبحيرة ٤ يناير وصفحتها بتقول ٢، وقنا ٩ ضد ٢،
وأسيوط ٩ ضد ٤ — صفحتين على نفس الموقع بيدّوا الطالب تاريخين. الطالب مش عنده طريقة
يعرف يصدّق مين، فأول تاريخ في الهايب لازم يبقى هو نفسه أول تاريخ في صفحة المحافظة.

اللي بيتغيّر لكل محافظة ليها صفحة:
  - سطر أول متولّد بـdata-lead-date (نفس اللي على الصفحة، من lead.csv).
  - لو الهايب كان بيقول تاريخ أول مختلف: أول فقرة فيها تاريخ + أول جدول في القسم
    بيتولّدوا من all-blocks.csv — نفس المصدر اللي الصفحة اتبنت منه.

    python3 scripts/build_dates_gov.py [--apply]
"""
import csv, datetime, html, os, re, sys

S = 'data/gov/'
# المكتب ٢٨ ديسمبر: «على ١٤ صف» في سطر بورسعيد رقم مش من بيانات المحافظة (المصدر
# فيه ٥ و١١ و١٢ حسب طريقة العدّ)، فالسطر بيتكتب من غير عدد صفوف خالص.
NO_COUNT = {'portsaid'}
PAGE = 'dates/index.html'
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
DATE_RE = re.compile(r'(\d{1,2})\s+(' + '|'.join(MON) + r')(?:\s+(\d{4}))?')


def esc(s):
    return html.escape(s or '', quote=True)


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return '%s %s %s %s' % (WD[d.weekday()], str(d.day).translate(AR), MON[d.month-1], str(d.year).translate(AR))


def earliest(body):
    t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', body, flags=re.S)))
    t = t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    ds = []
    for d, mo, y in DATE_RE.findall(t):
        ds.append(datetime.date(int(y) if y else 2027, MON.index(mo)+1, int(d)))
    jan = [x for x in ds if x.year == 2027 and x.month == 1]
    return min(jan) if jan else None


def main(apply_):
    summ = {r['slug']: r for r in csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig'))}
    blocks = list(csv.DictReader(open(S+'all-blocks.csv', encoding='utf-8-sig')))
    leads = {r['slug']: r for r in csv.DictReader(open(S+'lead.csv', encoding='utf-8-sig'))}
    s = open(PAGE, encoding='utf-8').read()
    idx = [(m.start(), m.group(1)) for m in re.finditer(r'<h2 id="([a-z]+)"', s)]
    edits = []
    changed = same = 0
    for i, (pos, slug) in enumerate(idx):
        L = leads.get(slug)
        if not L or slug not in summ:
            continue
        end = idx[i+1][0] if i+1 < len(idx) else len(s)
        body = s[pos:end]
        attrs = ' data-lead-date="%s"' % esc(L['lead_date'])
        if (L.get('lead_most') or '').strip():
            attrs += ' data-lead-most="%s"' % esc(L['lead_most'].strip())
        leadp = '<p class="lead"%s>%s</p>' % (attrs, esc(L['one_line']))
        nb = body
        if 'class="lead"' in nb:
            nb = re.sub(r'<p class="lead"[^>]*>.*?</p>', lambda m: leadp, nb, count=1, flags=re.S)
        else:
            m = re.search(r'(<p class="muted" style="font-size:13px">آخر تحديث[^<]*</p>)', nb)
            if m:
                nb = nb[:m.end()] + '\n' + leadp + nb[m.end():]
            else:
                m = re.match(r'(<h2[^>]*>.*?</h2>)', nb, re.S)
                nb = nb[:m.end()] + '\n' + leadp + nb[m.end():]
        # لو الهايب لسه بيقول تاريخ أول مختلف: الفقرة والجدول يتولّدوا من البيانات.
        # المقارنة على القسم من غير سطرنا نفسه — لو حسبناها بعده، سطرنا هو اللي
        # بيحدد أقدم تاريخ ويفضل النثر القديم مكانه (ده حصل مع البحيرة أول مرة).
        # سطر الهيدر المتولّد بيتعاد دايمًا، مش بس لما الهايب يختلف. سطر بورسعيد
        # كان مكتوب «أول امتحان ٩ يناير» وسطر أول امتحان تحته «٢ يناير» — تاريخين
        # بينهم ٢٠٠ حرف، والاتنين صح بنطاقين مختلفين. القاعدة: لو في صفوف بيان
        # (المواد اللي ما تضافش للمجموع) قبل أول صف أساسي، السطر بيقول نطاقه.
        sent = re.compile(r'<p>مواعيد [^<]{2,25}? من المصدر: أول امتحان.*?</p>', re.S)
        ms = sent.search(nb)
        if ms:
            rows_s = [r for r in blocks if r['governorate_slug'] == slug]
            main_from = [r['date_from'] for r in rows_s
                         if r['date_from'] and (r.get('label') or '') != 'بيان']
            lead_d = datetime.date.fromisoformat(L['lead_date'])
            first_main = min(datetime.date.fromisoformat(x) for x in main_from) if main_from else lead_d
            lasts = [r['date_to'] for r in rows_s if r['date_to']]
            last_d = datetime.date.fromisoformat(max(lasts)) if lasts else lead_d
            if first_main > lead_d:
                scope = 'للمواد الأساسية '
                first_d = first_main
            else:
                scope = ''
                first_d = lead_d
            cnt = ('' if slug in NO_COUNT else '، على %s صف' % str(len(rows_s)).translate(AR))
            new_sent = ('<p>مواعيد %s من المصدر: أول امتحان %s%s، وآخر موعد %s%s. '
                        'التفصيل صف صف في <a href="/dates/gov/%s/">صفحة المحافظة</a>.</p>'
                        % (esc(summ[slug]['governorate']), scope, day(first_d.isoformat()),
                           day(last_d.isoformat()), cnt, slug))
            nb = nb[:ms.start()] + new_sent + nb[ms.end():]
        nb_wo = re.sub(r'<p class="lead"[^>]*>.*?</p>', '', nb, count=1, flags=re.S)
        if earliest(nb_wo) != datetime.date.fromisoformat(L['lead_date']):
            rows = [r for r in blocks if r['governorate_slug'] == slug]
            # أول موعد = نفس اللي على الصفحة (lead.csv) مش أقل تاريخ في all-blocks:
            # البحيرة وقنا عندهم صفوف يوم بيوم، وأقل تاريخ فيها (٢ يناير) مش موجود في
            # المدى (٤ و٩ يناير) — فالسطر كان هيقول تاريخ غير اللي فوقه في نفس القسم.
            first = L['lead_date']
            lasts = [r['date_to'] for r in rows if r['date_to']]
            rp = S + '%s-rows.csv' % slug
            if os.path.exists(rp):
                for r in csv.DictReader(open(rp, encoding='utf-8-sig')):
                    m2 = DATE_RE.search((r.get('date') or '').translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')))
                    if m2:
                        lasts.append('2027-%02d-%02d' % (MON.index(m2.group(2))+1, int(m2.group(1))))
            last = max(lasts) if lasts else first
            gen_p = ('<p>مواعيد %s من المصدر: أول امتحان %s، وآخر موعد %s، على %s صف. '
                     'التفصيل صف صف في <a href="/dates/gov/%s/">صفحة المحافظة</a>.</p>'
                     % (esc(summ[slug]['governorate']), day(first), day(last),
                        str(len(rows)).translate(AR), slug))
            # أول فقرة فيها تاريخ (مش سطر السؤال ومش الـlead)
            for m in re.finditer(r'<p(?![^>]*class="lead")[^>]*>(.*?)</p>', nb, re.S):
                if DATE_RE.search(html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))):
                    nb = nb[:m.start()] + gen_p + nb[m.end():]
                    break
            # أول جدول في القسم
            m = re.search(r'<table class="tbl">.*?</table>', nb, re.S)
            if m:
                seen, trs = [], []
                for r in rows:
                    k = (r['section_title'], r['date_from'], r['date_to'])
                    if k in seen:
                        continue
                    seen.append(k)
                    trs.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="%s" rel="nofollow noopener">المصدر</a></td></tr>'
                               % (esc(r['section_title']), day(r['date_from']),
                                  day(r['date_to']) if r['date_to'] else '—', esc(r['source_url'])))
                tbl = ('<table class="tbl"><tbody><tr><td><b>الصف</b></td><td><b>من</b></td>'
                       '<td><b>إلى</b></td><td><b>المصدر</b></td></tr>%s</tbody></table>' % ''.join(trs))
                nb = nb[:m.start()] + tbl + nb[m.end():]
        # العدّاد على سطر أول امتحان لازم يساوي صفوف الجدول اللي تحته بالظبط — مش
        # صفوف الداتا قبل التنضيف. أربع محافظات (الغربية ٧/٤ · الإسماعيلية ١٣/٦ ·
        # أسيوط ٤/٠ · الفيوم ٤/٢) كان السطر بيقول رقم والجدول بيقول غيره.
        if slug not in NO_COUNT:
            ms = re.search(r'(<p>مواعيد [^<]{2,25}? من المصدر: أول امتحان.*?)، على [٠-٩0-9]+ صف(.*?</p>)', nb, re.S)
            if ms:
                t = re.search(r'<table class="tbl">.*?</table>', nb, re.S)
                rows_n = t.group(0).count('<tr') - 1 if t else 0
                repl = ('، على %s صف' % str(rows_n).translate(AR)) if rows_n else ''
                nb = nb[:ms.start()] + ms.group(1) + repl + ms.group(2) + nb[ms.end():]
        if nb != body:
            edits.append((pos, end, nb))
            changed += 1
        else:
            same += 1
    for pos, end, nb in sorted(edits, reverse=True):
        s = s[:pos] + nb + s[end:]
    print('أقسام اتغيّرت: %d | زي ما هي: %d' % (changed, same))
    if apply_:
        open(PAGE, 'w', encoding='utf-8').write(s)
        print('APPLY')
    return 0


if __name__ == '__main__':
    sys.exit(main('--apply' in sys.argv))
