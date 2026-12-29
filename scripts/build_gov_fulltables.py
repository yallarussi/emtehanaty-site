#!/usr/bin/env python3
"""الجداول الكاملة للمحافظة بتتحط جوه صفحة المحافظة اللي في /dates/gov/.

قرار المكتب ٢٧ ديسمبر: القليوبية عندها عيلتين — /gov/qalyubia/ فيها ١٤ جدول من
مستند المديرية، و/dates/gov/qalyubia/ فيها ٦ جداول مدى (١٢ صف). التحويل قبل النقل
بيضيّع الجداول، فالنقل الأول: نفس الجداول الـ١٤ بتتولد هنا من نفس مصدر /gov/
(data/schedules-jan2027.json) بنفس الرسمة، وبعدها ٣٠١ من العيلة التانية.

الكتابة بين علامتين في الصفحة، فإعادة التوليد بتمسح وبتكتب من الأول:

    python3 scripts/build_gov_fulltables.py [--apply]
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_gov_pages import DATA, table  # نفس الراسم، مش نسخة تانية

START = '<!-- fulltables:start -->'
END = '<!-- fulltables:end -->'

# (slug, الاسم في الصفحة, المفتاح في الداتا)
FULL = [('qalyubia', 'القليوبية', 'القليوبية')]


def block_for(slug, key=None):
    """بلوك الجداول الكاملة لمحافظة — بيتحقن في الصفحة اللي بتتولد، مش بيتلزق بعدها."""
    key = key or dict((x[0], x[2]) for x in FULL)[slug]
    groups = [g for g in DATA['groups'] if g['gov'] == key]
    rows = sum(len(g['rows']) for g in groups)
    block = [START,
             '<section class="gsec"><h2 id="fulltables">الجداول الكاملة من مستند المديرية</h2>',
             '<p class="muted" style="font-size:13px">%d جدول · %d صف، منقولة من صور المستند الصادر من المديرية '
             'والموقّع. نفس الجداول اللي كانت على <code>/gov/%s/</code> قبل ما تتنقل هنا.</p>'
             % (len(groups), rows, slug)]
    block += [table(g) for g in groups]
    block += ['</section>', END]
    return '\n'.join(block)


def main(apply_):
    for slug, name, key in FULL:
        path = 'dates/gov/%s/index.html' % slug
        s = open(path, encoding='utf-8').read()
        if START not in s or END not in s:
            print('مفيش علامات في', path)
            continue
        groups = [g for g in DATA['groups'] if g['gov'] == key]
        rows = sum(len(g['rows']) for g in groups)
        block = [START,
                 '<section class="gsec"><h2 id="fulltables">الجداول الكاملة من مستند المديرية</h2>',
                 '<p class="muted" style="font-size:13px">%d جدول · %d صف، منقولة من صور المستند الصادر من المديرية '
                 'والموقّع. نفس الجداول اللي كانت على <code>/gov/%s/</code> قبل ما تتنقل هنا.</p>'
                 % (len(groups), rows, slug)]
        block += [table(g) for g in groups]
        block += ['</section>', END]
        new = s[:s.index(START)] + '\n'.join(block) + s[s.index(END) + len(END):]
        if apply_:
            open(path, 'w', encoding='utf-8').write(new)
        print('%-10s جداول=%d صفوف=%d %s' % (slug, len(groups), rows, 'اتكتبت' if apply_ else 'تقرير فقط'))


if __name__ == '__main__':
    main('--apply' in sys.argv)
