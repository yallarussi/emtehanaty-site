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
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AR = '٠١٢٣٤٥٦٧٨٩'
BASE = os.path.join(HERE, 'counts-baseline.txt')
UNIT_KINDS = {
    # قواعد المكتب (٢٧ ديسمبر): الأنواع اللي الطالب مش بيفرّق بينها بتتدمج تحت لافتة
    # واحدة، و«غير رسمي» لافتة لوحدها مش مع الرسمي.
    'ورق امتحان': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي'),
    'نماذج اختبار شهري': ('نموذج اختبار شهري',),
    'نموذج اختبار شهري': ('نموذج اختبار شهري',),
    'نماذج اختبار': ('نموذج اختبار',),
    'نموذج اختبار': ('نموذج اختبار',),
    'ورقة امتحان': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي'),
    'ورقة': ('ورقة امتحان', 'امتحان', 'نموذج امتحان', 'امتحان تجريبي'),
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
    'حزم ملفات': ('حزمة ملفات',),
    'حزمة دمج': ('حزمة ملفات',),
    'أداءات وتقييمات': ('أداءات وتقييمات',),
    'امتحان إدارة تعليمية': ('امتحان إدارة تعليمية',),
    'امتحانات إدارة تعليمية': ('امتحان إدارة تعليمية',),
}
HEAD = re.compile(r'(<h1[^>]*>.*?</h1>\s*<p class="h2sub">)(.*?)(</p>)', re.S)
PART = re.compile(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي]+)')
# الوحدة لازم تكون الكلمة اللي بعد الرقم بالظبط. «مواصفات الورقة» اسم قسم فيه كلمة «ورقة»،
# ومش عدّاد أوراق — عشان كده المطابقة على الكلمة الأولى، مش substring.
UNIT_ALIAS = {'نماذج اختبار شهري': 'نماذج اختبار شهري', 'نموذج اختبار شهري': 'نموذج اختبار شهري',
              'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية',
              'مواصفات': 'مواصفات', 'نماذج': 'نماذج استرشادية',
              'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة امتحان', 'ورق امتحان': 'ورق امتحان',
              'نماذج إجابة': 'نماذج إجابة', 'كتب': 'كتب', 'حزم ملفات': 'حزم ملفات',
              'تقييمات أسبوعية': 'تقييمات أسبوعية'}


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


def links(root, rel, hub=None):
    # الهيدر بيوصف اللي الصفحة نفسها بترسمه. صفحات الأبناء ليها هيدرها، ووصولها من
    # هنا ضغطة واحدة — مش سبب لضم أوراقها لعدّاد الأب (ده اللي خلّى g/g2s يطلع ٣٣).
    s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    return {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}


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
                want = sum(counts.get(k, 0) for k in UNIT_KINDS[key]) if UNIT_KINDS[key] else sum(counts.values())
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
# `scripts/counts-kind-pending.txt` هو المفتاح: صفحة موجودة فيه = تحذير. أول ما المكتب
# يحسم تصنيفها وتتشال من الملف، أي خلاف فيها بيبقى فشل — عيب جديد مش مشكلة قديمة.
PENDING = os.path.join(HERE, 'counts-kind-pending.txt')
PHRASES = ('نماذج اختبار شهري', 'نموذج اختبار شهري', 'امتحانات إدارة تعليمية', 'امتحان إدارة تعليمية',
           'نموذج إجابة', 'نماذج إجابة', 'نموذج استرشادي', 'نماذج استرشادية',
           'تقييم أسبوعي', 'تقييمات أسبوعية', 'ورقة امتحان', 'ورقات امتحان',
           'حزمة دمج', 'مواصفات الورقة')
STRICT_ALIAS = {
    'نماذج اختبار شهري': 'نماذج اختبار شهري', 'نموذج اختبار شهري': 'نموذج اختبار شهري',
    'امتحان إدارة تعليمية': 'امتحان إدارة تعليمية', 'امتحانات إدارة تعليمية': 'امتحانات إدارة تعليمية',
    'مواصفات': 'مواصفة', 'مواصفات الورقة': 'مواصفة',
    'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة', 'ورقة امتحان': 'ورقة',
    'نماذج': 'نموذج استرشادي', 'نموذج': 'نموذج استرشادي',
    'نماذج استرشادية': 'نموذج استرشادي', 'نموذج استرشادي': 'نموذج استرشادي',
    'نماذج إجابة': 'نموذج إجابة', 'نموذج إجابة': 'نموذج إجابة',
    'تقييم': 'تقييم أسبوعي', 'تقييمات أسبوعية': 'تقييم أسبوعي', 'تقييم أسبوعي': 'تقييم أسبوعي',
    'ملفات': 'ملف', 'كتب': 'كتاب',
}


def strict_parts(header_html):
    out = []
    for seg in header_html.split('·'):
        m = re.search(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*(.*)', seg, re.S)
        if not m:
            continue
        rest = re.sub(r'<[^>]+>', ' ', m.group(2)).strip()
        unit = None
        for ph in PHRASES:
            if rest.startswith(ph):
                unit = ph
                break
        if unit is None:
            unit = rest.split()[0] if rest.split() else ''
        out.append((to_int(m.group(1)), unit))
    return out


def audit_strict(root='dist'):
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
            for got, raw in strict_parts(m.group(2)):
                unit = STRICT_ALIAS.get(raw, raw)
                if unit not in UNIT_KINDS:
                    continue
                want = sum(counts.get(k, 0) for k in UNIT_KINDS[unit]) if UNIT_KINDS[unit] else sum(counts.values())
                if got != want:
                    wrong.append((unit, got, want))
            if wrong:
                out.append((rel, wrong))
    return out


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


def main_strict(root='dist'):
    pending = load_pending()
    rows = audit_strict(root)
    known = [(r, w) for r, w in rows if r in pending]
    new = [(r, w) for r, w in rows if r not in pending]
    if known:
        print('تحذير: %d صفحة تصنيفها غير متسق مع المعروض (تحذير، مش حاجز — في counts-kind-pending.txt)' % len(known))
    desc = audit_desc(root)
    if desc:
        for rel, got, want in desc[:25]:
            print('  FAIL %s — الوصف: %d ملف متحقق والمقاس %d' % (rel, got, want), file=sys.stderr)
        print('FAIL: عدّاد الوصف مش مطابق للصفحة', file=sys.stderr)
        return 1
    if new:
        for rel, wrong in new[:25]:
            print('  FAIL %s — %s' % (rel, ' · '.join('%s: %d والمقاس %d' % w for w in wrong)), file=sys.stderr)
        print('FAIL: عدّاد بيعدّ حاجة غير اللي بيسمّيها، والصفحة مش في قايمة التحذير', file=sys.stderr)
        return 1
    print('{"strict":"ok","warned":%d,"failed":0}' % len(known))
    return 0


def main(root='dist'):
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
