#!/usr/bin/env python3
"""سطر «أول امتحان» في /dates/ لازم يقول نفس اليوم اللي سطر الامتحان تحته بيقوله.

العيب اللي بيمنعه: بورسعيد كان سطرها «أول امتحان السبت ٩ يناير» واللي تحته
«أول امتحانات بورسعيد: السبت ٢ يناير» — تاريخين بينهم ٢٠٠ حرف، والاتنين صح
بنطاقين مختلفين، والقارئ مش هيقدر يعرف لوحده.

القاعدة: التاريخين متساويين، إلا لو السطر سمّى نطاقه («للمواد الأساسية») وسطر
أول امتحان سمّى نطاقه كمان — ساعتها الاختلاف مقبول لو السطر الأساسي متأخر.
وأي عدد صفوف مكتوب على السطر لازم يساوي صفوف الجدول اللي تحته بالظبط.

    python3 scripts/gate_first_exam_line.py dates/index.html
"""
import re, sys

MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
DATE = re.compile(r'(\d{1,2})\s*(' + '|'.join(MON) + r')\s*(20\d\d)?')
SCOPE_HEAD = 'للمواد الأساسية'
SCOPE_LEAD = ('ما تضافش', 'ما بتتضافش', 'خارج المجموع', 'ما لا يضاف')


def iso(text, default_year=2027):
    m = DATE.search(text.translate(AR))
    if not m:
        return None
    return '%04d-%02d-%02d' % (int(m.group(3) or default_year), MON.index(m.group(2)) + 1, int(m.group(1)))


def sections(s):
    out = []
    for m in re.finditer(r'<h2 id="([a-z]+)"', s):
        end = s.find('<h2 id=', m.end())
        out.append((m.group(1), s[m.start():end if end > 0 else len(s)]))
    return out


def main(path):
    s = open(path, encoding='utf-8').read()
    bad, checked = [], 0
    for slug, sec in sections(s):
        lead = re.search(r'<p class="lead"[^>]*data-lead-date="(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</p>', sec, re.S)
        head = re.search(r'<p>مواعيد [^<]{2,25}? من المصدر: أول امتحان.*?</p>', sec, re.S)
        if not lead or not head:
            continue
        checked += 1
        h, l = head.group(0), lead.group(2)
        hd, ld = iso(h), lead.group(1)
        if hd and ld and hd != ld:
            scoped = SCOPE_HEAD in h and any(k in l for k in SCOPE_LEAD) and hd > ld
            if not scoped:
                bad.append((slug, 'سطر أول امتحان %s · سطر الامتحان %s' % (hd, ld)))
        cnt = re.search(r'على\s*([٠-٩0-9]+)\s*صف', h)
        if cnt:
            t = re.search(r'<table class="tbl">.*?</table>', sec, re.S)
            rows = t.group(0).count('<tr') - 1 if t else 0
            if int(cnt.group(1).translate(AR)) != rows:
                bad.append((slug, 'السطر بيقول %s صف والجدول فيه %d' % (cnt.group(1), rows)))
    if bad:
        print('FAIL gate_first_exam_line: %d مشكلة في %d محافظة اتفحصت' % (len(bad), checked), file=sys.stderr)
        for slug, why in bad:
            print('   %s — %s' % (slug, why), file=sys.stderr)
        return 1
    print('OK: %d محافظة ليها السطرين — أول امتحان متطابق (أو نطاق مسمّى في الاتنين)، وكل عدد صفوف مطابق لجدوله' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dates/index.html'))
