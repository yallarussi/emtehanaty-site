#!/usr/bin/env python3
"""بلوك «ورق صفك» على صفحات المواعيد — ١٢ لينك لصفحات الصفوف.

صفحات المواعيد (/dates/ والـ٧ محافظات) كانت بتخلص عند الجدول: صفر لينك لـ/g/،
يعني الطالب اللي داخل من «جدول امتحانات القاهرة» ملقاش طريق لورق صفه.

البلوك بيتحط بعد آخر جدول وقبل أي محتوى تاني (المصادر/الصور/الخبر).
الأسماء والمسارات من السبيكة (dates-grade-block-spec)، ومتأكدة من <h1> كل صفحة.

    python3 scripts/add_dates_grade_block.py [--dry]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOVS = ['asyut', 'beheira', 'cairo', 'giza', 'minya', 'qena', 'sharqia']
PAGES = ['dates'] + ['dates/gov/%s' % g for g in GOVS]
GRADES = [('p1', 'الأول الابتدائي'), ('p2', 'الثاني الابتدائي'), ('p3', 'الثالث الابتدائي'),
          ('p4', 'الرابع الابتدائي'), ('g5p', 'الخامس الابتدائي'), ('g6p', 'السادس الابتدائي'),
          ('g1p', 'الأول الإعدادي'), ('g2p', 'الثاني الإعدادي'), ('g3p', 'الثالث الإعدادي'),
          ('g1s', 'الأول الثانوي'), ('g2s', 'الثاني الثانوي'), ('g3s', 'الثالث الثانوي')]
MARK = 'related--grades'


def end_of_section(s, marker):
    """آخر موضع بعد قفل الـ<section> اللي فيه العلامة (بحساب التعشيش)."""
    i = s.find(marker)
    if i < 0:
        return -1
    start = s.rfind('<section', 0, i)
    if start < 0:
        return -1
    depth, pos = 0, start
    while True:
        nxt_open = s.find('<section', pos + 1)
        nxt_close = s.find('</section>', pos + 1)
        if nxt_close < 0:
            return -1
        if 0 <= nxt_open < nxt_close:
            depth += 1
            pos = nxt_open
        else:
            if depth == 0:
                return nxt_close + len('</section>')
            depth -= 1
            pos = nxt_close


def block(links):
    lis = ''.join('    <li><a href="/g/%s/">كل ورق %s</a></li>\n' % (slug, name) for slug, name in links)
    return ('<section class="related related--grades" aria-labelledby="grades-h">\n'
            '<h2 id="grades-h">ورق صفك</h2>\n'
            '<ul class="rel-nav">\n%s</ul>\n</section>\n' % lis)


def main(dry):
    done = []
    for page in PAGES:
        p = os.path.join(ROOT, page, 'index.html')
        s = open(p, encoding='utf-8').read()
        if MARK in s:
            print('%-20s فيه البلوك خلاص' % page)
            continue
        have = set()
        for m in __import__('re').finditer(r'href="(/g/[a-z0-9\-]+/)"', s):
            have.add(m.group(1))
        links = [(sl, nm) for sl, nm in GRADES if '/g/%s/' % sl not in have]
        if not links:
            print('%-20s كل الصفوف موصولة' % page)
            continue
        if page == 'dates':
            # /dates/ فيها ٣٩ جدول مش متلفّفين في sections؛ القسم اللي فيه جدول
            # الصفوف هو id="grade-pages"، فالبلوك بيتحط بعد ما يقفل — تحت الجدول
            # وقبل باقي المحتوى، مش في آخر صفحة ٩٠٠ سطر.
            at = end_of_section(s, 'id="grade-pages"')
        else:
            # تحت آخر جدول: بعد ما نقفل الغلاف بتاعه (div/section) وقبل أي
            # محتوى تاني (المصادر، الصور، الخبر الأصلي).
            t = s.rfind('</table>')
            at = t + len('</table>') if t >= 0 else -1
            while at > 0:
                m = __import__('re').match(r'\s*</(div|section)>', s[at:])
                if not m:
                    break
                at += m.end()
        if at is None or at < 0:
            print('%-20s STOP: مفيش مكان للبلوك' % page)
            return 1
        s2 = s[:at] + '\n' + block(links) + s[at:]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        done.append((page, len(links)))
    for page, n in done:
        print('%-20s +%d لينك' % (page, n))
    print('صفحات اتعدّلت: %d | لينكات مضافة: %d' % (len(done), sum(n for _, n in done)))
    return 0


if __name__ == '__main__':
    sys.exit(main('--dry' in sys.argv))
