#!/usr/bin/env python3
"""gate_gov_meta — صفحة المحافظة لازم تتكلم عن نفسها في كل حقل في الهيد.

بيمنع العيب اللي اتنشر: ٦ صفحات محافظات canonical وog:url وdescription بتوعهم
كانوا بتوع القاهرة.

الشروط (أي واحد يفشل → فشل):
 ١. canonical = لينك الصفحة نفسها
 ٢. og:url = canonical
 ٣. h1 وtitle وog:title وtwitter:title فيهم اسم المحافظة
 ٤. description مفيهوش اسم محافظة تانية
 ٥. description فيه اسم المحافظة نفسه (أو بيقول «لم تعلن» صريح)

الاستخدام:
  python3 gate_gov_meta.py --dir pages/            # ملفات dates_gov_<slug>.html
  python3 gate_gov_meta.py --dir live/ --prefix gov_
"""
import argparse
import os
import re
import sys

BASE = 'https://emtehanaty.com/dates/gov/'

GOVS = {
    'cairo': 'القاهرة', 'giza': 'الجيزة', 'qalyubia': 'القليوبية', 'alexandria': 'الإسكندرية',
    'dakahlia': 'الدقهلية', 'sharqia': 'الشرقية', 'gharbia': 'الغربية', 'menoufia': 'المنوفية',
    'beheira': 'البحيرة', 'kafrelsheikh': 'كفر الشيخ', 'damietta': 'دمياط', 'portsaid': 'بورسعيد',
    'ismailia': 'الإسماعيلية', 'suez': 'السويس', 'northsinai': 'شمال سيناء', 'southsinai': 'جنوب سيناء',
    'benisuef': 'بني سويف', 'fayoum': 'الفيوم', 'minya': 'المنيا', 'asyut': 'أسيوط',
    'sohag': 'سوهاج', 'qena': 'قنا', 'luxor': 'الأقصر', 'aswan': 'أسوان',
    'redsea': 'البحر الأحمر', 'newvalley': 'الوادي الجديد', 'matrouh': 'مطروح',
}
UNANNOUNCED = ('لم تعلن', 'لسه ما أعلنتش', 'مفيش جدول منشور')


def get(html, pattern):
    m = re.search(pattern, html, re.S)
    return m.group(1).strip() if m else ''


def check(slug, html):
    name = GOVS[slug]
    own = BASE + slug + '/'
    errs = []
    can = get(html, r'<link rel="canonical" href="([^"]+)"')
    ogu = get(html, r'property="og:url" content="([^"]+)"')
    title = get(html, r'<title>(.*?)</title>')
    ogt = get(html, r'property="og:title" content="([^"]+)"')
    twt = get(html, r'property="twitter:title" content="([^"]+)"')
    desc = get(html, r'name="description" content="([^"]*)"')
    h1 = get(html, r'<h1[^>]*>(.*?)</h1>')
    h1 = re.sub(r'<[^>]+>', '', h1)

    if can != own:
        errs.append('canonical = %s' % (can.replace('https://emtehanaty.com', '') or 'مفقود'))
    if ogu != can:
        errs.append('og:url ≠ canonical (%s)' % (ogu.replace('https://emtehanaty.com', '') or 'مفقود'))
    for label, val in (('h1', h1), ('title', title), ('og:title', ogt), ('twitter:title', twt)):
        if name not in val:
            errs.append('%s مفيهوش «%s»' % (label, name))
    others = [n for s, n in GOVS.items() if s != slug and n in desc]
    if others:
        errs.append('description فيه محافظة تانية: %s' % ' · '.join(others[:3]))
    if name not in desc and not any(k in desc for k in UNANNOUNCED):
        errs.append('description مش عن المحافظة دي ومش بيقول «لم تعلن»')
    return errs, dict(canonical=can, og_url=ogu, desc=desc[:70], h1=h1[:50])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--prefix', default='')
    a = ap.parse_args()
    fails = 0
    for slug, name in GOVS.items():
        path = os.path.join(a.dir, '%s%s.html' % (a.prefix, slug))
        if not os.path.exists(path):
            # البناء بينتج مجلدات: <dir>/<slug>/index.html
            path = os.path.join(a.dir, slug, 'index.html')
        if not os.path.exists(path):
            continue
        html = open(path, encoding='utf-8').read()
        errs, info = check(slug, html)
        if errs:
            fails += 1
            print('❌ %-12s %s' % (slug, ' | '.join(errs)))
        else:
            print('✅ %-12s canonical=%s' % (slug, info['canonical'].replace('https://emtehanaty.com', '')))
    print()
    if fails:
        print('❌ فشل %d صفحة' % fails)
        sys.exit(1)
    print('✅ كل صفحات المحافظات بتتكلم عن نفسها')


if __name__ == '__main__':
    main()
