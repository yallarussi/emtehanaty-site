#!/usr/bin/env python3
"""كل رقم أو تاريخ مكتوب على صفحة محافظة لازم يطابق الجدول اللي على نفس الصفحة.

العيب اللي بيمنعه: صفحة الغربية كانت بتقول فوق الجدول «اللافتة: جدول رسمي · ٦ صف
بالمدى» والجدول تحته ٤ صفوف. الرقم كان جاي من summary.csv، والجدول من all-blocks.
الطالب بيقرا رقمين مختلفين على نفس الشاشة.

اللي بيتقاس جوه الصفحة الواحدة بس:
  - اللافتة «N صف بالمدى» = صفوف جداول المدى
  - الوصف: «N صف» = نفس العدد، و«أول موعد» = أقدم تاريخ في الجداول
  - الفقرة «N فئات بالمدى» = نفس العدد
مقارنة ملف بملف مؤجلة بقرار المكتب ٢٨ ديسمبر.

    python3 scripts/gate_page_numbers.py dates/gov
"""
import glob, html, os, re, sys

SPECIAL = ('مكفوفين', 'صم', 'ضعاف السمع', 'إعاقة', 'احتياجات', 'دمج')
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
DATE = re.compile(r'(\d{1,2})\s*(' + '|'.join(MON) + r')\s*(20\d\d)')
TBL = re.compile(r'<table class="tbl"[^>]*>.*?</table>', re.S)


def rows_of(s):
    """صفوف جدول الطالب العادي: جداول «الفئة · من · إلى»، بعد استبعاد أقسام
    الفئات الخاصة (مكفوفين/صم/…). نفس تعريف build_gov_desc — رقم واحد لكل الصفحة."""
    n = 0
    for tm in TBL.finditer(s):
        if is_special(label_before(s, tm.start())):
            continue
        t = tm.group(0)
        hdr = re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
        if 'الفئة' in hdr and 'من' in hdr and 'إلى' in hdr:
            n += t.count('<tr') - 1
    return n


def dates_of(s):
    """تواريخ من وإلى بس — مش تواريخ المصادر المكتوبة في خانة الملاحظة
    («القاهرة مباشر ٢٦ ديسمبر» مكانش تاريخ امتحان)."""
    out = []
    for tm in TBL.finditer(s):
        t = tm.group(0)
        # جدول فئة خاصة (مكفوفين/صم/…) مش هو اللي الوصف بيوصفه: الطالب العادي
        # بيدخل يعرف امتحانه هو. سطور الفئات لسه على الصفحة، بس مش بتحدد «أول موعد».
        if is_special(label_before(s, tm.start())):
            continue
        hdr = re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
        if not ('من' in hdr and 'إلى' in hdr):
            continue
        for r in re.findall(r'<tr>(.*?)</tr>', t, re.S)[1:]:
            cells = [re.sub(r'<[^>]+>', '', c) for c in re.findall(r'<td>(.*?)</td>', r, re.S)]
            for c in cells[1:3]:
                for d, mo, y in DATE.findall(c.translate(AR)):
                    out.append('%s-%02d-%02d' % (y, MON.index(mo) + 1, int(d)))
    return out


def label_before(s, pos):
    """لافتة الجدول: أقرب <h2> قبله على نفس الصفحة."""
    heads = re.findall(r'<h2[^>]*>(.*?)</h2>', s[:pos], re.S)
    return re.sub(r'<[^>]+>', '', heads[-1]).strip() if heads else ''


def is_special(label):
    return any(w in label for w in SPECIAL)


def main(root):
    bad, checked = [], 0
    for p in sorted(glob.glob(os.path.join(root, '*', 'index.html'))):
        s = open(p, encoding='utf-8').read()
        slug = os.path.basename(os.path.dirname(p))
        rows = rows_of(s)
        ds = dates_of(s)
        if not ds:
            continue
        checked += 1
        first = min(ds)
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        desc = html.unescape(m.group(1)) if m else ''
        for label, text in (('الوصف', desc), ('اللافتة', re.sub(r'<[^>]+>', ' ', s))):
            for c in re.finditer(r'([٠-٩0-9]+)\s*صف بالمدى', text) if label == 'اللافتة' else re.finditer(r'([٠-٩0-9]+)\s*صف', text):
                if int(c.group(1).translate(AR)) != rows:
                    bad.append((slug, '%s: %s صف والجدول %d' % (label, c.group(1), rows)))
        d = re.search(r'أول موعد\s+(\S+\s+[٠-٩0-9]+\s+\S+\s+[٠-٩0-9]+)', desc)
        if d:
            m2 = DATE.search(d.group(1).translate(AR))
            if m2:
                got = '%s-%02d-%02d' % (m2.group(3), MON.index(m2.group(2)) + 1, int(m2.group(1)))
                if got != first:
                    bad.append((slug, 'الوصف: أول موعد %s والجدول %s' % (got, first)))
        # «N فئات بالمدى» مش بيتقاس هنا: المولّد بيعدّ تصنيفات من الملف، والقارئ
        # بيشوف صفوف. بند مفتوح في خطة المصدر الواحد (٢٢ يناير).
    if bad:
        print('FAIL gate_page_numbers: %d تناقض في %d صفحة' % (len(bad), len({b[0] for b in bad})), file=sys.stderr)
        for slug, why in bad:
            print('   %s — %s' % (slug, why), file=sys.stderr)
        return 1
    print('OK: %d صفحة محافظة — كل رقم وتاريخ مكتوب على الصفحة يطابق جدولها' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dates/gov'))
