#!/usr/bin/env python3
"""أرقام وصف صفحة المحافظة بتتولّد من الصفحة نفسها — الصياغة تفضل صياغة المكتب.

العيب اللي بيمنعه: الوصف كان جاي من عمود `description` في summary.csv، وفيه رقم صفوف
وتاريخ «أول موعد» مكتوبين بالإيد. ٤ محافظات (الغربية · الإسماعيلية · بورسعيد ·
القليوبية) كان جوجل بيعرض فيها تاريخ والصفحة بتقول تاريخ تاني.

مش بنعيد كتابة الوصف: بنستبدل بس الأرقام اللي فيه — عدد الصفوف، وأول موعد، وآخر
موعد — باللي الصفحة بترسمه فعلًا. أي كلمة تانية (من جدول رسمي / من بيان / معلن)
تفضل زي ما المكتب كتبها.

    python3 scripts/build_gov_desc.py .
"""
import glob, html, os, re, sys

SPECIAL_H2 = ('مكفوفين', 'صم', 'ضعاف السمع', 'إعاقة', 'احتياجات', 'دمج')
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TOAR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
DATE = re.compile(r'(\d{1,2})\s*(' + '|'.join(MON) + r')\s*(20\d\d)')


def esc(t):
    return html.escape(t, quote=True)


def day(d):
    import datetime
    dt = datetime.date(*d)
    return '%s %s %s %s' % (WD[dt.weekday()], str(dt.day).translate(TOAR), MON[dt.month - 1],
                            str(dt.year).translate(TOAR))


def main(root):
    changed, same = [], 0
    for p in sorted(glob.glob(os.path.join(root, 'dates', 'gov', '*', 'index.html'))):
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not m:
            continue
        old = html.unescape(m.group(1))
        # أقسام الفئات الخاصة (مكفوفين/صم/…) مش جزء من جدول الطالب العادي:
        # لا بتتعدّ في «N صف» ولا بتحدد «أول موعد».
        body = s
        for m2 in re.finditer(r'<section class="gsec">\s*<h2>(.*?)</h2>(.*?)</section>', s, re.S):
            if any(w in m2.group(1) for w in SPECIAL_H2):
                body = body.replace(m2.group(0), '', 1)
        tabs = re.findall(r'<table class="tbl"[^>]*>.*?</table>', body, re.S)
        # عدد «الصفوف» = صفوف جداول المدى (الصف · من · إلى · المصدر)، مش جداول
        # يوم بيوم (اليوم والتاريخ · المادة …) — دي مواد مش صفوف. صفحة مالهاش
        # جدول مدى، عددها مش مقيس من صفحتها، فبنسبه زي ما هو.
        # جداول المدى اللي بتتعدّ «صفوف»: اللي هيدرها «الفئة · من · إلى» — مش
        # جدول «الصف · من · إلى · المواد يوم بيوم» (ده صفوف مواد، ليه تسميته).
        # قبل كده كان بيعدّ الاتنين، فوصف القليوبية قال «١٩ صف» والجدول الأساسي ١٣.
        range_tabs = [t for t in tabs
                      if 'الفئة' in re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
                      and 'من' in re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
                      and 'إلى' in re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])]
        rows = sum(t.count('<tr') - 1 for t in range_tabs) if range_tabs else None
        ds = []
        # التواريخ من كل جدول فيه «من/إلى» — صف «المواد اللي ما تضافش» عند بورسعيد
        # `date_to` بتاعه فاضي (يوم واحد)، وكان بيتحسب مش موجود فيرفع أول موعد.
        for t in tabs:
            hdr = re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
            if not ('من' in hdr and 'إلى' in hdr):
                continue
            for r in re.findall(r'<tr>(.*?)</tr>', t, re.S)[1:]:
                cells = [re.sub(r'<[^>]+>', '', c) for c in re.findall(r'<td>(.*?)</td>', r, re.S)]
                for c in cells[1:3]:
                    for d, mo, y in DATE.findall(c.translate(AR)):
                        ds.append((int(y), MON.index(mo) + 1, int(d)))
        lead = re.search(r'data-lead-date="(\d{4})-(\d{2})-(\d{2})"', s)
        if not ds:
            continue
        first = (int(lead.group(1)), int(lead.group(2)), int(lead.group(3))) if lead else min(ds)
        last = max(ds)
        new = old
        # اللافتة على الصفحة نفسها: «اللافتة: جدول رسمي · ٦ صف بالمدى من جدول رسمي»
        # — الرقم ده جاي من summary.csv وكان بيخالف الجدول اللي تحته على نفس الصفحة
        # (الغربية ٦ والجدول ٤). بقى بيتحسب من الجدول. «صف يوم بيوم» مش بيتلمس.
        banner_fixed = None
        if rows is not None:
            bm = re.search(r'([٠-٩0-9]+)(\s*صف بالمدى)', s)
            if bm and int(bm.group(1).translate(AR)) != rows:
                banner_fixed = (bm.group(1), str(rows).translate(TOAR))
                s = s[:bm.start(1)] + banner_fixed[1] + s[bm.end(1):]
        cnt = re.search(r'([٠-٩0-9]+)\s*صف', new)
        if cnt and rows is None:
            # مفيش جدول مدى على الصفحة، فمفيش رقم مقيس منها: الرقم بيتشال.
            new = re.sub(r'([٠-٩0-9]+)\s*صف[^،]*،\s*', '', new, count=1)
        elif cnt:
            new = new[:cnt.start(1)] + str(rows).translate(TOAR) + new[cnt.end(1):]
        fm = re.search(r'أول موعد\s+\S+\s+[٠-٩0-9]+\s+\S+\s+[٠-٩0-9]+', new)
        if fm:
            new = new[:fm.start()] + 'أول موعد ' + day(first) + new[fm.end():]
        lm = re.search(r'آخر موعد\s+\S+\s+[٠-٩0-9]+\s+\S+\s+[٠-٩0-9]+', new)
        if lm:
            new = new[:lm.start()] + 'آخر موعد ' + day(last) + new[lm.end():]
        if new == old and not banner_fixed:
            same += 1
            continue
        if new == old:
            open(p, 'w', encoding='utf-8').write(s)
            changed.append((os.path.basename(os.path.dirname(p)), 'اللافتة: %s صف بالمدى' % banner_fixed[0],
                            'اللافتة: %s صف بالمدى' % banner_fixed[1]))
            continue
        s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda x: x.group(1) + esc(new) + x.group(2), s, count=1)
        s = re.sub(r'(property="og:description" content=")[^"]*(")', lambda x: x.group(1) + esc(new) + x.group(2), s, count=1)
        s = re.sub(r'(property="twitter:description" content=")[^"]*(")', lambda x: x.group(1) + esc(new) + x.group(2), s, count=1)
        open(p, 'w', encoding='utf-8').write(s)
        changed.append((os.path.basename(os.path.dirname(p)), old, new))
    for slug, old, new in changed:
        print('%-14s\n   كان: %s\n   بقى: %s' % (slug, old, new))
    print('اتغيّر %d · زي ما هو %d' % (len(changed), same))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
