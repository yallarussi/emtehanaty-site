#!/usr/bin/env python3
"""gate_title_kind — عنوان الورقة لو بيدّعي نوع، لازم يكون نوعها المتحقق.

المكتب لقي ورقة في g/g2s لافتتها «نموذج استرشادي» وغلافها «نموذج اختبار شهر الفصل
الدراسي الثاني 2021-2020». العنوان بيدّعي حاجة والورقة بتقول حاجة تانية — نفس عيب
السنة بالظبط، بس في النوع.

القاعدة: أول جزء من <title> (قبل · أو |). لو بيبدأ بكلمة نوع من مفردات الموقع،
العائلة لازم تطابق عائلة النوع في data/doctype-verified.json. عنوان بيبدأ باسم
المادة («اللغة الفرنسية»، «امتحانات الثانوية العامة — كل الشعب») مش بيدّعي نوع،
فبيتخطى — ده مش تسامح، ده لأن مفيش ادّعاء يتناقض معه.

العائلات: امتحان (ورقة امتحان · امتحان · امتحان تجريبي · نموذج امتحان) ·
استرشادي (نموذج استرشادي · نموذج اختبار) · إجابة (نموذج إجابة · كراسة إجابة) ·
كتاب · مواصفات · تقييم (تقييم أسبوعي · تقييم الأسبوع N) · أداءات · حزمة.

    python3 scripts/gate_title_kind.py dist
Exit 0 = مفيش عنوان بيدّعي نوع غلط. 1 = فيه.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = os.path.join(ROOT, 'data/doctype-verified.json')

VOCAB = ['نموذج اختبار شهري', 'امتحان إدارة تعليمية', 'نموذج استرشادي (غير رسمي)', 'نموذج استرشادي', 'نموذج اختبار', 'نموذج امتحان',
         'نموذج إجابة', 'كراسة إجابة', 'ورقة امتحان', 'امتحان تجريبي', 'امتحان',
         'كتاب الطالب', 'مواصفات الورقة', 'حزمة ملفات', 'أداءات وتقييمات', 'تقييم أسبوعي']


def fam(w):
    w = re.sub(r'\s*[0-9٠-٩]+\s*$', '', w.strip()).strip()
    if w.startswith('تقييم الأسبوع') or w == 'تقييم أسبوعي':
        return 'تقييم'
    if w in ('ورقة امتحان', 'امتحان', 'امتحان تجريبي', 'نموذج امتحان'):
        return 'امتحان'
    if w == 'نموذج اختبار شهري':
        return 'شهري'
    if w == 'امتحان إدارة تعليمية':
        return 'إدارة'
    if w.startswith('نموذج استرشادي') or w == 'نموذج اختبار':
        return 'استرشادي'
    if w in ('نموذج إجابة', 'كراسة إجابة'):
        return 'إجابة'
    if w == 'كتاب الطالب':
        return 'كتاب'
    if w == 'مواصفات الورقة':
        return 'مواصفات'
    if w == 'أداءات وتقييمات':
        return 'أداءات'
    if w == 'حزمة ملفات':
        return 'حزمة'
    return None


def typeword(first):
    """كلمة النوع في أول العنوان، بحدود كلمة: «امتحانات» مش «امتحان»."""
    for v in sorted(VOCAB, key=len, reverse=True):
        if first == v or first.startswith(v + ' ') or first.startswith(v + '('):
            return v
    if re.match(r'^تقييم الأسبوع\s*[0-9٠-٩]+$', first):
        return 'تقييم أسبوعي'
    return None


def audit(root='dist'):
    kinds = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
    bad = []
    checked = 0
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
            key = '/w/' + rel.split('/')[1] if rel.startswith('w/') else None
            if not key or key not in kinds:
                continue
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'<title>(.*?)</title>', s, re.S)
            if not m:
                continue
            first = re.split(r'\s*[·|]\s*', m.group(1).strip())[0].strip()
            tw = typeword(first)
            if not tw:
                continue
            checked += 1
            if fam(tw) != fam(kinds[key]):
                bad.append((key, first, kinds[key]))
    return checked, bad


def main(root='dist'):
    checked, bad = audit(root)
    if bad:
        for k, first, t in bad[:25]:
            print('  FAIL %s — العنوان بيقول «%s» والبيانات بتقول «%s»' % (k, first, t), file=sys.stderr)
        print('FAIL: %d ورقة عنوانها بيدّعي نوع غير نوعها' % len(bad), file=sys.stderr)
        print('{"checked":%d,"failed":%d}' % (checked, len(bad)))
        return 1
    print('OK: %d ورقة عنوانها بيدّعي نوع، وكلها مطابقة · 0 فشل' % checked)
    return 0


if __name__ == '__main__':
    _a = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(_a[0] if _a else 'dist'))
