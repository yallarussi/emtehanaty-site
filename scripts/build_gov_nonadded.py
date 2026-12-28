#!/usr/bin/env python3
"""جدول «المواد اللي ما تضافش للمجموع» بيتولّد من ملف واحد ويظهر في المكانين.

قرار المكتب ٢٨ ديسمبر: الطالب اللي بيدوّر «امتحانات بورسعيد» بيدخل صفحة المحافظة،
والتفصيل ده هو اللي بيقول له إن ٢ يناير للمواد اللي ما تضافش مش للأساسية — فمكانه
هناك، ويفضل في /dates/ كمان للمقارنة. نفس البلوك، من نفس الملف، في الاتنين.

البيانات: data/gov/<slug>-nonadded.csv (الصف · التواريخ · المصدر)

    python3 scripts/build_gov_nonadded.py [--apply]
"""
import csv, glob, html, os, re, sys

START = '<!-- nonadded:start -->'
END = '<!-- nonadded:end -->'
HEAD = ('<p class="muted" style="font-size:13px"><b>المواد اللي ما تضافش للمجموع</b> '
        '(بتحسب نجاح ورسوب، ومش بتأثر على سير اليوم الدراسي):</p>')


def block_for(slug):
    p = 'data/gov/%s-nonadded.csv' % slug
    if not os.path.exists(p):
        return None
    rows = list(csv.DictReader(open(p, encoding='utf-8')))
    trs = []
    for r in rows:
        src = ('<a href="%s" rel="nofollow noopener">المصدر</a>' % html.escape(r['source_url'], quote=True)) \
            if r.get('source_url') else ''
        trs.append('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (html.escape(r['grade']), html.escape(r['dates']), src))
    tbl = ('<table class="tbl"><tbody><tr><td><b>الصف</b></td><td><b>المواد اللي ما تضافش للمجموع</b></td>'
           '<td><b>المصدر</b></td></tr>%s</tbody></table>' % ''.join(trs))
    return '%s\n%s\n%s\n%s' % (START, HEAD, tbl, END)


def put(path, slug, anchor_before=None):
    s = open(path, encoding='utf-8').read()
    blk = block_for(slug)
    if blk is None:
        return False
    if START in s and END in s:
        new = s[:s.index(START)] + blk + s[s.index(END) + len(END):]
    elif anchor_before and anchor_before in s:
        i = s.index(anchor_before)
        new = s[:i] + blk + '\n' + s[i:]
    else:
        return False
    if new != s:
        open(path, 'w', encoding='utf-8').write(new)
        return True
    return False


def main(apply_, root='.'):
    changed = []
    for p in sorted(glob.glob('data/gov/*-nonadded.csv')):
        slug = os.path.basename(p)[:-len('-nonadded.csv')]
        # ١) صفحة المحافظة: البلوك قبل سطر المصدر الأخير في الصفحة
        gov = os.path.join(root, 'dates/gov/%s/index.html' % slug)
        if os.path.exists(gov):
            s = open(gov, encoding='utf-8').read()
            anchor = '<p class="muted" style="font-size:13px">مصدر الجدول'
            if START not in s and anchor not in s:
                anchor = '</main>'
            if apply_ and put(gov, slug, anchor):
                changed.append(gov)
        # ٢) قسم المحافظة في /dates/
        hub = os.path.join(root, 'dates/index.html')
        s = open(hub, encoding='utf-8').read()
        m = re.search(r'<h2 id="%s"' % slug, s)
        if m:
            end = s.find('<h2 id=', m.end())
            sec = s[m.start():end if end > 0 else len(s)]
            if START not in sec:
                # شيل الجدول القديم اللي كان مكتوب بالإيد (هو نفسه بقى مولّد)
                old = re.search(r'<p class="muted" style="font-size:13px"><b>المواد اللي ما تضافش للمجموع</b>.*?</table>',
                                sec, re.S)
                if old:
                    sec = sec[:old.start()] + block_for(slug) + sec[old.end():]
                    s = s[:m.start()] + sec + s[end if end > 0 else len(s):]
                    if apply_:
                        open(hub, 'w', encoding='utf-8').write(s)
                        changed.append(hub)
    for c in changed:
        print('اتكتب:', c)
    print('%d ملف · %s' % (len(changed), 'APPLY' if apply_ else 'تقرير فقط'))


if __name__ == '__main__':
    main('--apply' in sys.argv, sys.argv[sys.argv.index('dist')] if 'dist' in sys.argv else '.')
