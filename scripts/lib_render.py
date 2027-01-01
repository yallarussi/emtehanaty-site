#!/usr/bin/env python3
"""دوال العرض المشتركة: أرقام عربية في النص، وهيدر العدّادات بتلات خانات.

**مكان واحد لكل حاجة** — أي صفحة أو مولّد محتاج يحوّل أرقام أو يكتب هيدر، بينادي هنا.
السبب (١ يناير ٢٠٢٧): الأرقام كانت بتتكتب بنظامين على نفس الموقع (٩٠ صفحة هيدرها
لاتيني والباقي عربي)، والهيدرز كانت مكتوبة بإيد في ١٢ صفحة بتقسيم مختلف كل مرة.
"""
import re

AR = '٠١٢٣٤٥٦٧٨٩'
EN = '0123456789'
AR2EN = str.maketrans(AR, EN)

# تلات خانات للهيدر — قرار المستخدم ١ يناير ٢٠٢٧
BUCKETS = (
    ('ورقة امتحان', ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'نموذج اختبار', 'نموذج استرشادي',
                     'نموذج استرشادي (غير رسمي)', 'امتحان تجريبي', 'كراسة امتحان')),
    ('إجابات', ('نموذج إجابة', 'كراسة إجابة')),
    ('حزمة ملفات', ('حزمة ملفات', 'حزمة دمج')),
)
FORMS = {                      # «رقم + صيغة» دايماً — المثنى مفيش فيه رقم فمينفعش يتقارن
    'ورقة امتحان': ('ورقة امتحان', 'أوراق امتحان'),
    'إجابات': ('إجابة', 'إجابات'),
    'حزمة ملفات': ('حزمة ملفات', 'حزم ملفات'),
}


def form_for(bucket, n):
    """قاعدة العدّ العربي: ٣–١٠ جمع، والباقي مفرد (١ · ٢ · ١١+). والمثنى ممنوع:
    «إجابتان» مفيش فيها رقم، والبوابة مش هتقدر تقارنها."""
    one, many = FORMS[bucket]
    return many if 3 <= n <= 10 else one
TAG = re.compile(r'<[^>]+>')
LATIN = re.compile(r'[A-Za-z]')
WORD = re.compile(r'\S+')


def to_arabic_digits(text):
    """أرقام لاتينية → عربية في النص المعروض بس.

    الكلمة اللي فيها حرف لاتيني بتتساب زي ما هي: اسم ملف (`Assessments-1.pdf`) أو
    كود (`W6`) مش عدّاد، وتحويله بيكدب على المصدر. السنين (`2026/2027`) بتتحوّل.
    """
    out = []
    for w in re.split(r'(\s+)', text):
        if w.strip() and not LATIN.search(w):
            w = w.translate(str.maketrans(EN, AR))
        out.append(w)
    return ''.join(out)


def arabic_html(html):
    """يحوّل النص الظاهر في صفحة HTML: من غير سكربت، من غير ستايل، من غير أي attribute."""
    html = re.sub(r'<script\b.*?</script>', lambda m: m.group(0), html, flags=re.S | re.I)
    parts = []
    pos = 0
    for m in TAG.finditer(html):
        parts.append(('t', html[pos:m.start()]))
        parts.append(('x', m.group(0)))
        pos = m.end()
    parts.append(('t', html[pos:]))
    out = []
    skip = False
    for kind, chunk in parts:
        if kind == 'x':
            tag = chunk.lower()
            if re.match(r'<(script|style)\b', tag):
                skip = True
            elif re.match(r'</(script|style)\b', tag):
                skip = False
            out.append(chunk)
        else:
            out.append(chunk if skip else to_arabic_digits(chunk))
    return ''.join(out)


def header_text(counts):
    """هيدر من تصنيف العناصر: تلات خانات، رقم + صيغة، أرقام عربية.

    counts: {اسم التصنيف: العدد} — التصنيفات الخام من البيانات، والتجميع هنا.
    """
    tot = {}
    known = set()
    for bucket, members in BUCKETS:
        known |= set(members)
        known.add(bucket)
        # التصنيف ممكن ييجي خام بأسماء الأنواع، أو مجموع جاهز باسم الخانة — بنجمع
        # الأعضاء، وبنجمع اسم الخانة كمان لو مش عضو في نفسه (زي «إجابات»).
        n = sum(counts.get(k, 0) for k in members)
        if bucket not in members:
            n += counts.get(bucket, 0)
        if n:
            tot[bucket] = n
    # عنصر مالوش تصنيف في البيانات: بيتقال صريح بدل ما يختفي من المجموع
    unknown = sum(n for k, n in counts.items() if k not in known and k != 'بلا تصنيف')
    unknown += counts.get('بلا تصنيف', 0)
    parts = []
    for bucket, _ in BUCKETS:
        n = tot.get(bucket)
        if not n:
            continue
        parts.append('%s %s' % (str(n).translate(str.maketrans(EN, AR)), form_for(bucket, n)))
    if unknown:
        parts.append('%s بلا تصنيف' % str(unknown).translate(str.maketrans(EN, AR)))
    return ' · '.join(parts)
