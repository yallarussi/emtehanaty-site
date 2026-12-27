#!/usr/bin/env python3
"""كل صف في data/gov/all-blocks.csv يظهر على صفحة محافظته، واللي مش موجود يتكتب.

العيب اللي بيمنعه: صفحات المحافظات بتتبني من مولّدات مختلفة، وصفوف المصدر مش
بتوصلها كلها (بورسعيد كان عندها ٥ صفوف والهايب ١٤، والغربية والإسماعيلية صفوف
المواد غير المضافة). السكربت ده بيقرا نفس المصدر اللي الهايب بيقرا منه ويكمّل
الصفحة — مش بيكتب محتوى، بيوصّل صف موجود بالفعل.

    python3 scripts/gov_page_rows.py [--apply]
"""
import csv, datetime, html, os, re, sys

S = 'data/gov/'
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
apply = '--apply' in sys.argv


def esc(x):
    return html.escape(x or '', quote=False)


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return '%s %d %s %d' % (WD[d.weekday()], d.day, MON[d.month - 1], d.year)


def main():
    rows = list(csv.DictReader(open(S + 'all-blocks.csv', encoding='utf-8-sig')))
    # «التقييم النهائي» مش امتحان ترم: لو دخل جدول الصفحة، السطر الأول بيبقى
    # ديسمبر بدل يناير. مش صف امتحان، فمش بيتنقل لصفحة المحافظة.
    rows = [r for r in rows if 'التقييم النهائي' not in r['section_title']]
    by = {}
    for r in rows:
        by.setdefault(r['governorate_slug'], []).append(r)
    n_pages = n_rows = 0
    for slug, items in sorted(by.items()):
        p = 'dates/gov/%s/index.html' % slug
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        added = 0
        for r in items:
            title = r['section_title']
            if re.search(r'<tr><td>%s</td>' % re.escape(title), s):
                continue
            tr = ('<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="%s" rel="nofollow noopener">المصدر</a></td></tr>'
                  % (esc(title), day(r['date_from']), day(r['date_to']) if r['date_to'] else '—', esc(r['source_url'])))
            # القسم اللي عنوانه زي اسم الصف
            m = re.search(r'(<h2>%s[^<]*</h2>.*?<tbody>)(.*?)(</tbody>)' % re.escape(title), s, re.S)
            if m:
                s = s[:m.end(2)] + tr + s[m.end(2):]
                added += 1
                continue
            # مفيش قسم: يتعمل قسم جديد قبل «محافظات تانية»
            sec = ('<section class="gsec"><h2>%s — %s</h2><div class="tw"><table class="tbl"><tbody>'
                   '<tr><td><b>الفئة</b></td><td><b>من</b></td><td><b>إلى</b></td><td><b>المصدر</b></td></tr>%s'
                   '</tbody></table></div></section>\n' % (esc(title), esc(r['label']), tr))
            anchor = s.find('<section class="related"')
            if anchor < 0:
                anchor = s.find('</main>')
            if anchor > 0:
                s = s[:anchor] + sec + s[anchor:]
                added += 1
        if added:
            n_pages += 1
            n_rows += added
            if apply:
                open(p, 'w', encoding='utf-8').write(s)
    print('صفحات محتاجة صفوف: %d · صفوف ناقصة: %d%s' % (n_pages, n_rows, '' if apply else ' (dry)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
