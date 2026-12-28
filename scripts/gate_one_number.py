#!/usr/bin/env python3
"""gate_one_number — رقمين مختلفين لنفس الموضوع على نفس الصفحة = فشل بناء.

العيب اللي عمل البوابة (٢٨ ديسمبر، القليوبية): وصف الصفحة كان بيقول «١٩ صف»،
وسطر «مواعيد … من المصدر» على نفس الصفحة بيقول «على ١٣ صف». البوابتين اللي عندنا
عدّوا لأن كل واحدة كانت بتعدّ جدول مختلف — يعني البوابات بتحمي الأرقام من مصدرها،
ومش بتحمي القارئ من رقمين على نفس الشاشة.

القاعدة: أي رقم متبوع بكلمة «صف» (أو «صفوف») على صفحة محافظة لازم يكون متسمّى لو
فيه رقم تاني بنفس الكلمة. التسمية المسموحة: «صفوف مواد يوم بيوم» · «صف مدى» ·
«صف بالمدى» · «صف من خبر اعتماد/بيان/جدول رسمي» (دي لافتة المصدر).

    python3 scripts/gate_one_number.py dates/gov
Exit 0 = كل رقم «صف» على الصفحة متسمّى أو وحيد.
"""
import glob, os, re, sys

NAMED = ('مواد يوم بيوم', 'صف مدى', 'صفوف مدى', 'صف بالمدى', 'صفوف بالمدى',
         'من صور المستند', 'المستند المختوم', 'جدول ·', 'بالمدى', 'بالمدي')
NUM = re.compile(r'([٠-٩0-9]+)\s*(?:صفوف|صف)(?![ء-ي])')


def numbers(s):
    # الوصف في <meta> بيتشال مع الوسوم لو قريت النص المسطّح — والعيب الأصلي كان
    # بالظبط بين الوصف والجدول. فبنقراه لوحده ونحطه في النص.
    meta = re.findall(r'<meta name="(?:description|og:description)" content="([^"]*)"', s)
    text = ' '.join(meta) + ' ' + re.sub(r'<[^>]+>', ' ', s)
    out = []
    for m in NUM.finditer(text):
        if len(m.group(1)) == 4:   # سنة مش عدد صفوف
            continue
        tail = text[m.end():m.end() + 40]
        out.append((m.group(1), any(k in tail for k in NAMED), tail.strip()[:40]))
    return out


def main(root):
    bad = []
    pages = 0
    for p in sorted(glob.glob(os.path.join(root, '*', 'index.html'))):
        s = open(p, encoding='utf-8').read()
        pages += 1
        nums = numbers(s)
        # القاعدة: قيمة مختلفة مرتين من غير تسمية = الطالب بيقرا رقمين لنفس الحاجة.
        # رقم واحد غير متسمّى + أرقام متسمّية (جدول المستند · مواد يوم بيوم) مسموح.
        unnamed = [(v, t) for v, named, t in nums if not named]
        uvals = {v for v, _ in unnamed}
        if len(uvals) > 1:
            bad.append((os.path.basename(os.path.dirname(p)), sorted(uvals), unnamed[:3]))
    for slug, vals, un in bad:
        print('  FAIL %s — أرقام «صف» مختلفة (%s) وفيها غير متسمّى: %s'
              % (slug, ' · '.join(vals), un), file=sys.stderr)
    if bad:
        print('FAIL: %d صفحة فيها رقمين مختلفين لنفس الموضوع' % len(bad), file=sys.stderr)
        return 1
    print('OK: %d صفحة — كل رقم «صف» متسمّى أو وحيد' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dates/gov'))
