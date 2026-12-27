#!/usr/bin/env python3
"""build_gov_packet — صفحة محافظة من حزمة المكتب، بنفس قالب باقي الصفحات.

    python3 scripts/build_gov_packet.py <packet.json> [--apply]

الحزمة فيها: gov · slug · rows[{cat,from,to,note}] · pending_rows · disclaimer.
سطر «لسه ما اتأكدش» بيتكتب بالنص اللي في الحزمة، بالحرف، فوق الجدول مباشرة.
الفئات اللي في pending_rows بتتكتب «لسه» من غير أي تاريخ.
"""
import html, json, os, re, sys

TEMPLATE = 'dates/gov/suez/index.html'
AR = '٠١٢٣٤٥٦٧٨٩'
DAYS = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
          'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def day(d):
    import datetime
    y, m, dd = [int(x) for x in d.split('-')]
    return '%s %s %s %s' % (DAYS[datetime.date(y, m, dd).weekday()], ar(dd), MONTHS[m - 1], ar(y))


def esc(x):
    return html.escape(x or '', quote=True)


def build(pkt, shell):
    name, slug = pkt['gov'], pkt['slug']
    rows = pkt['rows']
    first = min(r['from'] for r in rows) if rows else ''
    last = max(r['to'] for r in rows) if rows else ''
    title = 'جدول امتحانات محافظة %s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد المعلنة' % name
    desc = ('جدول امتحانات محافظة %s الترم الأول ٢٠٢٦/٢٠٢٧ — %s صف معلن، أول موعد %s، '
            'آخر موعد %s.' % (name, ar(len(rows)), day(first), day(last))) if rows else ''
    head, tail = shell.split('<h1>', 1)
    tail = '</main>' + tail.split('</main>', 1)[1]
    head = head.replace('السويس', name).replace('/dates/gov/suez/', '/dates/gov/%s/' % slug)
    head = re.sub(r'<title>.*?</title>', '<title>%s | امتحاناتي</title>' % esc(title), head, count=1, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*"', r'\g<1>%s"' % esc(desc), head, count=1)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*"', r'\g<1>%s"' % esc(desc), head, count=1)
    head = re.sub(r'(<meta property="twitter:description" content=")[^"]*"', r'\g<1>%s"' % esc(desc), head, count=1)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*"', r'\g<1>%s"' % esc(title + ' — كل الصفوف'), head, count=1)
    head = re.sub(r'(<meta property="twitter:title" content=")[^"]*"', r'\g<1>%s"' % esc(title + ' — كل الصفوف'), head, count=1)

    b = ['<h1>جدول امتحانات محافظة %s الترم الأول ٢٠٢٧</h1>' % esc(name)]
    b.append('<p class="lead" data-lead-date="%s">أول امتحانات %s: %s.</p>' % (first, esc(name), day(first)) if rows else '')
    # سطر الحزمة بالحرف، فوق الجدول مباشرة
    b.append('<p class="muted" style="font-size:13px">%s</p>' % esc(pkt.get('disclaimer', '')))
    b.append('<div class="tw"><table class="tbl" data-sched="source"><tbody>')
    b.append('<tr><td><b>الفئة</b></td><td><b>من</b></td><td><b>إلى</b></td><td><b>المواعيد</b></td><td><b>المصدر</b></td></tr>')
    for r in rows:
        b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td style="font-size:12px">%s</td></tr>'
                 % (esc(r['cat']), day(r['from']), day(r['to']), esc(r.get('note', '')),
                    esc(r.get('src', pkt.get('source_line', '')))))
    b.append('</tbody></table></div>')
    if pkt.get('conflict_note'):
        b.append('<p class="muted" style="font-size:13px">%s</p>' % esc(pkt['conflict_note']))
    pend = pkt.get('pending_rows') or []
    if pend:
        b.append('<section class="gsec"><h2>صفوف لسه</h2><ul>%s</ul></section>'
                 % ''.join('<li>%s — لسه</li>' % esc(x) for x in pend))
    return head + ''.join(b) + tail


if __name__ == '__main__':
    apply = '--apply' in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith('--')]
    shell = open(TEMPLATE, encoding='utf-8').read()
    for f in files:
        pkt = json.load(open(f, encoding='utf-8'))
        out = 'dates/gov/%s/index.html' % pkt['slug']
        page = build(pkt, shell)
        print('%s → %s | صفوف %d | لسه %d' % (f, out, len(pkt['rows']), len(pkt.get('pending_rows') or [])))
        if apply:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8').write(page)
            print('   اتكتب:', out)
