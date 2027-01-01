#!/usr/bin/env python3
"""build_hub_counts — عدّاد صفحة الفهرس بيتحسب من الأوراق اللي جوّاها، مش مكتوب بالإيد.
صفحة فهرس زي `/g/g2s/` هيدرها بيقول «٣٧ نموذج استرشادي · ٥ مواصفات · ٣٤ كتاب · ٣٠٠ تقييم
أسبوعي». الأرقام دي كانت بتتكتب بالإيد، فأول ورقة تتضاف أو تتشال بيسيب الرقم غلط من غير
ما حد ياخد باله.

    python3 scripts/build_hub_counts.py            # يكتب
    python3 scripts/build_hub_counts.py --check    # يفشل لو الصفحة مش مطابقة للداتا
    python3 scripts/build_hub_counts.py --dry      # يقول هيتغيّر إيه من غير ما يكتب

المصدر: `data/doctype-verified.json` (نوع كل ورقة) + الأوراق الموصولة من صفحات الفهرس الأبناء.
"""
import json, os, re, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_counts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = os.path.join(ROOT, 'data/doctype-verified.json')
AR = '٠١٢٣٤٥٦٧٨٩'

# الوحدة في الهيدر → أنواع الأوراق اللي بتتعدّ. جدول صريح، مش تخمين في مكان تاني.
# الهيدر بيكتب الجمع كتير («٩ ورقات امتحان» · «٤ نماذج») — من غير الخرايط دي
# الصفحة كانت بتتعدّي من غير ما تتعدّ خالص.
UNIT_ALIAS = {
    'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة', 'ورقة امتحان': 'ورقة',
    'نماذج': 'نموذج استرشادي', 'نماذج استرشادية': 'نموذج استرشادي',
    'نماذج إجابة': 'نموذج إجابة',
    'تقييمات أسبوعية': 'تقييم أسبوعي',
    'ملفات': 'ملف', 'كتب': 'كتاب', 'مواصفات': 'مواصفة',
}

UNIT_KINDS = {
    # قواعد المكتب (٢٧ ديسمبر): الأنواع اللي الطالب مش بيفرّق بينها بتتدمج تحت لافتة
    # واحدة، و«غير رسمي» لافتة لوحدها مش مع الرسمي.
    'ورق امتحان': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي', 'نموذج اختبار'),
    'نماذج اختبار شهري': ('نموذج اختبار شهري',),
    'نموذج اختبار شهري': ('نموذج اختبار شهري',),
    'نماذج اختبار': ('نموذج اختبار',),
    'نموذج اختبار': ('نموذج اختبار',),
    'ورقة امتحان': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي', 'نموذج اختبار'),
    'ورقة': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي', 'نموذج اختبار'),
    'امتحان إدارة تعليمية': ('امتحان إدارة تعليمية',),
    'امتحان': ('امتحان',),
    'نماذج استرشادية (غير رسمي)': ('نموذج استرشادي (غير رسمي)',),
    'نموذج استرشادي (غير رسمي)': ('نموذج استرشادي (غير رسمي)',),
    'نماذج استرشادية': ('نموذج استرشادي',),
    'نموذج استرشادي': ('نموذج استرشادي',),
    'نماذج إجابة': ('نموذج إجابة', 'كراسة إجابة'),
    'نموذج إجابة': ('نموذج إجابة', 'كراسة إجابة'),
    'مواصفات': ('مواصفات الورقة',),
    'مواصفة': ('مواصفات الورقة',),
    'مواصفات الورقة': ('مواصفات الورقة',),
    'كتب': ('كتاب الطالب',),
    'كتاب': ('كتاب الطالب',),
    'كتاب الطالب': ('كتاب الطالب',),
    'تقييم أسبوعي': ('تقييم أسبوعي',),
    'تقييمات أسبوعية': ('تقييم أسبوعي',),
    'ملف': (),                      # كل الملفات الفريدة — الوحدة الموحّدة على الموقع
    'ملفات': (),
    'حزم ملفات': ('حزمة ملفات',),
    'حزمة دمج': ('حزمة ملفات',),
    'أداءات وتقييمات': ('أداءات وتقييمات',),
}


KNOWN_UNITS = set(UNIT_ALIAS) | set(UNIT_KINDS) | {'ملف', 'ملفات'}



# نوع الورقة في البيانات → لافتة الهيدر. أي نوع موجود في الشجرة ومش له لافتة بيطلع
# سيجمنت ناقص، فمجموع الأجزاء يقل عن عدد الملفات (g1s: ٢٥٣ مقابل ٢٧٣).
KIND_LABEL = {
    'كتاب الطالب': ('كتاب', 'كتابان', 'كتب', 'كتابًا'),
    'مواصفات الورقة': ('مواصفة', 'مواصفتان', 'مواصفات', 'مواصفة'),
    'أداءات وتقييمات': ('أداء وتقييم', 'أداءان وتقييمان', 'أداءات وتقييمات', 'أداء وتقييم'),
    'نموذج اختبار': ('نموذج اختبار', 'نموذجان', 'نماذج اختبار', 'نموذج اختبار'),
    'كراسة إجابة': ('كراسة إجابة', 'كراستا إجابة', 'كراسات إجابة', 'كراسة إجابة'),
    'حزمة ملفات': ('حزمة ملفات', 'حزمتان', 'حزم ملفات', 'حزمة ملفات'),
    'امتحان تجريبي': ('امتحان تجريبي', 'امتحانان تجريبيان', 'امتحانات تجريبية', 'امتحانًا تجريبيًا'),
}


# لافتة الهيدر → وحدة المانيفست. الاتنين لازم يستخدموا نفس الجدول، وإلا البوابة
# بتقارن «كتب» بـ«كتاب» وتفشل صفحة سليمة.
UNIT_NORM = {
    'ملفات': 'ملف', 'ملف': 'ملف',
    'كتب': 'كتاب', 'كتاب': 'كتاب', 'كتابا': 'كتاب', 'كتاب الطالب': 'كتاب',
    'ورقة': 'ورق امتحان', 'ورقة امتحان': 'ورق امتحان', 'ورقات امتحان': 'ورق امتحان',
    'ورق امتحان': 'ورق امتحان', 'ورقات': 'ورق امتحان',
    'مواصفة': 'مواصفة', 'مواصفات': 'مواصفة', 'مواصفات الورقة': 'مواصفة',
    'نماذج استرشادية': 'نماذج استرشادية', 'نموذج استرشادي': 'نماذج استرشادية',
    'نماذج': 'نماذج استرشادية', 'نموذج': 'نماذج استرشادية',
    'نماذج إجابة': 'نموذج إجابة', 'نموذج إجابة': 'نموذج إجابة',
    'كراسات إجابة': 'نموذج إجابة', 'كراسة إجابة': 'نموذج إجابة',
    'تقييم أسبوعي': 'تقييم أسبوعي', 'تقييمات أسبوعية': 'تقييم أسبوعي',
    'حزم ملفات': 'حزم ملفات', 'حزمة دمج': 'حزم ملفات',
    'نموذج اختبار شهري': 'نماذج اختبار شهري', 'نماذج اختبار شهري': 'نماذج اختبار شهري',
    'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية', 'امتحانات إدارة تعليمية': 'امتحان إدارة تعليمية',
    'أداءات وتقييمات': 'أداءات وتقييمات', 'نموذج اختبار': 'نموذج اختبار',
}


def kind_phrase(kind, n):
    one, two, few, many = KIND_LABEL.get(kind, (kind, kind, kind, kind))
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return '%s %s' % (ar(n), few)
    return '%s %s' % (ar(n), many)



# نوع الورقة في البيانات → الوحدة اللي بتتكتب في الهيدر. المانيفست بيعدّ لكل وحدة
# على حدة، والبوابة بتقارن كل جزء في الهيدر بوحدته — مفيش «صفحة صح وصفحة غلط».
KIND_TO_LABEL = {
    'كتاب الطالب': 'كتاب',
    'مواصفات الورقة': 'مواصفة',
    'تقييم أسبوعي': 'تقييم أسبوعي',
    'نموذج استرشادي': 'نماذج استرشادية',
    'نموذج استرشادي (غير رسمي)': 'نماذج استرشادية (غير رسمي)',
    'نموذج إجابة': 'نماذج إجابة',
    'كراسة إجابة': 'نماذج إجابة',
    'نموذج اختبار شهري': 'نماذج اختبار شهري',
    'نموذج اختبار': 'نموذج اختبار',
    'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية',
    'حزمة ملفات': 'حزم ملفات',
    'أداءات وتقييمات': 'أداءات وتقييمات',
}
for _k in ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي'):
    KIND_TO_LABEL.setdefault(_k, 'ورق امتحان')




def canon_unit(u):
    """اللافتة في الهيدر → الوحدة القانونية اللي المانيفست بيعدّ بيها."""
    u = UNIT_ALIAS.get(u, u)
    key = max((k for k in UNIT_KINDS if u.startswith(k)), key=len, default=None)
    return key or u

def got_old(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def is_hub(root, rel):
    # صفحة الفهرس = صفحتها فيها صفحات أبناء جوّاها (g/g3s/ فيه psychology/ …).
    # الاختبار القديم كان بيبص على الأقران في نفس المجلد، فصفحة مادة زي
    # g/g3s/psychology/ كانت بتتحسب فهرس وبتتعدّ ضد كل مواد الصف — ٩ في الهيدر
    # مقابل ٨ كروت على الصفحة كان بيعدّي من غير ما حد يشوفه.
    if not os.path.dirname(rel):
        return False
    here = os.path.join(root, rel, '') if not rel.endswith('index.html') else os.path.join(root, os.path.dirname(rel))
    try:
        return any(os.path.isfile(os.path.join(here, n, 'index.html')) for n in os.listdir(here))
    except OSError:
        return False


def child_links(root, rel):
    out = set()
    base = os.path.dirname(rel)
    for dp, _, fn in os.walk(os.path.join(root, base)):
        for f in fn:
            if f != 'index.html':
                continue
            q = os.path.join(dp, f)
            if os.path.relpath(q, root) == rel:
                continue
            s = open(q, encoding='utf-8', errors='replace').read()
            out |= {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
    return out


def page_links(root, rel, hub=None):
    """الكروت اللي الصفحة بتمثّلها.

    صفحة مادة = كروتها هي. صفحة باب = شجرتها كلها بلا تكرار (قرار المكتب ٣٠ ديسمبر:
    «الصف التالت الثانوي فيه كام ملف» = كل اللي يوصل له، والورقة الظاهرة تحت مادتين
    تتعدّ مرة واحدة بالـ/w/ id بتاعها).
    """
    if hub:
        # كروت الصفحة نفسها + كروت كل اللي تحتها، بلا تكرار بالـ/w/ id.
        # ٣٠ ديسمبر: /g/g1p/ بتطبع /w/emt-g1p-s01/ و s02/ على سطرها الأول ومش تحت أي
        # مادة — الشجرة من غير سطرها كانت بتطلع ٦٩ والصح ٧١.
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        own = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
        return own | child_links(root, rel)
    s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    return {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}


# عنوان القسم اللي الكارت تحته → الوحدة اللي الهيدر بيسمّيها.
SECTION_UNIT = (
    ('مواصفات', 'مواصفة'),
    ('كراسة إجابة', 'نموذج إجابة'), ('نماذج إجابة', 'نموذج إجابة'),
    ('نموذج إجابة', 'نموذج إجابة'),
    ('نموذج استرشادي', 'نماذج استرشادية'), ('نماذج استرشادية', 'نماذج استرشادية'),
    ('كتب الوزارة', 'كتاب'), ('كتاب الوزارة', 'كتاب'), ('كتاب الطالب', 'كتاب'),
    ('الكتب', 'كتاب'),
    ('ورق امتحان', 'ورق امتحان'), ('ورقة امتحان', 'ورق امتحان'), ('امتحانات', 'ورق امتحان'),
    ('ملفات', 'ملف'),
)


def ext_card_units(s):
    """كروت الصفحة اللي ببتدي ملف مش /w/ (عند الوزارة أو عندنا) — بعدّها بالوحدة.

    الكارت اللي قبله `<div class="doc">كتاب الطالب</div>` بيقول نوعه، وإلا بنقرا
    عنوان الكارت نفسه. ده اللي الهيدر بيعدّه فعلًا: «٥ ملفات» = ٥ كروت على الصفحة.
    """
    out = {}
    label = None
    for m in re.finditer(r'<div class="(doc|file)">(.*?)</div>', s, re.S):
        kind, body = m.group(1), m.group(2)
        if kind == 'doc':
            label = re.sub('<[^>]+>', ' ', body).strip()
            continue
        if '/w/' in body:
            continue
        href = re.search(r'href="([^"]+)"', body)
        if not href:
            continue
        text = label or ''
        text += ' ' + re.sub('<[^>]+>', ' ', body)
        unit = 'ملف'
        for word, u in SECTION_UNIT:
            if word in text:
                unit = u
                break
        out[unit] = out.get(unit, 0) + 1
    return out


def plan(root='dist'):
    kinds = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
    out = []
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in fn:
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            hub = is_hub(root, rel)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'(<h1[^>]*>.*?</h1>\s*<p class="h2sub">)(.*?)(</p>)', s, re.S)
            if not m:
                continue
            head = m.group(2)
            # «· نموذج اختبار» في آخر الهيدر لافتة من غير رقم: الرقم اللي قبلها مش
            # شامل النوع ده (g/g3s/chemistry: «٥ ورق امتحان · نموذج اختبار»).
            bare = re.search(r'·\s*نموذج اختبار\s*$', re.sub(r'<[^>]+>', '', head))
            # قاعدة العدّ واحدة: gate_counts.items_of (عنصر = div.file في الصفحة،
            # ولينك /w/ لصفحة مفيهاش الماركب؛ والهاب بيعدّ شجرته). قبل كده كان هنا
            # عدّ باللينكات بس، فاتنين بيحسبوا حاجتين مختلفين على نفس الصفحة.
            counts = Counter(gate_counts.items_of(root, rel, hub).values())
            pairs = []
            for pm in re.finditer(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي][ء-ي ]*)', head):
                raw = pm.group(2).strip()
                unit = UNIT_ALIAS.get(raw, raw)
                # «(غير رسمي)» لافتة لوحدها: اللي بعد الرقم «نماذج استرشادية (غير رسمي)»
                # نوعه مختلف عن «نماذج استرشادية». الـregex بيوقف عند القوس، فبنبص بعده.
                if head[pm.end():pm.end() + 14].lstrip().startswith('(غير رسمي)'):
                    unit = 'نماذج استرشادية (غير رسمي)'
                key = max((k for k in UNIT_KINDS if unit.startswith(k)), key=len, default=None)
                if not key:
                    continue
                want = sum(counts.get(k, 0) for k in UNIT_KINDS[key]) if UNIT_KINDS[key] else sum(counts.values())
                if bare and key in ('ورق امتحان', 'ورقة', 'ورقة امتحان'):
                    want -= counts.get('نموذج اختبار', 0)
                if want == 0 and got_old(pm.group(1)) > 0:
                    # البيانات ملهاش ولا عنصر من النوع ده والصفحة بتقول فيه — ده خلاف
                    # تصنيف (اسم القسم ≠ نوع الورقة في البيانات)، مش عدّاد غلط.
                    # الكتابة هنا بتحوّل ٢٠ لـ٠، وده أسوأ من الرقم الغلط.
                    continue
                pairs.append((int(''.join(str(AR.index(c)) if c in AR else c for c in pm.group(1))), want, raw, key))
            books = books_on_page(s)
            # أنواع موجودة في الشجرة ومش ليها جزء في الهيدر: بتتضاف، عشان مجموع
            # الأجزاء يساوي عدد الملفات (قرار المكتب ٣٠ ديسمبر: المطبوع == المحسوب).
            # الأجزاء اللي في الهيدر بس — مفيش سيجمنت جديد بيتضاف (قرار المكتب:
            # إضافة سيجمنت تحسين محتوى مش تصليح رقم، وبتتأجل).
            units = {}
            for kind, n in counts.items():
                lab = KIND_TO_LABEL.get(kind)
                if lab:
                    units[lab] = units.get(lab, 0) + n
            if pairs or books:
                out.append((rel, head, pairs, books, units))
    return out


DESC = re.compile(r'(content="[^"]*?)([٠-٩0-9]+)( ملف متحقق)')


def books_phrase(n):
    """عربي صح مع أي عدد كتب: «كتاب واحد» · «كتابان» · «٣ كتب» · «١٢ كتابًا»."""
    if n == 1:
        return 'كتاب واحد'
    if n == 2:
        return 'كتابان'
    if 3 <= n <= 10:
        return '%s كتب' % ar(n)
    return '%s كتابًا' % ar(n)


BOOK_BLOCK = re.compile(r'<!-- books:start -->(.*?)<!-- books:end -->', re.S)
# جملة الكتب = عدّاد + «كتب»/«كتاب» وبعده نهاية الجملة أو «·». «كتاب الطالب» مش
# جملة كتب — ده نوع ورقة في `doctype-verified.json`، ولو خدنا رقمه غلطنا العدّاد.
# الشكلين اللي المولّد بيكتبهم لازم يتقروا: «<bdi>٣</bdi> كتب» و«كتاب واحد»/«كتابان».
BOOK_CLAUSE = re.compile(
    r'\s*و?(?:<bdi dir="ltr">[٠-٩0-9]+</bdi>\s*(?:كتب|كتاب)'
    r'|كتاب واحد|كتابان|[٠-٩0-9]+\s*(?:كتب|كتابًا))(?=\s*(?:·|$))')


def strip_books(head):
    """يشيل كل جمل الكتب من الهيدر — التكرار كان بيتراكم لما الجملة مش بتتقرا.

    ٣٠ ديسمبر ٢٠٢٦: أول نسخة من الإصلاح كتبت «وكتاب واحد» لكل تشغيل، والـregex
    مكانش بيعرفها، فـ١٩ صفحة طلع فيها «وكتاب واحد» خمس مرات. المولّد بينضّف نفسه.
    """
    # التكرار المتراكم بيلزق جملة ورا جملة («وكتاب واحد وكتاب واحد … ·»)، والـregex
    # بيمسك اللي قبل «·» بس. فبنشيل واحدة كل لفة لحد ما مفيش.
    prev = None
    while prev != head:
        prev = head
        head = BOOK_CLAUSE.sub('', head, count=1)
    return head


def books_on_page(s):
    """عدد كروت الكتب اللي الصفحة بترسمها، أو None لو الصفحة مفيهاش بلوك كتب.

    None مش صفر: صفحة زي `/g/p1/` هيدرها «٧ كتب» ومفيش فيها بلوك `books:start`،
    فالصفر كان بيمسح الجملة الصح (قرار المكتب: p1/p2/p3 هم الصفحات الوحيدة المطابقة).
    """
    m = BOOK_BLOCK.search(s)
    return m.group(1).count('<div class="doc">') if m else None


def add_books(head, books):
    """يحط عدد الكتب في الهيدر: جملة واحدة، بعد أول عدّاد، مهما اتشغّل."""
    if books is None:      # مفيش بلوك كتب = مفيش قياس، ومفيش مسح
        return head
    head = strip_books(head)
    if not books:
        return head
    m = re.search(r'<bdi dir="ltr">[٠-٩0-9]+</bdi>\s*[ء-ي][ء-ي ]*', head)
    if not m:
        return head
    # المسافة في آخر المطابقة بتاعة الوحدة؛ لو حطينا بعدها على طول بيطلع «امتحان  و٣ كتب».
    at = m.start() + len(m.group(0).rstrip())
    clause = ('<bdi dir="ltr">%s</bdi> كتب' % ar(books)) if books > 2 else books_phrase(books)
    return head[:at] + ' و' + clause + head[at:]


def files_phrase(n):
    """عربي صح مع أي عدد: «ملف واحد» · «ملفان» · «٥ ملفات» · «١٢ ملفًا»."""
    if n == 1:
        return 'ملف واحد متحقق'
    if n == 2:
        return 'ملفان متحققان'
    if 3 <= n <= 10:
        return '%s ملفات متحققة' % ar(n)
    return '%s ملفًا متحققًا' % ar(n)


def verified_count(root, rel, kinds):
    """عدد الملفات اللي الصفحة بترسمها وليها نوع متحقق في البيانات."""
    hub = is_hub(root, rel)
    return sum(1 for l in page_links(root, rel, hub) if l in kinds)


def fix_desc(root, rel, kinds):
    p = os.path.join(root, rel)
    s = open(p, encoding='utf-8', errors='replace').read()
    n = verified_count(root, rel, kinds)
    if not DESC.search(s):
        return None
    new = DESC.sub(lambda m: m.group(1) + files_phrase(n), s)
    if new == s:
        return None
    open(p, 'w', encoding='utf-8').write(new)
    return n


def rewrite(head, pairs, books=0, extra=()):
    # السيجمنت الفاضي «· ·» ميتطبعش خالص (قرار المكتب ٣٠ ديسمبر): هيدر بيقول
    # «١ مواصفة · · ١٣ تقييم» بيقرا كإن فيه حاجة ناقصة، والزائر مش عارف إيه.
    head = re.sub(r'\s*·\s*·\s*', ' · ', head)
    # سيجمينت فاضي في الأول أو في الآخر كمان، مش في النص بس.
    head = re.sub(r'^\s*·\s*', '', head)
    head = re.sub(r'\s*·\s*$', '', head)
    for old, new, unit, key in pairs:
        head = re.sub(r'<bdi dir="ltr">%s</bdi>(\s*%s)' % (re.escape(ar(old)), re.escape(unit)),
                      '<bdi dir="ltr">%s</bdi>\\1' % ar(new), head, count=1)
    for n, phrase in extra:
        head = head.rstrip() + ' · ' + phrase
    return add_books(head, books)


def main(argv):
    _args = [a for a in argv if not a.startswith('--')]
    root = _args[0] if _args else 'dist'
    rows = plan(root)
    changed = [(rel, [(o, n, u) for o, n, u, _ in pairs if o != n],
                rewrite(head, pairs, books) != head, books)
               for rel, head, pairs, books, units in rows]
    changed = [c for c in changed if c[1] or c[2]]
    if '--dry' in argv:
        for rel, ch, books_changed, books in changed:
            bits = ['%s→%s (%s)' % (ar(o), ar(n), u) for o, n, u in ch]
            if books_changed:
                bits.append('كتب: %s' % ar(books))
            print('  %-42s %s' % (rel, ' · '.join(bits)))
        print('dry: %d صفحة هتتغيّر من %d' % (len(changed), len(rows)))
        return 0
    if '--check' in argv:
        if changed:
            print('FAIL: عدّاد الفهرس مش من الداتا:', [c[0] for c in changed][:5], file=sys.stderr)
            return 1
        print('OK: %d صفحة فهرس عدّادها من الداتا' % len(rows))
        return 0
    kinds = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
    desc_changed = []
    # الوصف في كل صفحة فيها العدّاد، مش بس الصفحات اللي ليها هيدر بعدّاد.
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            n = fix_desc(root, rel, kinds)
            if n is not None:
                desc_changed.append((rel, n))
    for rel, head, pairs, books, units in rows:
        new_head = rewrite(head, pairs, books)
        if new_head == head:
            continue
        p = os.path.join(root, rel)
        s = open(p, encoding='utf-8', errors='replace').read()
        s = s.replace(head, new_head, 1)
        open(p, 'w', encoding='utf-8').write(s)
    # السيجمنت الفاضي في هيدر مفيهوش عدّاد: المولّد مش بيعيد كتابته، فالشرطة الزايدة
    # بتفضل. التنضيف مستقل عن العدّاد (قرار المكتب ٣٠ ديسمبر).
    cleaned = 0
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if f != 'index.html':
                continue
            pth = os.path.join(dp, f)
            page = open(pth, encoding='utf-8', errors='replace').read()
            m = re.search(r'(<p class="h2sub">)(.*?)(</p>)', page, re.S)
            if not m:
                continue
            head = m.group(2)
            parts = [x.strip() for x in head.split('·')]
            if len(parts) > 1 and any(not re.search(r'[ء-يA-Za-z0-9]', re.sub('<[^>]+>', '', x)) for x in parts):
                new_head = re.sub(r'\s*·\s*·\s*', ' · ', head)
                new_head = re.sub(r'^\s*·\s*', '', new_head)
                new_head = re.sub(r'\s*·\s*$', '', new_head)
                if new_head != head:
                    open(pth, 'w', encoding='utf-8').write(page.replace(m.group(0), m.group(1) + new_head + m.group(3), 1))
                    cleaned += 1
    if cleaned:
        print('سيجمنت فاضي اتشال من %d صفحة مفيهاش عدّاد' % cleaned)
    # «صف عندنا» في كروت /dates/ بيتحسب من صفحات المحافظات اللي في نفس الشجرة اللي
    # بتتنشر (dist)، مش من الشجرة اللي في الريبو: صفحات المحافظات بتتبني في dist
    # وأرقامها ممكن تختلف عن نسخة الريبو. (٣٠ ديسمبر ٢٠٢٦: مينيا ٣٠ في الريبو و٣٣ في dist)
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    rc = subprocess.run([sys.executable, os.path.join(here, 'count_gov_rows.py'),
                         '--write', '--root', root], capture_output=True, text=True)
    for line in (rc.stdout or '').strip().splitlines()[-1:]:
        print(line)
    # المانيفست: مصدر واحد للحقيقة. البوابة بتقارن المطبوع بالمانيفست، ومش بتعيد الحساب
    # بنفسها — اتنين بيحسبوا هيختلفوا على الحالات الحدّية دايمًا (قرار المكتب ٣٠ ديسمبر).
    # counts.json: صفحة → العدد والوحدة (+ هل فيه سيجمنت فاضي). count-ids.json: صفحة → الـids
    # اللي اتعدّت، عشان أي خلاف بيننا وبين أداة المكتب يتسمّى بالملف مش بالعدد.
    counts, ids = {}, {}
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if f != 'index.html':
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            page = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'<p class="h2sub">(.*?)</p>', page, re.S)
            if not m:
                continue
            head = m.group(1)
            parts = []
            for pm in re.finditer(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي][ء-ي ]*)', head):
                unit = UNIT_ALIAS.get(pm.group(2).strip(), pm.group(2).strip())
                parts.append([got_old(pm.group(1)), unit])
            if not parts:
                # هيدر بيطبع رقم كنص عادي مش جوّه <bdi> (صفحات /assessments/ مثلًا)
                plain = re.match(r'\s*([٠-٩0-9]+)\s*([ء-ي][ء-ي ]*)', re.sub('<[^>]+>', '', head).strip())
                # الرقم ما يتحسبش عدّاد غير لو وراه وحدة معروفة: «٢٠٢٦/٢٠٢٧» سنة مش عدد.
                if plain and plain.group(2).strip() in KNOWN_UNITS:
                    parts = [[got_old(plain.group(1)), plain.group(2).strip()]]
            links = sorted(page_links(root, rel, is_hub(root, rel)))
            # عدد لكل وحدة على حدة + «ملف» = كل الملفات الفريدة.
            allk = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
            units = {'ملف': len(links)}
            for l in links:
                lab = KIND_TO_LABEL.get(allk.get(l, '?'))
                if lab:
                    lab = canon_unit(lab)
                    units[lab] = units.get(lab, 0) + 1
            # الكروت اللي بتفتح ملف الوزارة (مش /w/) ملفات بتقدّمها الصفحة برضه،
            # والهيدر بيعدّها. نوعها من عنوان القسم اللي هي تحته (قرار المكتب ٣٠ ديسمبر:
            # «الكارت اللي بيفتح ملف الوزارة لسه ملف بتقدّمه»).
            # صفحة الباب بتعدّ شجرتها بالـ/w/ (قرار المكتب: الشجرة بلا تكرار)؛
            # صفحة المادة بتعدّ كروتها، ومنها اللي بيفتح ملف الوزارة.
            own_cards = len(re.findall(r'<div class="file">', page))
            if own_cards:
                # «ملف» في الهيدر = كروت الصفحة نفسها. صفحة الباب اللي ليها كروت
                # (bac: ٧٦ كارت، شجرتها ١٠٢) هيدرها بيعدّ كروتها مش شجرتها.
                units['ملف'] = own_cards
            for lab, n in ({} if is_hub(root, rel) else ext_card_units(page)).items():
                # «ملف» = عدد كروت الصفحة. كارت الوزارة كارت، فميتضافش تاني.
                if lab == 'ملف' and own_cards:
                    continue
                units[lab] = units.get(lab, 0) + n
                if lab != 'ملف' and not own_cards:
                    units['ملف'] = units.get('ملف', 0) + n
            nu = {}
            for k, v in units.items():
                k2 = UNIT_NORM.get(k, k)
                nu[k2] = nu.get(k2, 0) + v
            units = nu
            counts[rel] = {'parts': parts, 'units': units,
                           # n = مجموع الأجزاء. الحقل اللي بياخد الجزء الأول بس
                           # بيردّ رقم غير الهيدر على ٤٦ صفحة (تقرير المكتب ٣٠ ديسمبر).
                           'n': sum(p[0] for p in parts) if parts else None,
                           'unit': parts[0][1] if parts else None,
                           'links': len(links),
                           'empty_segment': bool(re.search(r'·\s*·', head)),
                           'header': re.sub('<[^>]+>', '', head).strip()}
            ids[rel] = links
    # صفحة كتب من غير عدد في هيدرها خسارة (قرار المكتب ٣٠ ديسمبر): بنطبع عدد
    # الكتب من المانيفست. مقصورة على صفحات /books/ — مش بنضيف سيجمنت لصفحات تانية.
    books_fixed = 0
    for rel, rec in counts.items():
        if not rel.endswith('/books/index.html') or rec.get('parts'):
            continue
        n = (rec.get('units') or {}).get('كتاب')
        if not n:
            continue
        p = os.path.join(root, rel)
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'(<p class="h2sub">)(.*?)(</p>)', s, re.S)
        if not m:
            continue
        head = m.group(2).strip()
        new_head = '<bdi dir="ltr">%s</bdi> كتابًا%s' % (ar(n), (' · ' + head) if head else '')
        open(p, 'w', encoding='utf-8').write(s.replace(m.group(0), m.group(1) + new_head + m.group(3), 1))
        rec['parts'] = [[n, 'كتاب']]
        rec['n'] = n
        rec['unit'] = 'كتاب'
        rec['header'] = re.sub('<[^>]+>', '', new_head).strip()
        books_fixed += 1
    if books_fixed:
        print('صفحة كتب اخدت عددها من المانيفست: %d' % books_fixed)
    # /bac/: الهيدر كان بيطبع ٧٦ و«ملف» في المانيفست ١٠٢ — مسارين لنفس الحاجة.
    # المانيفست هو المصدر، والجزء بيطبع رقمه. مقصورة على /bac/ عن قصد:
    # تعميمها على كل الصفحات بغيّر أرقام صفحات تانية من غير تعريف محسوم.
    if 'bac/index.html' in counts:
        rec = counts['bac/index.html']
        want = (rec.get('units') or {}).get('ملف')
        p = os.path.join(root, 'bac/index.html')
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'(<p class="h2sub">)(.*?)(</p>)', s, re.S)
        if want and m:
            new_head = re.sub(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>(\s*ملف)',
                              '<bdi dir="ltr">%s</bdi>\\g<2>' % ar(want), m.group(2), count=1)
            if new_head != m.group(2):
                open(p, 'w', encoding='utf-8').write(s.replace(m.group(0), m.group(1) + new_head + m.group(3), 1))
                rec['parts'] = [[want if u.strip() == 'ملف' else n, u] for n, u in rec.get('parts') or []]
                rec['n'] = sum(x[0] for x in rec['parts']) if rec['parts'] else None
                rec['header'] = re.sub('<[^>]+>', '', new_head).strip()
                print('/bac/: الهيدر بقى %s ملف من المانيفست' % ar(want))
    ddir = os.path.join(root, 'data')
    os.makedirs(ddir, exist_ok=True)
    # الشكل اللي المكتب بيقراه من برّه: {"pages": {path: {unit: n}}} — العدّادات
    # مفرودة على مستوى الصفحة، والحاجات اللي مش عدّاد بتبدأ بـ_ (parts/header/n).
    pub = {'pages': {}}
    for rel, rec in counts.items():
        row = {k: v for k, v in (rec.get('units') or {}).items()}
        row['_parts'] = rec.get('parts') or []
        row['_header'] = rec.get('header') or ''
        row['_n'] = rec.get('n')
        row['_unit'] = rec.get('unit')
        pub['pages'][rel] = row
    json.dump(pub, open(os.path.join(ddir, 'counts.json'), 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True)
    json.dump(ids, open(os.path.join(ddir, 'count-ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True)
    print('manifest: %d صفحة في counts.json · %d في count-ids.json' % (len(counts), len(ids)))
    print('hub counts written from data: %d pages changed' % len(changed))
    print('وصف الصفحة اتكتب من الداتا: %d صفحة' % len(desc_changed))
    for rel, n in desc_changed[:10]:
        print('  %-44s %s ملف متحقق' % (rel, ar(n)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
