#!/usr/bin/env python3
"""نوع الملف في الفهرس لازم يكون نوع من القايمة المعتمدة.

القايمة دي هي الأنواع اللي الموقع بيستخدمها فعلاً وباسل اعتمدها. أي نوع برّاها
(اسم صف، slug، عنوان مقال) = فشل نشر: النوع مش لافتة حرّة، ده خانة في الفهرس
بيتفلتر عليها الزائر.

    python3 scripts/gate_kind_vocab.py <site-dir>
"""
import json, os, sys

ALLOWED = {
    'تقييم أسبوعي', 'ورقة امتحان', 'امتحان', 'نموذج امتحان', 'نموذج استرشادي',
    'نموذج استرشادي (غير رسمي)', 'نموذج إجابة', 'نموذج اختبار', 'امتحان تجريبي',
    'مواصفات الورقة', 'كتاب الطالب', 'صفحة صف', 'صفحة بكالوريا',
    'صفحة ذوي احتياجات', 'صفحة تقييمات',
}


def main(root):
    idx = json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8'))
    bad = []
    for e in idx:
        k = (e.get('k') or '').strip()
        if not k:
            continue
        head = k.split(' — ')[0].strip()
        if head not in ALLOWED:
            bad.append((e.get('p', ''), head))
    if not bad:
        print('OK: كل نوع في الفهرس من القايمة المعتمدة (%d مدخل)' % len(idx))
        return 0
    print('FAIL: %d مدخل نوعه برّه القايمة المعتمدة' % len(bad))
    for p, k in bad[:10]:
        print('  %-45s %s' % (p, k))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
