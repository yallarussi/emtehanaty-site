#!/usr/bin/env python3
"""تاريخ «آخر فحص» على صفحة المواعيد بيتولّد من الـJSON، مش مكتوب بالإيد.

الصفحة كانت بتوصل من المكتب بتاريخ مكتوب جوّاها. لو المصدر اتحدّث والتاريخ فضل
زي ما هو، الصفحة بتكدب على الزائر — والتاريخ اللي بيكدب أسوأ من مفيش تاريخ.

    python3 scripts/build_dates.py            # يحدّث dates/index.html من الـJSON
    python3 scripts/build_dates.py --check    # يفشل لو الاتنين مش متطابقين
"""
import json, os, re, subprocess, sys

JSON_PATH = 'assets/data/dates-2027.json'
GOVS_PATH = 'assets/data/dates-govs.json'
AR = '٠١٢٣٤٥٦٧٨٩'


def ar(n):
    """أرقام الصفحة عربية-هندية زي باقي الموقع.

    ١ يناير ٢٠٢٧: قرار الموقع كله إن الأرقام المعروضة عربية-هندية (٣٢١٣ صفحة)،
    والقرار القديم هنا (لاتيني على /dates/ بس) بقى استثناء بيخلط الصفحة مع نفسها:
    السطر اللي بيتولّد كان بيطلع «30 ديسمبر 2026» جنب «٣٠ ديسمبر ٢٠٢٦» في نفس البلوك.
    """
    return str(n).translate(str.maketrans('0123456789', AR))


def counter_from_data():
    """العدّاد بيتحسب من data/dates-govs.json، مش مكتوب في الـHTML.

    أول محافظة تعلن بكرة بتتغيّر في الملف، والعدّاد بيتولّد صح في البناء.
    """
    govs = json.load(open(GOVS_PATH, encoding='utf-8'))['governorates']
    total = len(govs)
    on = [g for g in govs if g['class'] != 'waiting']
    kinds = {'official': 0, 'statement': 0, 'news': 0}
    for g in on:
        kinds[g['class']] = kinds.get(g['class'], 0) + 1
    waiting = [g['name'] for g in govs if g['class'] == 'waiting']
    return total, len(on), kinds['official'], kinds['statement'], kinds['news'], waiting
PAGE = 'dates/index.html'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%s %s %s' % (ar(d), MONTHS[m - 1], ar(y))


def last_data_edit():
    """«آخر فحص» = آخر مرة راجعنا فيها المصادر الرسمية — مش آخر تعديل على الصفحة.

    الحقل `sources_reviewed` في بيانات المواعيد. لو مش موجود، البناء يفشل — عشان مفيش
    تاريخ يتولّد من حاجة تانية ويبقى دعوى مش قياس. (التاريخ ده كان بيتكتب بالإيد فرجع
    لـ٢٢ ديسمبر بعد مراجعة ٢٥، وده اللي خلّاه دعوى حداثة أقدم من المحتوى.)
    """
    data = json.load(open(JSON_PATH, encoding='utf-8'))
    iso = data.get('sources_reviewed')
    return iso if re.match(r'^\d{4}-\d{2}-\d{2}$', str(iso or '')) else None


def main(argv):
    iso = last_data_edit()
    if not iso:
        print('FAIL: مفيش sources_reviewed في %s' % JSON_PATH)
        return 1
    want = arabic_date(iso)
    short = want.rsplit(' ', 1)[0]          # «22 ديسمبر» بلا السنة، للوصف
    s = open(PAGE, encoding='utf-8').read()
    out = s
    total, on, official, statement, news, waiting = counter_from_data()
    pat = re.compile(r'[٠-٩0-9]+ محافظة، <b>[٠-٩0-9]+ أعلنت</b>: <b>[٠-٩0-9]+</b> عندهم <b>جدول رسمي</b>.*?<b>[٠-٩0-9]+</b> عندهم <b>بيان أو تغطية صحفية</b>.*?<b>[٠-٩0-9]+</b> عندهم <b>خبر اعتماد</b>', re.S)
    def repl(m):
        return '%s محافظة، <b>%s أعلنت</b>: <b>%s</b> عندهم <b>جدول رسمي</b>' % (ar(total), ar(on), ar(official))
    # الجزء اللي بعد كده من الجملة بيتساب زي ما هو (النص) — الأرقام بس هي اللي بتتغيّر
    m = pat.search(out)
    if not m:
        # ٢ يناير ٢٠٢٧: جملة العدّاد اتغيّرت شكلها («٢٧ محافظة. تحت جدول واحد: …») والمولّد
        # وقف يشتغل خالص، فسطر «آخر تحديث» فضل تاريخ مكتوب بالإيد. الشكل الجديد بيتقبل
        # كبديل، والشرط الجوهري زي ما هو: الرقم بيتولّد من الداتا مش من الـHTML.
        alt = re.search(r'[٠-٩0-9]+ محافظة\. تحت جدول واحد', out)
        if alt:
            out = out.replace(alt.group(0), '%s محافظة. تحت جدول واحد' % ar(total), 1)
        else:
            print('FAIL: العدّاد مش موجود في %s' % PAGE)
            return 1
    seg = m.group(0) if m else ''
    spans = [(x.start(), x.end()) for x in re.finditer(r'[٠-٩0-9]+', seg)]
    if len(spans) >= 5:
        # الاستبدال بالمكان، مش بالنص: «٢٧» بتتكرر في الجملة، والاستبدال النصي بيحط الرقم في الخانة الغلط
        seg2 = seg
        for (a, b), new in sorted(zip(spans[:5], [ar(total), ar(on), ar(official), ar(statement), ar(news)]), reverse=True):
            seg2 = seg2[:a] + new + seg2[b:]
        out = out.replace(seg, seg2)
    # جملة «لسه ما أعلنتش» بتتولّد من نفس الداتا: كانت مكتوبة بالإيد وفضلت تقول
    # «والسويس لسه ما أعلنتش» بعد ما السويس أعلنت. لو مفيش محافظات مستنية، بتتشال.
    wpat = re.compile(r'\s*<b>[^<]*لسه ما أعلنتش\.</b>')
    want_w = (' <b>و' + ' و'.join(waiting) + ' لسه ما أعلنتش.</b>') if waiting else ''
    if wpat.search(out):
        out = wpat.sub(want_w, out, count=1)
    dist_page = os.path.join('dist', PAGE)
    # سطر «آخر فحص» الظاهر + سطر «آخر فحص للصفحة» في بلوك الثقة — الاتنين من نفس المصدر
    out = re.sub(r'(آخر فحص: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), out)
    out = re.sub(r'(آخر فحص للصفحة: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), out)
    # «آخر تحديث» كان مكتوب بالإيد (٣١ ديسمبر ٢٠٢٦) ومش متولّد من حاجة، وفضل يقول
    # تاريخ بعد ما الداتا اتغيّرت. بقى بيتولّد من sources_reviewed، واسمه بقى بيقول
    # هو بيقيس إيه: تاريخ الداتا، مش تاريخ تعديل الصفحة (ده «آخر فحص للصفحة»).
    out = re.sub(r'آخر تحديث: (<bdi dir="ltr">)[^<]*(</bdi>)',
                 lambda m: 'آخر تحديث للبيانات: ' + m.group(1) + want + m.group(2), out)
    # الوصف في الميتا الثلاثة (description / og / twitter)
    out = re.sub(r'(محدّث )\d+ [ء-ي]+', lambda m: m.group(1) + short, out)
    if '--check' in argv:
        # البوابة لازم تفحص الملف اللي بيتنشر فعلًا. dist مش بيتولّد من المصدر في البناء،
        # فتاريخ مكتوب بالإيد في dist كان بيعدّي من غير ما حد يشوفه.
        if os.path.exists(dist_page):
            d = open(dist_page, encoding='utf-8').read()
            d_out = d
            d_out = re.sub(r'(آخر فحص: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), d_out)
            d_out = re.sub(r'(آخر فحص للصفحة: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), d_out)
            d_out = re.sub(r'آخر تحديث: (<bdi dir="ltr">)[^<]*(</bdi>)',
                           lambda m: 'آخر تحديث للبيانات: ' + m.group(1) + want + m.group(2), d_out)
            if d_out != d:
                print('FAIL: %s فيه تاريخ مش متولّد من sources_reviewed (لازم «%s»)' % (dist_page, want))
                return 1
        if out != s:
            print('FAIL: %s مش متولّد من آخر تعديل على البيانات (لازم «%s»)' % (PAGE, want))
            return 1
        print('OK: تاريخ الصفحة متولّد من آخر تعديل على البيانات («%s»)' % want)
        return 0
    if out != s:
        open(PAGE, 'w', encoding='utf-8').write(out)
        print('updated %s to «%s»' % (PAGE, want))
    else:
        print('already «%s»' % want)
    if os.path.exists(dist_page):
        d = open(dist_page, encoding='utf-8').read()
        d2 = re.sub(r'(آخر فحص: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), d)
        d2 = re.sub(r'(آخر فحص للصفحة: <bdi dir="ltr">)[^<]*(</bdi>)', lambda m: m.group(1) + want + m.group(2), d2)
        d2 = re.sub(r'آخر تحديث: (<bdi dir="ltr">)[^<]*(</bdi>)',
                    lambda m: 'آخر تحديث للبيانات: ' + m.group(1) + want + m.group(2), d2)
        if d2 != d:
            open(dist_page, 'w', encoding='utf-8').write(d2)
            print('fixed %s too' % dist_page)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
