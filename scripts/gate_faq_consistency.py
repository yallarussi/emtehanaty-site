#!/usr/bin/env python3
"""بوابة: جواب الـFAQ عن «جدول صفوف النقل» لازم يكون واحد في كل الصفحات، ومطابق للنص المعتمد.

السبب: نفس الجواب متكرر في JSON-LD على ٩ صفحات (دي اللي جوجل بيقراها) وفي البلوك الظاهر
على /dates/. تعديل صفحة واحدة بيسيب النسبة القديمة شغالة في البحث وفي الصفحات التانية.
البوابة بتقرا dist — اللي بيتنشر فعلًا — مش المصدر.
"""
import glob, json, re, sys

CANON = ("بالنسبة لصفوف النقل: الوزارة حددت الإطار الزمني في الخريطة الزمنية للعام 2026/2027 "
         "— 9–14 يناير — والجدول التفصيلي بتصدره كل مديرية ويعتمده المحافظ. "
         "أما الشهادة الإعدادية فجدولها موحّد من الوزارة.")
# تلات مصادر مستقلة للخريطة الزمنية: الخريطة نفسها مش منشورة على موقع الوزارة،
# فالسند صحافة — والسطر لازم يقول مين نشرها، وإلا القارئ يفتكرها صفحة وزارية.
SOURCES = ['elwatannews.com/news/details/8353507', 'masrawy.com/news/education', 'shorouknews.com/news/view.aspx']
SOURCE_LINE = "المصدر: الخريطة الزمنية للعام الدراسي 2026/2027، المعلنة سبتمبر 2026"
GRADE_NOTE = "التقويم بيقول 16–21 يناير، والجدول الموحّد بيبدأ 14 يناير"
# جواب «مفيش جدول واحد للصفوف كلها» — ده الجواب على سؤال الزائر، مش تفصيلة
ONE_TABLE = "مفيش جدول واحد للصفوف كلها على مستوى الجمهورية"
ARABIC_DIGITS = re.compile(r'[\u0660-\u0669]')
QKEY = "صفوف النقل واحد لكل المحافظات"
DEAD = "لأ — الإطار الزمني من الوزارة"
EXPECTED = sorted([
    'dates/index.html', 'dates/g1p/index.html', 'dates/g1s/index.html',
    'dates/g2p/index.html', 'dates/g2s/index.html', 'dates/g3p/index.html',
    'dates/g5p-g6p/index.html', 'dates/p1-p3/index.html', 'dates/p4/index.html',
])

def faq_answer(path):
    s = open(path, encoding='utf-8').read()
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        if isinstance(d, dict) and d.get('@type') == 'FAQPage':
            for q in d.get('mainEntity', []):
                if QKEY in (q.get('name') or ''):
                    out.append(((q.get('acceptedAnswer') or {}).get('text') or '').strip())
    return s, out

fails = []
found = []
for path in sorted(glob.glob('dist/**/index.html', recursive=True)):
    s, answers = faq_answer(path)
    if DEAD in s:
        fails.append('%s: النسبة القديمة لسه موجودة («%s»)' % (path, DEAD))
    if path[len('dist/'):] in EXPECTED:
        ar = ARABIC_DIGITS.findall(s)
        if ar:
            fails.append('%s: %d رقم عربي — صفحات /dates/ لاتينية كلها زي الجداول' % (path, len(ar)))
    if answers:
        found.append(path[len('dist/'):])
        for a in answers:
            if a != CANON:
                fails.append('%s: الجواب مش مطابق للنص المعتمد\n  عندها: %s' % (path, a))
if found != EXPECTED:
    fails.append('الـFAQPage موجود في %d صفحة مش %d: %s' % (len(found), len(EXPECTED),
                 sorted(set(EXPECTED) ^ set(found))))

# البلوك الظاهر على /dates/ لازم يقول نفس الكلام
vis = open('dist/dates/index.html', encoding='utf-8').read()
if CANON not in vis:
    fails.append('dist/dates/index.html: النص الظاهر مش مطابق للنص المعتمد')
for u in SOURCES:
    if u not in vis:
        fails.append('dist/dates/index.html: مصدر ناقص (%s) — الخريطة بتتسند بتلات مصادر' % u)
if SOURCE_LINE not in vis:
    fails.append('dist/dates/index.html: سطر المصدر مش بالنص المعتمد')
if ONE_TABLE not in vis:
    fails.append('dist/dates/index.html: جملة «%s» مش موجودة في بلوك باقي المحافظات' % ONE_TABLE)
if GRADE_NOTE not in vis:
    fails.append('dist/dates/index.html: تفسير ١٤ مقابل ١٦ جنب رقم الإعدادية ناقص')

if fails:
    print('gate_faq_consistency: FAIL')
    for f in fails:
        print(' -', f)
    sys.exit(1)
print(json.dumps({'gate': 'ok', 'pages': len(found), 'canon_chars': len(CANON)}, ensure_ascii=False))
