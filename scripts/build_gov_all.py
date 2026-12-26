#!/usr/bin/env python3
"""build_gov_all — صفحة لكل محافظة من الملفين المجمّعين.

الشكل واللافتة من البيانات، مش من الكود:
  gov-summary.csv      → لافتة المحافظة + «اللي مش عندنا»
  gov-schedules-all.csv → بلوك لكل قسم (مدى: فئة · من · إلى · المصدر)
  <slug>-rows.csv      → صفوف يوم بيوم لو موجودة (القاهرة، أسيوط)
اليوم بيتحسب من التاريخ، والسنة «٢٠٢٦/٢٠٢٧» ملفوفة bdi ltr.
"""
import csv, datetime, html, os, re, sys

S = 'data/gov/'
YR = '<bdi dir="ltr">٢٠٢٦/٢٠٢٧</bdi>'
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']


def esc(s):
    return html.escape(s or '', quote=True)


def parse_day(txt):
    # «السبت 9 يناير» → تاريخ 2027، واليوم بيتحسب من التاريخ مش منقول
    m = re.search(r'(\d{1,2})\s+(\S+)', txt or '')
    if not m:
        return None
    return datetime.date(2027, MON.index(m.group(2))+1, int(m.group(1)))


def day_of(txt):
    dt = parse_day(txt)
    return '%s %d %s %d' % (WD[dt.weekday()], dt.day, MON[dt.month-1], dt.year) if dt else (txt or '')


def day(d):
    dt = datetime.date.fromisoformat(d)
    return '%s %d %s %d' % (WD[dt.weekday()], dt.day, MON[dt.month-1], dt.year)


def main(apply=False):
    summ = list(csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig')))
    blocks = list(csv.DictReader(open(S+'all-blocks.csv', encoding='utf-8-sig')))
    shell = open('dates/gov/cairo/index.html', encoding='utf-8').read()
    head = shell.split('<main', 1)[0]
    tail = '</main>' + shell.split('</main>', 1)[1]
    out = []
    for g in summ:
        slug, name, label = g['slug'] if 'slug' in g else None, g['governorate'], g['label']
        slug = slug or {'القاهرة':'cairo','أسيوط':'asyut','الجيزة':'giza','قنا':'qena',
                        'البحيرة':'beheira','الشرقية':'sharqia','المنيا':'minya'}.get(name)
        rows = [b for b in blocks if b['governorate'] == name]
        dayrows = []
        p = S+'%s-rows.csv' % slug
        if os.path.exists(p):
            dayrows = list(csv.DictReader(open(p, encoding='utf-8-sig')))
        if slug in ('cairo','giza','qena'):
            continue
        if not rows and not dayrows:
            out.append((name, slug, 0, 0, 0)); continue
        TITLE = 'جدول امتحانات محافظة %s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد الرسمية المعلنة'
        b = ['<h1>%s</h1>' % esc(TITLE % name)]
        if not dayrows:
            b.append('<p>مديرية %s ما نشرتش جدول مواد يوم بيوم. اللي تحت هو المواعيد الرسمية '
                     'اللي أعلنها المحافظ، %d فئات بالمدى.</p>' % (esc(name), len({r['category'] for r in rows})))
        b.append('<p class="muted">اللافتة: <b>%s</b> · %s</p>' % (esc(label), esc(g['coverage_note'])))
        h2 = 0; nsrc = 0
        # بلوكات المدى، مجموعة بالقسم
        seen = []
        shifts_by_title = {}
        for r in rows:
            shifts_by_title.setdefault(r['section_title'], set()).add((r.get('shift','') or '').strip())
        for r in rows:
            k = (r['section_title'], r['label'], r.get('shift',''))
            if k not in seen:
                seen.append(k)
        for k in seen:
            t = k[0]
            grp = [r for r in rows if (r['section_title'], r['label'], r.get('shift','')) == k]
            SH = {'ص':'صباحي','م':'مسائي','ص+م':'صباحي ومسائي','':' '}
            raw_sh = (grp[0].get('shift','') or '').strip()
            sh = SH.get(raw_sh, raw_sh)
            ttl = (t + ' — ' + sh) if (len(shifts_by_title.get(t, set())) > 1 and sh.strip()) else t
            b.append('<section class="gsec"><h2>%s — %s</h2>' % (esc(ttl), esc(grp[0]['label'])))
            b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>الفئة</b></td><td><b>من</b></td>'
                     '<td><b>إلى</b></td><td><b>المصدر</b></td></tr>')
            for r in grp:
                b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="%s" rel="nofollow noopener">صورة</a></td></tr>'
                         % (esc(ttl), esc(day(r['date_from'])), esc(day(r['date_to'])), esc(r['source_url'])))
                nsrc += 1
            b.append('</tbody></table></div></section>')
            h2 += 1
        # صفوف يوم بيوم لو موجودة
        if dayrows:
            def seckey(r):
                return r.get('section') or ((r.get('grade','') + ' — ' + r.get('shift','')).strip(' —'))
            def seclabel(r):
                return (r.get('source_status') or r.get('label') or '').split(' — ')[0].strip()
            order = []
            for r in dayrows:
                k = (seckey(r), seclabel(r))
                if k not in order:
                    order.append(k)
            for k in order:
                sec, lab = k
                grp = [r for r in dayrows if (seckey(r), seclabel(r)) == k]
                b.append('<section class="gsec"><h2>%s — %s</h2>' % (esc(sec), esc(lab)))
                b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td>'
                         '<td><b>الزمن</b></td><td><b>الوقت</b></td><td><b>المصدر</b></td></tr>')
                for r in grp:
                    b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><bdi dir="ltr">%s</bdi></td>'
                             '<td><a href="%s" rel="nofollow noopener">صورة</a></td></tr>'
                             % (esc(day_of(r['date'])), esc(r['subject']), esc(r['duration']), esc(r['time']), esc(r['source_url'])))
                    nsrc += 1
                b.append('</tbody></table></div></section>')
                h2 += 1
        b.append('<section class="gsec"><h2>اللي مش عندنا</h2><p>%s</p></section>' % esc(g['what_we_dont_have']))
        h2 += 1
        STYLE = ('<style id="govfit">main{max-width:100%;overflow-wrap:anywhere}'
                 'main h1,main h2,main p{overflow-wrap:anywhere;word-break:break-word}'
                 '.tbl{max-width:100%;display:block;overflow-x:auto}'
                 '.tw{max-width:100%;overflow-x:auto}'
                 '@media(max-width:700px){.tw .tbl{min-width:560px}'
                 '.tw::after{content:"اسحب الجدول لليسار تشوف المصدر";display:block;font-size:11px;'
                 'color:#8a6d3b;margin:2px 0 10px;text-align:center}}'
                 'main{padding-inline:12px}</style>')
        head2 = head.replace('</head>', STYLE + '</head>', 1)
        page = head2 + '<main>' + '\n'.join(b) + tail
        page = re.sub(r'<title>.*?</title>', '<title>%s | امتحاناتي</title>' % esc(TITLE % name), page, count=1)
        dst = 'dates/gov/%s/index.html' % slug
        if apply:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(page)
        out.append((name, slug, len(rows) + len(dayrows), h2, nsrc))
    for o in out:
        print('%s | %s | صفوف %d | h2 %d | بمصدر %d' % o)
    print('APPLY' if apply else 'DRY')


if __name__ == '__main__':
    main('--apply' in sys.argv)
