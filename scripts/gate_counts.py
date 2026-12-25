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
    'ورقة': ('ورقة امتحان', 'امتحان', 'امتحان تجريبي'),
    'نموذج استرشادي': ('نموذج استرشادي', 'نموذج استرشادي (غير رسمي)', 'نموذج اختبار', 'نموذج امتحان'),
    'نموذج إجابة': ('نموذج إجابة',),
    'مواصفة': ('مواصفات الورقة',),
    'مواصفات': ('مواصفات الورقة',),
    'كتاب': ('كتاب الطالب',),
    'تقييم أسبوعي': ('تقييم أسبوعي',),
    'حزمة دمج': ('حزمة ملفات',),
    'ملف': (),
}
HEAD = re.compile(r'(<h1[^>]*>.*?</h1>\s*<p class="h2sub">)(.*?)(</p>)', re.S)
PART = re.compile(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي]+)')
# الوحدة لازم تكون الكلمة اللي بعد الرقم بالظبط. «مواصفات الورقة» اسم قسم فيه كلمة «ورقة»،
# ومش عدّاد أوراق — عشان كده المطابقة على الكلمة الأولى، مش substring.
UNIT_ALIAS = {'مواصفات': 'مواصفة', 'نماذج': 'نموذج'}


def to_int(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


def is_hub(root, rel):
    d = os.path.dirname(rel)
    if not d:
        return False
    try:
        return any(os.path.isfile(os.path.join(root, d, n, 'index.html')) for n in os.listdir(os.path.join(root, d)))
    except OSError:
        return False


def links(root, rel, hub):
    if not hub:
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        return {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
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
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
