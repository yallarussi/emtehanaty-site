#!/usr/bin/env python3
"""gate_counts — كل رقم في هيدر صفحة = عدد العناصر اللي بيعدّها، من نوعها.

الهيدر مش رقم واحد: «٢ ورقة امتحان · ٦ نماذج استرشادية · ١ مواصفة · ١ كتاب · ٥١ تقييم
أسبوعي». كل جزء بيعدّ نوعه، والقاعدة:

  * صفحة بتعرض قايمتها بنفسها → كل جزء = عدد عناصر نوعه على الصفحة.
  * صفحة فهرس → كل جزء = عدد عناصر نوعه في الصفحات الأبناء.

اللي بيمنعه: `g/g2s/math-applied` بتقول «١٤ ورقة» والـ١٤ نوعهم «تقييم أسبوعي» و«كتاب
الطالب» — مفيش ولا ورقة امتحان. ده أخطر من عدّاد غلط: الزائر بيدوّر على ورقة امتحان
وبيلاقي حاجة تانية.

المصدر: `data/doctype-verified.json` (نوع كل ورقة — ٢٤١٤/٢٤١٤ ليها نوع).

`scripts/counts-baseline.txt`: الصفحات اللي فيها جزء غلط النهاردة (المسار + توقيع الأرقام
الغلط + السبب). القايمة تنقص بس، وأي صفحة فيها بتتغيّر أرقامها بترجع تفشل.

    python3 scripts/gate_counts.py dist
Exit 0 = كل جزء مطابق أو في الباسلاين. 1 = فيه فشل جديد.
"""
import json, os, re, sys
from datetime import date
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AR = '٠١٢٣٤٥٦٧٨٩'
BASE = os.path.join(HERE, 'counts-baseline.txt')
# التصنيف من مصدر واحد: scripts/lib_units.py. كان هنا نسخة تانية، واختلفت مع نسخة
# build_hub_counts على «نموذج اختبار» (١٠٧ ضد ١٠٥) — رقمين لنفس الصفحة.
import lib_units as _LU

UNIT_KINDS = {}
for _lab in ('ملف', 'ملفات'):
    UNIT_KINDS[_lab] = ()          # كل الملفات الفريدة — الوحدة الموحّدة (٣٠ ديسمبر)
for _lab, _kinds in _LU.UNIT_KINDS.items():
    UNIT_KINDS[_lab] = _kinds
for _alias, _lab in _LU.ALIAS.items():
    if _lab in _LU.UNIT_KINDS:
        UNIT_KINDS.setdefault(_alias, _LU.UNIT_KINDS[_lab])
HEAD = re.compile(r'(<h1[^>]*>.*?</h1>\s*<p class="h2sub">)(.*?)(</p>)', re.S)
PART = re.compile(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي][ء-ي ]*)')
# «· نموذج اختبار» في آخر الهيدر لافتة من غير رقم: الرقم اللي قبلها مش شامل النوع ده.
# (المكتب كتبها في g/g3s/chemistry: «٥ ورق امتحان · نموذج اختبار» والصفحة ٦ أوراق.)
BARE_MODEL = re.compile(r'·\s*نموذج اختبار\s*$')
# الوحدة لازم تكون الكلمة اللي بعد الرقم بالظبط. «مواصفات الورقة» اسم قسم فيه كلمة «ورقة»،
# ومش عدّاد أوراق — عشان كده المطابقة على الكلمة الأولى، مش substring.
UNIT_ALIAS = {'نماذج اختبار شهري': 'نماذج اختبار شهري', 'نموذج اختبار شهري': 'نموذج اختبار شهري',
              'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية',
              'مواصفات': 'مواصفات', 'نماذج': 'نماذج استرشادية',
              'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة امتحان', 'ورق امتحان': 'ورق امتحان',
              'نماذج إجابة': 'نماذج إجابة', 'كتب': 'كتب', 'حزم ملفات': 'حزم ملفات',
              'تقييمات أسبوعية': 'تقييمات أسبوعية'}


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


def to_int(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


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


BOOK = re.compile(r'href="(/g/[a-z0-9]+/[a-z0-9-]+/)"')


def book_count(root, rel):
    # الكتب مش كروت /w/. الصفحة اللي فيها بلوك «كتب الوزارة» بتعرض كل كتاب في
    # <div class="doc"> — ده العدد اللي الهيدر بيعدّه. الصفحة اللي مفيهاش البلوك
    # (صفحة صف بتحط بطاقات مواد) بتتعدّ من لينكات /g/<صف>/<مادة>/ زي الأول.
    s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    blk = re.search(r'<!-- books:start -->(.*?)<!-- books:end -->', s, re.S)
    if blk:
        return blk.group(1).count('<div class="doc">')
    return len(set(BOOK.findall(s)))


def links(root, rel, hub=None):
    # صفحة مادة = كروتها. صفحة باب = شجرتها كلها بلا تكرار (قرار المكتب ٣٠ ديسمبر:
    # «فيه كام ملف» = كل اللي يوصل له، والورقة تحت مادتين تتعدّ مرة واحدة).
    if hub:
        out, base = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', open(os.path.join(root, rel), encoding='utf-8', errors='replace').read())}, os.path.dirname(rel)
        for dp, _, fn in os.walk(os.path.join(root, base)):
            for f in fn:
                if f != 'index.html':
                    continue
                q = os.path.join(dp, f)
                if os.path.relpath(q, root) == rel:
                    continue
                s2 = open(q, encoding='utf-8', errors='replace').read()
                out |= {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s2)}
        return out
    s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    return {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}


AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'


def ar_num(n):
    return ''.join(AR_DIGITS[int(c)] if c.isdigit() else c for c in str(n))


def sig_of(wrong):
    """توقيع أرقام المخالفة: أي رقم يتغيّر في الصفحة، التوقيع يتغيّر، والباسلاين مبيعدّيش."""
    return '|'.join('%s:%d/%d' % w for w in wrong)


def load_base_strict():
    """الباسلاين في الوضع الشديد: path -> (التوقيع، السبب، تاريخ الانتهاء).

    السطر: المسار \t التوقيع \t السبب \t ينتهي=YYYY-MM-DD
    الانتهاء إلزامي في السطور الجديدة: الباسلاين سجل دين، مش إذن دائم. بعد التاريخ
    البليد بيفشل حتى لو محدش صلّح.
    """
    out = {}
    if os.path.exists(BASE):
        for line in open(BASE, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'):
                continue
            p = line.split('\t')
            exp = ''
            if len(p) > 3:
                m = re.search(r'(\d{4}-\d{2}-\d{2})', p[3])
                exp = m.group(1) if m else ''
            out[p[0]] = (p[1] if len(p) > 1 else '', p[2] if len(p) > 2 else '', exp)
    return out


def load_base():
    base = {}
    if os.path.exists(BASE):
        for line in open(BASE, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                p = line.split('\t')
                base[p[0]] = (p[1], p[2] if len(p) > 2 else '')
    return base


def audit(root='dist'):
    kinds = {k.rstrip('/'): v for k, v in json.load(open(os.path.join(ROOT, 'data/doctype-verified.json'), encoding='utf-8')).items()}
    out = []
    for dp, _, fn in os.walk(root):
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = HEAD.search(s)
            if not m:
                continue
            w = links(root, rel, is_hub(root, rel))
            if not w:
                continue
            counts = Counter(kinds.get(x, '?') for x in w)
            wrong = []
            for pm in PART.finditer(m.group(2)):
                unit = pm.group(2).strip()
                unit = UNIT_ALIAS.get(unit, unit)
                key = unit if unit in UNIT_KINDS else None
                if not key:
                    continue
                bare = BARE_MODEL.search(re.sub(r'<[^>]+>', '', m.group(2)))
                if unit in ('كتب', 'كتاب'):
                    want = book_count(root, rel)
                else:
                    want = sum(counts.get(k, 0) for k in UNIT_KINDS[key]) if UNIT_KINDS[key] else sum(counts.values())
                if bare and key in ('ورق امتحان', 'ورقة', 'ورقة امتحان'):
                    want -= counts.get('نموذج اختبار', 0)
                got = to_int(pm.group(1))
                if got != want:
                    wrong.append((unit, got, want))
            if wrong:
                out.append((rel, wrong))
    return out


# ─────────────────────────────────────────────────────────────────────────────
# الوضع الشديد: بيقرا الجمع كمان («٥ ورقات» · «٤ نماذج» · «١٢ تقييم»)، والتقسيم على «·».
#
# النسخة القديمة كانت بتفوت الجمع، فأربع صفحات بتقول «٤ نماذج» وتعرض ٢ كانت بتعدّي.
# بس الشديد بيكشف كمان صفحات مشكلتها تصنيف مش عدّاد: `doctype-verified.json` بيسمّي
# الأوراق «امتحان» والأقسام بتسمّيها «نموذج استرشادي». الصفحات دي مش من حق الـdeploy
# lane يحكم فيها، فبتتطبع تحذير كل نشر من غير ما توقف البناء.
#
# مفيش قايمة تحذير خلاص (٢٨ ديسمبر): أي خلاف = فشل. الصفحات اللي مفيهاش عناصر تتعدّ
# أصلًا مسجّلة في counts-kind-exceptions.txt بتاريخ انتهاء.
PHRASES = ('نماذج اختبار شهري', 'نموذج اختبار شهري', 'امتحانات إدارة تعليمية', 'امتحان إدارة تعليمية',
           'نماذج استرشادية (غير رسمي)', 'نموذج استرشادي (غير رسمي)',
           'نموذج إجابة', 'نماذج إجابة', 'نموذج استرشادي', 'نماذج استرشادية',
           'تقييم أسبوعي', 'تقييمات أسبوعية', 'ورقة امتحان', 'ورقات امتحان', 'ورق امتحان',
           'حزمة دمج', 'مواصفات الورقة')
STRICT_ALIAS = {
    'نماذج اختبار شهري': 'نماذج اختبار شهري', 'نموذج اختبار شهري': 'نموذج اختبار شهري',
    'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية', 'امتحانات إدارة تعليمية': 'امتحانات إدارة تعليمية',
    'مواصفات': 'مواصفة', 'مواصفات الورقة': 'مواصفة',
    'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة', 'ورقة امتحان': 'ورقة', 'ورق امتحان': 'ورقة',
    'نماذج': 'نموذج استرشادي', 'نموذج': 'نموذج استرشادي',
    'نماذج استرشادية': 'نموذج استرشادي', 'نموذج استرشادي': 'نموذج استرشادي',
    'نماذج إجابة': 'نموذج إجابة', 'نموذج إجابة': 'نموذج إجابة',
    'تقييم': 'تقييم أسبوعي', 'تقييمات أسبوعية': 'تقييم أسبوعي', 'تقييم أسبوعي': 'تقييم أسبوعي',
    'ملفات': 'ملف', 'كتب': 'كتاب',
}


AR2ASCII = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
# رقم جنبه «/» أو في سياق سنة مش عدّ: «2015/2016» · «٢٠١٧/٢٠٢٢».
YEARISH = re.compile(r'^[0-9]{4}/[0-9]{4}$')


def norm_digits(t):
    """الهيدر بيتكتب بأرقام عربية وبأرقام إنجليزي في نفس الموقع — العدّاد لازم يقرا الاتنين."""
    return t.translate(AR2ASCII)


def strict_parts(header_html):
    """أجزاء الهيدر: (الرقم، الوحدة) — بالشكلين اللي الهيدر بيتكتب بيهم.

    الشكل القديم بيحط الرقم في `<bdi dir="ltr">`، والتاني بيحطه نص عادي
    («١٤ ملف · ١٣ تقييم أسبوعي»). الأول كان بيخلّي ١٢ هيدر غير مرئيين للعدّ:
    الجارد بيقول «صفر مخالفات» وهو مش شايفهم — وده أخطر من مفيش جارد.

    الأرقام بتتطبّع (عربي/إنجليزي) قبل القراية، وأي رقم في سياق سنة (`2015/2016`)
    مش عدّ — السنة مش عنصر.
    """
    out = []
    for seg in header_html.split('·'):
        seg = norm_digits(seg)
        m = re.search(r'<bdi dir="ltr">([0-9]+)</bdi>\s*(.*)', seg, re.S)
        if m:
            got, rest = int(m.group(1)), re.sub(r'<[^>]+>', ' ', m.group(2)).strip()
        else:
            raw = re.sub(r'<[^>]+>', ' ', seg).strip()
            m = re.match(r'\s*([0-9]+)\s+(\S.*)', raw, re.S)
            if not m:
                continue
            got, rest = int(m.group(1)), m.group(2).strip()
        if YEARISH.match(rest.split()[0]) if rest.split() else False:
            continue
        unit = None
        # أطول عبارة تفوز: «نماذج استرشادية (غير رسمي)» مش «نماذج استرشادية».
        # كل لافتات الوحدات معروفة (من lib_units) مش PHRASES بس: «نموذج اختبار»
        # كانت بتتقري «نموذج» وتتحوّل «نموذج استرشادي»، فالهيدر يبان غلط وهو صح.
        for ph in sorted(set(PHRASES) | set(UNIT_KINDS), key=len, reverse=True):
            if rest.startswith(ph):
                unit = ph
                break
        if unit is None:
            unit = rest.split()[0] if rest.split() else ''
        out.append((got, unit))
    return out


_KINDS = None


def kinds_map():
    """نوع كل ورقة من data/doctype-verified.json — مقروء مرة واحدة."""
    global _KINDS
    if _KINDS is None:
        _KINDS = {k.rstrip('/'): v for k, v in json.load(
            open(os.path.join(ROOT, 'data/doctype-verified.json'), encoding='utf-8')).items()}
    return _KINDS


FILE_EL = re.compile(r'<div class="file"')
# نوع العنصر من نص كارته لما مالوش صفحة عندنا (لينك خارجي أو مفيش لينك): البيانات
# (doctype-verified.json) بتتكلم على مسارات /w/ بس، والكارت بيقول نوعه بنفسه.
TITLE_TYPE = (
    ('حزمة ملفات', ('حزمة ملفات', 'حزمة دمج', 'ملفات مضغوطة')),
    ('نموذج إجابة', ('نموذج إجابة', 'كراسة إجابة')),
    ('نموذج استرشادي', ('نموذج استرشادي', 'نماذج استرشادية')),
    ('نموذج اختبار', ('نموذج اختبار',)),
    ('نموذج امتحان', ('نموذج امتحان',)),
    ('امتحان تجريبي', ('امتحان تجريبي',)),
    ('ورقة امتحان', ('ورقة امتحان', 'ورق امتحان', 'امتحان')),
)


def type_from_title(seg):
    t = re.sub(r'<[^>]+>', ' ', seg)
    t = re.sub(r'\s+', ' ', t)
    for typ, words in TITLE_TYPE:
        if any(w in t for w in words):
            return typ
    return '?'



def page_type(rel):
    """نوع الصفحة من data/page-types.json — صريح، ومفيش افتراضي."""
    global _TYPES
    try:
        _TYPES
    except NameError:
        _TYPES = None
    if _TYPES is None:
        _TYPES = json.load(open(os.path.join(ROOT, 'data', 'page-types.json'), encoding='utf-8'))
    return _TYPES.get(rel)


def items_of(root, rel, hub=None):
    """عناصر الصفحة: {مفتاح: نوع}.

    **التعريف (قرار المستخدم، ٣١ ديسمبر ٢٠٢٦):** «العنصر» = `<div class="file">` جوه
    ليستة الصفحة نفسها. **مش لينك، ومش أي `href="/w/"` في الصفحة** — اللينكات في أقسام
    تانية (زي «صفحات الصف» أو «نماذج الإجابة» في ليستة منفصلة) مش عناصر.

    السبب: تلات أدوات عدّت تلات حاجات مختلفة على نفس الصفحة (٤٤ لينك · ٢٦ عنصر ·
    ١٩ عنصر)، والخلاف كان هيبقى تصليح غلط على ١٢ صفحة.

    صفحة مفيهاش الماركب ده (`/g/` كلها كروت مواد): الأساس القديم بيفضل — لينك `/w/`
    الفريد في الصفحة (أو شجرتها لو هاب) — عشان ماتبقاش الصفحات دي غير مرئية للعدّ.
    """
    kinds = kinds_map()
    own = os.path.join(root, rel)
    s = open(own, encoding='utf-8', errors='replace').read()
    # نوع الصفحة صريح من data/page-types.json (قرار المكتب ٢ يناير ٢٠٢٧): الهاب بيعرض
    # أبناء وبيععدّ روابط /w/ في شجرته، والوحدة بتعرض ملفات وبتعدّ div.file في صفحتها.
    # التعريفين مختلفين لأن الحاجة المعروضة مختلفة — والاستنتاج هو اللي كان بيخلطهم.
    if hub is None:
        hub = page_type(rel) == 'hub'
    if hub:
        out = {}
        pages = [(rel, s)]
        base = os.path.dirname(os.path.join(root, rel))
        for dp, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in ('dist', '.git', 'node_modules'))
            if 'index.html' not in files:
                continue
            child = os.path.relpath(os.path.join(dp, 'index.html'), root)
            if child == rel:
                continue
            pages.append((child, open(os.path.join(dp, 'index.html'),
                                      encoding='utf-8', errors='replace').read()))
        for _r, txt in pages:
            for h in re.findall(r'href="(/w/[^"]+)"', txt):
                key = h.rstrip('/')
                out.setdefault(key, kinds.get(key, '?'))
        return out
    # ٢ يناير ٢٠٢٧: القسم هو اللي بيحدّد نوع الكارت. قبل كده كان بياخد نص من
    # الكارت لحد الكارت اللي بعده، فكارت كتب الوزارة في `rel_christian` كان بياخد
    # «الأوراق الرسمية» من القسم اللي بعده ويتحسب ورقة رسمية — والكتب كانت تختفي
    # من العدّ. دلوقتي: نقطع الصفحة على `<h2>`، وكل كارت جوّه قسمه.
    out = {}
    idx = 0
    cur_kind = '?'
    last_kind = '?'
    for chunk in re.split(r'(<h2[^>]*>.*?</h2>)', s, flags=re.S):
        m2 = re.match(r'<h2[^>]*>(.*?)</h2>', chunk, re.S)
        if m2:
            label = re.sub('<[^>]+>', ' ', m2.group(1))
            cur_kind = '?'
            for word, k in _LU.SECTION_KIND:
                if word in label:
                    cur_kind = k
                    break
            if cur_kind != '?':
                last_kind = cur_kind
            continue
        pos = [mm.start() for mm in FILE_EL.finditer(chunk)]
        for i, p in enumerate(pos):
            seg = chunk[p:pos[i + 1] if i + 1 < len(pos) else len(chunk)]
            # ترتيب الأولوية: لافتة الكارت (doc) الملزوقة بيه → لافتة القسم → تصنيف
            # اللينك. القسم قبل التصنيف لأن «الأوراق الرسمية» نوع لوحده بقرار المستخدم
            # (٢ يناير ٢٠٢٧)، والتصنيف بيقول «امتحان» على نفس الملف.
            kind = '?'
            docs = re.findall(r'<div class="doc">(.*?)</div>', seg, re.S)
            if not docs:
                near = chunk[:p][-200:]
                if re.search(r'<div class="doc">[^<]*(<[^>]+>[^<]*)*$', near, re.S):
                    docs = re.findall(r'<div class="doc">(.*?)</div>', near, re.S)
            if docs:
                lab = re.sub('<[^>]+>', ' ', docs[-1])
                for word, k in _LU.SECTION_KIND:
                    if word in lab:
                        kind = k
                        break
            if kind == '?':
                kind = cur_kind
            if kind == '?':
                kind = last_kind   # قسم زي «ملفات» بيكمّل نوع القسم اللي قبله
            h = re.search(r'href="(/w/[^"]+)"', seg)
            if h:
                key = h.group(1).rstrip('/')
                if kind == '?':
                    kind = kinds.get(key, '?')
                out.setdefault(key, kind)
                idx += 1
                continue
            out.setdefault('#%s#%d' % (rel, idx), kind)
            idx += 1
    if out:
        return out
    pages = [(rel, s)]
    if hub:
        base = os.path.dirname(rel)
        for dp, _, fn in os.walk(os.path.join(root, base)):
            for f in fn:
                if f != 'index.html':
                    continue
                q = os.path.join(dp, f)
                r2 = os.path.relpath(q, root)
                if r2 == rel:
                    continue
                pages.append((r2, open(q, encoding='utf-8', errors='replace').read()))
    for r2, txt in pages:
        for h in re.findall(r'href="(/w/[^"]+)"', txt):
            key = h.rstrip('/')
            out.setdefault(key, kinds.get(key, '?'))
    return out


YEARSEG = re.compile(r'^من\s+[٠-٩0-9]{4}\s+لـ')
VOCAB = tuple(PHRASES) + tuple(UNIT_KINDS)


def header_is_structured(header_html, parts):
    """الهيدر ينفع عليه فحص المجموع؟ لازم كل جزء فيه رقم يكون نوع معروف، ومفيش عدّ نصي
    جنبه («٢ ورقة امتحان وكتاب واحد» — الكتاب مش جزء مرقّم)، ومفيش جزء مش مفهوم.

    الهيدرز اللي فيها عدّ نصي أو جمل («مفيش نماذج إجابة منشورة») بتتفحص بالوحدة زي الأول.
    """
    if not parts:
        return False
    segs = [x for x in header_html.split('·')]
    digit_segs = [x for x in segs if re.search(r'[٠-٩0-9]', re.sub(r'<[^>]+>', '', x))]
    digit_segs = [x for x in digit_segs if not YEARSEG.match(re.sub(r'<[^>]+>', '', x).strip())]
    if len(digit_segs) != len(parts):
        return False
    for seg in digit_segs:
        txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', seg)).strip()
        m = re.match(r'\s*[٠-٩0-9]+\s+(.*)$', txt)
        rest = m.group(1) if m else txt
        unit = None
        for ph in sorted(VOCAB, key=len, reverse=True):
            if rest.startswith(ph):
                unit = ph
                break
        if unit is None:
            return False
        if any(v in rest[len(unit):] for v in VOCAB):
            return False
    return True


def analyze(rel, html, root='dist'):
    """صفحة واحدة: أجزاء الهيدر مقابل عناصرها. {} لو مفيش هيدر أو مفيش عناصر تتعدّ.

    القاعدة هنا وبس. gate_counts (اللايف) وcheck_counts/gate_h2sub (الـdist) بينادوا
    الدالة دي — لو القاعدة اتغيّرت، تتغيّر في مكان واحد.

    **الجارد بيقارن عدّ، مش تصنيف:**
    * `problems` = فرق عدّ: مجموع أجزاء الهيدر ≠ عدد العناصر. ده اللي بيفشل النشر.
    * `warnings` = فرق تصنيف: المجموع متطابق والتقسيم مختلف (الهيدر بيسمّي نوع،
      و`data/doctype-verified.json` بيسمّيه نوع تاني). ده عيب بيانات مش عدّاد،
      وبيتطبع تحذير — `gate_counts` نفسه بيقول إنه مش من حق الـdeploy lane.
    """
    m = HEAD.search(html)
    if not m:
        return {}
    items = items_of(root, rel, is_hub(root, rel))
    if not items:
        return {}
    counts = Counter(items.values())
    bare = BARE_MODEL.search(re.sub(r'<[^>]+>', '', m.group(2)))
    parts = strict_parts(m.group(2))
    wrong, counted, header_total = [], 0, 0
    for got, raw in parts:
        unit = STRICT_ALIAS.get(raw, raw)
        if unit not in UNIT_KINDS:
            continue
        header_total += got
        counted += 1
        want = sum(counts.get(k, 0) for k in UNIT_KINDS[unit]) if UNIT_KINDS[unit] else len(items)
        if bare and unit in ('ورق امتحان', 'ورقة', 'ورقة امتحان'):
            want -= counts.get('نموذج اختبار', 0)
        if got != want:
            wrong.append((unit, got, want))
    problems, warnings = [], []
    if wrong:
        line = ['%s: الهيدر %d والعناصر %d' % w for w in wrong]
        # المجموع متطابق والتقسيم مختلف = تصنيف (بيانات)، مش عدّاد.
        # المجموع مش متطابق = عدّاد ناقص أو زيادة: فشل.
        (warnings if header_total == len(items) else problems).extend(line)
    return {'path': rel, 'header': re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(2))).strip(),
            'items': len(items), 'types': dict(counts), 'problems': problems,
            'warnings': warnings, 'wrong': wrong}


def audit_strict(root='dist'):
    """(مخالفات عدّ، تحذيرات تصنيف، عدد الصفحات اللي اتفحصت عدّ حقيقي)."""
    bad, warn, checked = [], [], 0
    for dp, _, fn in os.walk(root):
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            r = analyze(rel, s, root)
            if not r:
                continue
            if r.get('problems') or r.get('warnings'):
                checked += 1
            if r.get('problems'):
                bad.append((rel, r['problems']))
            elif r.get('warnings'):
                warn.append((rel, r['warnings']))
    return bad, warn, checked


def load_pending():
    p = {}
    if os.path.exists(PENDING):
        for line in open(PENDING, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                c = line.split('\t')
                p[c[0]] = c[1] if len(c) > 1 else ''
    return p


DESC = re.compile(r'content="[^"]*?([٠-٩0-9]+) ملف متحقق')


def audit_desc(root='dist'):
    """الوصف اللي جوجل بيعرضه فيه عدّاد «N ملف متحقق» — لازم يطابق اللي الصفحة بترسمه."""
    kinds = {k.rstrip('/') for k in json.load(open(os.path.join(ROOT, 'data/doctype-verified.json'), encoding='utf-8'))}
    out = []
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = DESC.search(s)
            if not m:
                continue
            hub = is_hub(root, rel)
            if hub:
                w = links(root, rel, True)
            else:
                w = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
            want = sum(1 for x in w if x in kinds)
            if to_int(m.group(1)) != want:
                out.append((rel, to_int(m.group(1)), want))
    return out


EXC = os.path.join(HERE, 'counts-kind-exceptions.txt')


def load_exc():
    """صفحات مش قابلة للعدّ أصلًا (صفحة روابط مش كروت): المسار + السبب + مين راجعها + التاريخ."""
    out = {}
    if os.path.exists(EXC):
        for line in open(EXC, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            c = line.split('\t')
            out[c[0].strip()] = (c[1].strip() if len(c) > 1 else '',
                                 c[2].strip() if len(c) > 2 else '',
                                 c[3].strip() if len(c) > 3 else '',
                                 c[4].strip() if len(c) > 4 else '')
    return out


def has_counts_header(header_text):
    # هيدر عدّادات = رقم وراه وحدة معروفة. عنوان زي «الأول الابتدائي» مش عدّاد.
    txt = re.sub(r'<[^>]+>', '', header_text)
    for u in sorted(set(list(PHRASES) + list(STRICT_ALIAS) + ['كتب', 'كتاب']), key=len, reverse=True):
        if re.search(r'[٠-٩0-9]+\s*' + re.escape(u), txt):
            return True
    return False


def audit_covered(root):
    """كل صفحة ليها هيدر عدّادات ولازم تكون قابلة للعدّ، أو مسجّلة في ملف الاستثناءات.

    «بتتخطى» مستحيلة: صفحة بهيدر ومفيش فيها كروت ومش في الملف = فشل.
    """
    exc = load_exc()
    today = date.today().isoformat()
    expired = sorted(p for p, v in exc.items() if not (len(v) > 3 and v[3] >= today))
    if expired:
        for p in expired[:25]:
            print('  FAIL %s — استثناء منتهي أو من غير تاريخ انتهاء (تاريخ الانتهاء لازم يكون بعد %s)' % (p, today),
                  file=sys.stderr)
        print('FAIL: %d استثناء منتهي — يا الصفحة اتصلحت يا الاستثناء يتجدد بسبب' % len(expired), file=sys.stderr)
        return 1, expired
    out = []
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = HEAD.search(s)
            if not m or not has_counts_header(m.group(2)):
                continue
            w = links(root, rel, is_hub(root, rel))
            if not w and not book_count(root, rel) and rel not in exc:
                out.append(rel)
    return out, exc


def audit_books_in_header(root):
    """صفحة فيها كتب وورق، والهيدر بيعدّ واحد منهم بس.

    ٣٠ ديسمبر ٢٠٢٦: `/g/g3s/arabic/` كان فيها ٦ كروت (٣ كتب + ٣ ورق) والهيدر
    «٣ ورقات امتحان · مفيش نماذج إجابة منشورة». الرقم صح في مصدره (ورق الامتحانات)
    وغلط لقاريه، لأن الكتاب مش ورقة في `doctype-verified.json` فعدّاد الأوراق عمره
    ما شافه. القاعدة: لو الصفحة فيها كتب، الهيدر لازم يقول عددهم.
    """
    bad = []
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = HEAD.search(s)
            if not m or not has_counts_header(m.group(2)):
                continue
            # عدد الكتب = كروت الكتب اللي بيعرضها بلوك «كتب الوزارة»، مش أي لينك /g/.
            blk = re.search(r'<!-- books:start -->(.*?)<!-- books:end -->', s, re.S)
            books = blk.group(1).count('<div class="doc">') if blk else 0
            if not books:
                continue
            txt = re.sub(r'<[^>]+>', '', m.group(2))
            if not re.search(r'كتاب|كتب', txt):
                bad.append((rel, books, len(links(root, rel, is_hub(root, rel)))))
    return bad


MERGE = os.path.join(ROOT, 'data/assessments-merged-30dec.json')


def audit_assessment_merge(root='dist'):
    """شجرة التقييمات اتدمجت في `/g/` — والدمج مقيس على الشجرة اللي هتتشحن.

    ٣٠ ديسمبر ٢٠٢٦ (قرار المكتب، الخيار ١): الصفحة الأساسية `/g/<صف>/<مادة>/`،
    والتقييمات الأسبوعية كروت عليها، و`/assessments/<صف>/<مادة>/` ٣٠١ عليها.
    البوابة بتعيد القياس من الملفات المنشورة، مش من سجل السكربت:

      ١. الصفحة القديمة مش موجودة في الشجرة.
      ٢. `_redirects` فيها ٣٠١ للهدف الصح، والهدف موجود.
      ٣. كل ورقة من أوراق صفحة التقييمات موجودة ككارت على صفحة `/g/`.
      ٤. أول رقم في هيدر صفحة `/g/` = عدد الكروت اللي الصفحة بترسمها.
      ٥. مفيش صفحة HTML على الموقع فيها لينك على الصفحة القديمة.
      ٦. كل crumb على الموقع بيرجع لصفحة موجودة (صفر ٤٠٤).
    """
    if not os.path.exists(MERGE):
        return []
    pairs = list(json.load(open(MERGE, encoding='utf-8'))['pairs'])
    # دفعة البكالوريا: نفس القاعدة على `/bac/activities-financialliteracy/`
    bac = os.path.join(ROOT, 'data', 'bac-merged-30dec.json')
    if os.path.exists(bac):
        b = json.load(open(bac, encoding='utf-8'))
        for r in b['redirects']:
            pairs.append({'assess_page': r['assess_page'], 'target': r['target'],
                          'papers': r['papers'], 'cards_after': b['cards_after']})
    rules = {}
    for line in open(os.path.join(root, '_redirects'), encoding='utf-8'):
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        parts = s.split()
        if len(parts) >= 3:
            rules[parts[0]] = (parts[1], parts[2])
    bad = []
    for r in pairs:
        if os.path.exists(os.path.join(root, r['assess_page'].strip('/'), 'index.html')):
            bad.append((r['assess_page'], 'الصفحة القديمة لسه في الشجرة'))
            continue
        rule = rules.get(r['assess_page'])
        if not rule or rule[0].rstrip('/') != r['target'].rstrip('/') or rule[1] != '301':
            bad.append((r['assess_page'], 'مفيش ٣٠١ للهدف الصح (%s)' % (rule,)))
            continue
        tgt = os.path.join(root, r['target'].strip('/'), 'index.html')
        if not os.path.isfile(tgt):
            bad.append((r['target'], 'الهدف مش في الشجرة'))
            continue
        s = open(tgt, encoding='utf-8', errors='replace').read()
        got = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
        missing = [p for p in r['papers'] if p.rstrip('/') not in got]
        if missing:
            bad.append((r['target'], 'ورق ناقص %d: %s' % (len(missing), missing[:2])))
            continue
        m = HEAD.search(s)
        # الرقم إما جوّه <bdi> أو نص عادي أول الهيدر (صفحات البكالوريا)
        n = re.search(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>', m.group(2)) if m else None
        if m and not n:
            n = re.match(r'\s*([٠-٩0-9]+)', m.group(2))
        if not n:
            bad.append((r['target'], 'الهيدر مفيهوش رقم'))
        elif to_int(n.group(1)) != len(got):
            bad.append((r['target'], 'الهيدر %s وعدد الكروت %d' % (n.group(1), len(got))))
    # ٥ + ٦: لينك داخلي على صفحة قديمة، وcrumb بيوصل ٤٠٤
    dead = {r['assess_page'].rstrip('/') for r in pairs}
    IN_SCOPE = {r['target'].strip('/') + '/index.html' for r in pairs}
    OUT_OF_SCOPE = set()
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in fn:
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            for h in re.findall(r'href="(/[^"#]*)"', s):
                if h.rstrip('/') in dead:
                    bad.append((rel, 'لينك داخلي على %s' % h))
            m = re.search(r'<div class="crumbs2">(.*?)</div>', s, re.S)
            if not m:
                continue
            for h in re.findall(r'href="([^"#]+)"', m.group(1)):
                h = re.sub(r'^https?://(www\.)?emtehanaty\.com', '', h)
                u = h.strip('/')
                if not u:
                    continue
                if (os.path.isfile(os.path.join(root, u, 'index.html'))
                        or os.path.isfile(os.path.join(root, u + '.html'))
                        or os.path.isfile(os.path.join(root, u))):
                    continue
                # مسار بيتحوّل ٣٠١: مش ٤٠٤، بس مش ٢٠٠ كمان — بيتعدّ لوحده
                if u + '/' in rules or u in rules:
                    continue
                if rel in IN_SCOPE:
                    bad.append((rel, 'crumb بيوصل ٤٠٤: %s' % h))
                else:
                    OUT_OF_SCOPE.add(u)
    if OUT_OF_SCOPE:
        print('  WARN %d مسار crumb بره دفعة الدمج بيوصل ٤٠٤ (مش بيفشل البناء)' % len(OUT_OF_SCOPE))
    return bad


KNOWN_UNITS = set(UNIT_ALIAS) | set(UNIT_KINDS) | {'ملف', 'ملفات'}



def manifest_key(unit):
    """لافتة الهيدر → مفتاح المانيفست. None يعني مش عدّاد ملفات (وحدات/بند/مادة)."""
    canon = _LU.canon(unit)
    if canon:
        unit = canon          # «غير رسمي» صفة جوه «نماذج استرشادية» (قرار ٢ يناير)
    u = re.split(r'\s+و(?=[ء-ي])', unit)[0].strip()
    u = UNIT_ALIAS.get(u, u)
    if u not in UNIT_NORM:
        return None
    return UNIT_NORM[u]


def audit_counts_manifest(root='dist'):
    """المطبوع على الصفحة == الرقم اللي البناء كتبه في المانيفست.

    البوابة مش بتعيد الحساب: البناء بيكتب `data/counts.json` (صفحة → العدد والوحدة)،
    والبوابة بتقارن المطبوع بيه. اتنين بيحسبوا هيختلفوا على الحالات الحدّية دايمًا
    (ملف في الداتا مش مرسوم، ورقة تحت مادتين، صفحة مش متلينكة) — والمانيفست بيخلّي
    فيه مصدر واحد للحقيقة، وأي فرق بعد كده باج حقيقي مش خلاف مساطر.
    """
    mf = os.path.join(root, 'data', 'counts.json')
    if not os.path.exists(mf):
        return [('data/counts.json', 'المانيفست مش موجود — البناء ما كتبهوش')]
    counts = json.load(open(mf, encoding='utf-8'))
    counts = counts.get('pages', counts)
    bad = []
    for rel, rec in counts.items():
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        m = HEAD.search(s)
        if not m:
            continue
        # وحدة بوحدة: كل جزء (رقم + وحدة) بيتقارن بعدد الوحدة دي في المانيفست
        # (قرار المكتب ٣٠ ديسمبر: «البوابة تقارن وحدة بوحدة، مش صفحة بصفحة»).
        units = rec.get('units') or {k: v for k, v in rec.items()
                                     if not k.startswith('_') and isinstance(v, int)}
        parts = rec.get('parts') or rec.get('_parts') or []
        if not parts:
            continue
        printed_parts = []
        for pm in PART.finditer(m.group(2)):
            unit = pm.group(2).strip()
            if m.group(2)[pm.end():pm.end() + 16].lstrip().startswith('(غير رسمي)'):
                unit = 'نماذج استرشادية (غير رسمي)'
            printed_parts.append((to_int(pm.group(1)), unit))
        if not printed_parts:
            plain = re.match(r'\s*([٠-٩0-9]+)\s*([ء-ي][ء-ي ]*)', re.sub('<[^>]+>', '', m.group(2)).strip())
            if plain and plain.group(2).strip() in KNOWN_UNITS:
                printed_parts = [(to_int(plain.group(1)), plain.group(2).strip())]
        for printed, unit in printed_parts:
            key = manifest_key(unit)
            if key is None:
                continue  # «وحدات» · «بند» · «مادة» — مش عدّاد ملفات
            want = units.get(key, 0)
            if printed != want:
                bad.append((rel, '%s: مطبوع %d · مانيفست %d' % (unit, printed, want)))
    return bad


UNIT_BASE = os.path.join(HERE, 'counts-unit-baseline.txt')


def load_unit_base():
    base = {}
    if os.path.exists(UNIT_BASE):
        for line in open(UNIT_BASE, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            p = line.split('\t')
            base[p[0]] = p[1] if len(p) > 1 else ''
    return base


def unit_sig(why):
    """توقيع الخلاف: الوحدة والأرقام بس، من غير الترتيب."""
    return ';'.join(sorted(why))


def main_strict(root='dist'):
    mf_bad = audit_counts_manifest(root)
    if mf_bad:
        base = load_unit_base()
        by = {}
        for rel, why in mf_bad:
            by.setdefault(rel, []).append(why)
        known = [r for r, w in by.items() if base.get(r) == unit_sig(w)]
        fresh = [(r, w) for r, w in by.items() if base.get(r) != unit_sig(w)]
        if known:
            print('  في باسلاين الوحدات: %d صفحة' % len(known))
        mf_bad = [(r, ' · '.join(w)) for r, w in fresh]
    if mf_bad:
        for rel, why in mf_bad[:20]:
            print('  FAIL %s — %s' % (rel, why))
        print('FAIL: %d صفحة مطبوعها مش اللي في المانيفست' % len(mf_bad))
        return 1
    merge_bad = audit_assessment_merge(root)
    if merge_bad:
        for rel, why in merge_bad[:25]:
            print('  FAIL %s — %s' % (rel, why))
        print('FAIL: %d خلاف في دمج شجرة التقييمات' % len(merge_bad))
        return 1
    books_bad = audit_books_in_header(root)
    if books_bad:
        for rel, books, papers in books_bad[:25]:
            print('  FAIL %s — %d كتب و%d ورقة في الصفحة، والهيدر مش بيذكر الكتب' % (rel, books, papers),
                  file=sys.stderr)
        print('FAIL: هيدر بيعدّ الورق بس والصفحة فيها كتب', file=sys.stderr)
        return 1
    rows, warn_rows, checked = audit_strict(root)
    uncovered, exc = audit_covered(root)
    if isinstance(exc, list):
        return 1
    if uncovered:
        for rel in uncovered[:25]:
            print('  FAIL %s — ليها هيدر عدّادات ومفيش فيها كروت تتعدّ، ومش في counts-kind-exceptions.txt' % rel,
                  file=sys.stderr)
        print('FAIL: صفحة مش قابلة للعدّ ومش مسجّلة بسبب ومراجع', file=sys.stderr)
        return 1
    desc = audit_desc(root)
    if desc:
        for rel, got, want in desc[:25]:
            print('  FAIL %s — الوصف: %d ملف متحقق والمقاس %d' % (rel, got, want), file=sys.stderr)
        print('FAIL: عدّاد الوصف مش مطابق للصفحة', file=sys.stderr)
        return 1
    base = load_base_strict()
    today = date.today().isoformat()
    fresh, known, expired, stale = [], [], [], []
    for rel, problems in rows:
        sig = '|'.join(problems)
        e = base.get(rel)
        if not e or e[0] != sig:
            fresh.append((rel, problems))
        elif e[2] and today > e[2]:
            expired.append((rel, problems, e[2]))
        else:
            known.append((rel, problems))
    if warn_rows:
        print('تحذيرات تصنيف (مش عدّ، مبتوقفش النشر): %s صفحة' % ar_num(len(warn_rows)))
        for rel, w in warn_rows[:6]:
            print('   %s — %s' % (rel, ' · '.join(w)))
    used = {rel for rel, _ in known} | {rel for rel, _, _ in expired}
    stale = [rel for rel in base if rel not in used]
    if known:
        print('باسلاين: صفر مخالفات جديدة · %s معروفة (تنتهي %s)'
              % (ar_num(len(known)), sorted({base[r][2] for r, _ in known if base[r][2]})[0] if any(base[r][2] for r, _ in known) else '—'))
    if stale:
        print('  (باسلاين مش مستخدم — الصفحة اتصلحت أو اتغيّر رقمها: %s)' % '، '.join(stale[:6]))
    if expired:
        for rel, problems, exp in expired[:25]:
            print('  FAIL %s — الباسلاين انتهى في %s: %s' % (rel, exp, ' · '.join(problems)),
                  file=sys.stderr)
        print('FAIL: %s صفحة باسلاينها انتهى ومحدش صلّحها' % ar_num(len(expired)), file=sys.stderr)
        return 1
    if fresh:
        for rel, problems in fresh[:25]:
            print('  FAIL %s — %s' % (rel, ' · '.join(problems)), file=sys.stderr)
        print('FAIL: عدّاد بيعدّ حاجة غير اللي بيسمّيها', file=sys.stderr)
        return 1
    print('{"strict":"ok","warned":%d,"failed":0,"known":%d,"exceptions":%d}'
          % (len(warn_rows), len(known), len(exc)))
    return 0


def main(root='dist'):
    books_bad = audit_books_in_header(root)
    if books_bad:
        for rel, books, papers in books_bad[:25]:
            print('  FAIL %s — %d كتب و%d ورقة في الصفحة، والهيدر مش بيذكر الكتب' % (rel, books, papers),
                  file=sys.stderr)
        print('FAIL: هيدر بيعدّ الورق بس والصفحة فيها كتب', file=sys.stderr)
        return 1
    base = load_base()
    rows = audit(root)
    bad, known = [], []
    for rel, wrong in rows:
        sig = '%d/%d' % (sum(w[1] for w in wrong), sum(w[2] for w in wrong))
        if rel in base and base[rel][0] == sig:
            known.append(rel)
        else:
            bad.append((rel, wrong))
    print('gate_counts: %d صفحة فيها جزء مش مطابق · في الباسلاين %d · فشل %d'
          % (len(rows), len(known), len(bad)))
    if bad:
        for rel, wrong in bad[:25]:
            print('  FAIL %s — %s' % (rel, ' · '.join('%s: %d والمقاس %d' % w for w in wrong)), file=sys.stderr)
        print('FAIL: عدّاد في الهيدر بيعدّ حاجة غير اللي بيسمّيها', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    _args = [a for a in sys.argv[1:] if not a.startswith('--')]
    _root = _args[0] if _args else 'dist'
    sys.exit(main_strict(_root) if '--strict' in sys.argv else main(_root))
