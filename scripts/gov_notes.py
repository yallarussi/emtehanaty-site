#!/usr/bin/env python3
"""gov_notes — سطور إلزامية على صفحات المحافظات (تعارض، تصحيح، تحذير).

مفيش كتابة إيد على الصفحة: كل سطر هنا بيتحقن بماركر، فالتشغيل التاني = صفر.
"""
import re, sys, os

SHARKIA_UPDATE = 'https://shbabbek.com/show/291967'
SHARKIA_NASHRA = 'http://sharkia.gov.eg/DispNews.aspx?ID=211'

NOTES = {
 'beheira': [
   ('intro',
    '<p class="note"><b>مفيش امتحانات 6 و7 و8 و19 يناير 2027</b> (أعياد الإخوة المسيحيين — من الصورة الرسمية للمحافظة).</p>'
    '<p class="note"><b>امتحانات المواد خارج المجموع بدأت 26 ديسمبر 2026 لحد 3 يناير 2027</b> — من الصورة الرسمية.</p>'),
   ('after-table:الرابع والخامس والسادس الابتدائي',
    '<p class="note"><b>تعارض بين مصدرين على الرابع–السادس:</b> مقال 5 ديسمبر بيقول من 11 يناير، وصورة المحافظة (19 ديسمبر) بتقول 4 ← 10 يناير. عرضنا الأحدث. راجع مدرستك.</p>'),
   ('after-table:الأول والثاني والثالث الابتدائي',
    '<p class="note"><b>تعارض بين مصدرين على الأول–الثالث الابتدائي:</b> مقال 5 ديسمبر بيقول 9 و10 يناير، وصورة المحافظة (19 ديسمبر) بتقول 11 و12 يناير. عرضنا الأحدث. راجع مدرستك.</p>'),
 ],

 'sharqia': [
   ('intro',
    '<p class="note"><b>المواد غير المضافة للمجموع</b> تبدأ الأحد 3 يناير، والمواد الأساسية من السبت 9 يناير '
    '(تعديل 22 ديسمبر — <a href="%s" rel="nofollow noopener">المصدر</a>).</p>' % SHARKIA_UPDATE),
   ('after-table:الأول–الثالث الابتدائي',
    '<p class="note"><b>تعارض بين مصدرين رسميين:</b> نشرة مديرية الشرقية (17 ديسمبر) بتقول السبت 2 يناير للتربية الدينية، '
    'وبوابة المحافظة بعد التعديل (22 ديسمبر) بتقول الأحد 3 يناير. عرضنا الأحدث. راجع مدرستك لو ده صفك. '
    '(<a href="%s" rel="nofollow noopener">النشرة</a> · <a href="%s" rel="nofollow noopener">التعديل</a>)</p>'
    % (SHARKIA_NASHRA, SHARKIA_UPDATE)),
 ],
 'suez': [
   ('after-table:الشهادة الإعدادية',
    '<p class="note"><b>١٩ يناير ٢٠٢٧ إجازة عيد الغطاس</b> — من ملتزم نيوز (٢٠ ديسمبر ٢٠٢٦)، '
    'مصدر واحد بس، مش مؤكد.</p>'),
 ],
}
OPEN, CLOSE = '<!-- govnote:start -->', '<!-- govnote:end -->'


def main(apply=False):
    n = 0
    for slug, items in NOTES.items():
        f = 'dates/gov/%s/index.html' % slug
        if not os.path.exists(f):
            print('SKIP', f); continue
        orig = open(f, encoding='utf-8').read()
        s = orig
        s = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE) + r'\n?', '', s, flags=re.S)
        for where, html in items:
            blk = OPEN + html + CLOSE
            if where == 'intro':
                m = re.search(r'</h1>', s)
                if not m: print('SKIP intro', slug); continue
                s = s[:m.end()] + '\n' + blk + s[m.end():]
            elif where.startswith('after-table:'):
                name = where.split(':', 1)[1]
                m = re.search(r'<h2>[^<]*' + re.escape(name) + r'[^<]*</h2>.*?</table>', s, re.S)
                if not m: print('SKIP table', slug, name); continue
                s = s[:m.end()] + '\n' + blk + s[m.end():]
            n += 1
        if apply and s != orig:
            open(f, 'w', encoding='utf-8').write(s); globals()['_changed'] = globals().get('_changed', 0) + 1
    print('سطور اتحطت:', n, '| صفحات اتغيّرت:', globals().get('_changed', 0))
    return 0


if __name__ == '__main__':
    sys.exit(main('--apply' in sys.argv))
