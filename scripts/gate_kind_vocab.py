#!/usr/bin/env python3
"""نوع الملف في الفهرس لازم يكون نوع من القايمة المعتمدة.

القايمة دي هي الأنواع اللي الموقع بيستخدمها فعلاً والمكتب اعتمدها. أي نوع برّاها
(اسم صف، slug، عنوان مقال) = فشل نشر: النوع مش لافتة حرّة، ده خانة في الفهرس
بيتفلتر عليها الزائر.

    python3 scripts/gate_kind_vocab.py <site-dir>
"""
import json, os, re, sys

ALLOWED = {
    'تقييم أسبوعي', 'ورقة امتحان', 'امتحان', 'نموذج امتحان', 'نموذج استرشادي',
    'نموذج استرشادي (غير رسمي)', 'نموذج إجابة', 'نموذج اختبار', 'امتحان تجريبي',
    'مواصفات الورقة', 'كتاب الطالب', 'صفحة صف', 'صفحة بكالوريا',
    'صفحة ذوي احتياجات', 'صفحة تقييمات', 'صفحة سنة', 'صفحة', 'دليل الورقة', 'حزمة ملفات', 'أداءات وتقييمات', 'كراسة إجابة', 'غير محدد',
}

# أشكال الغلط اللي شفناها فعلاً: النوع بيبقى فيه سنة، أو اسم صف، أو جملة.
GRADE_WORDS = ('ابتدائي', 'إعدادي', 'اعدادي', 'ثانوي', 'البكالوريا')
YEAR_RX = re.compile(r'\d{4}\s*/\s*\d{4}|\b20\d\d\b')


def bad_shape(head):
    if YEAR_RX.search(head):
        return 'فيه سنة'
    if any(w in head for w in GRADE_WORDS) or re.fullmatch(r'p\d', head):
        return 'اسم صف'
    if len(head.split()) > 6:
        return 'أكتر من ٦ كلمات'
    return ''


def _vocab():
    """قايمة الأنواع بتتولّد من البيانات (scripts/build_kind_vocab.py)، مش من إيد هنا.

    قايمة مكتوبة بالإيد بتخلف عن البيانات: نوع جديد يتولد في الخانة ويغيب عن
    المقارنة، فالبوابة تعدّي التعارض اللي المفروض تمسكه.
    """
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/kind-vocab.json')
    try:
        return set(json.load(open(f, encoding='utf-8'))['kinds'])
    except (OSError, KeyError):
        raise SystemExit('STOP: data/kind-vocab.json مش موجود — شغّل scripts/build_kind_vocab.py')


TOKENS = _vocab()


def verified_map(root):
    try:
        return json.load(open(os.path.join(root, 'data/doctype-verified.json'), encoding='utf-8'))
    except OSError:
        return {}


def desc_kind_mismatch(root, idx):
    """صفحة نوعها متحقق ووصفها بيقول نوع تاني = فشل.
    الصفحة اللي نوعها مش متحقق ملهاش وصف نوعي، فمفيش تعارض تتوقف عليه."""
    ver = verified_map(root)
    bad = []
    for e in idx:
        p = e.get('p', '')
        if not p.startswith('/w/'):
            continue
        f = os.path.join(root, p.strip('/'), 'index.html')
        if not os.path.exists(f):
            continue
        s = open(f, encoding='utf-8').read()
        m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        if not m:
            continue
        kind = re.sub('<[^>]+>', '', m.group(1)).strip()
        if ver.get(p.rstrip('/')) != kind:
            continue
        dm = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not dm:
            continue
        desc = dm.group(1)
        segs = [x.strip() for x in re.split(r'\s*[·—]\s*', desc) if x.strip()]
        other = [x for x in segs if x in TOKENS and x != kind]
        if other:
            bad.append((p, kind, other[0]))
    return bad


CHIP_KINDS = TOKENS


def chip_mismatch(root):
    """الشيب اللي بيعرض النوع لازم يقول نفس اللي الخانة بتقوله.

    الصفحة اللي بتعرض نوعين مختلفين على الزائر غلط مهما كان النوع الصح.
    سكربت مرة واحدة عدّل الخانة والعنوان وساب الشيب — ١٣٧ صفحة بقيت متناقضة.
    """
    bad = []
    for dp, dn, fn in os.walk(os.path.join(root, 'w')):
        if 'index.html' not in fn:
            continue
        s = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
        m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        if not m:
            continue
        cell = re.sub('<[^>]+>', '', m.group(1)).strip()
        chips = [c.strip() for c in re.findall(r'<li class="chip chip--plain">([^<]*)</li>', s)
                 if c.strip() in CHIP_KINDS]
        if chips and chips[0] != cell:
            bad.append((os.path.relpath(dp, root), cell, chips[0]))
    return bad


def main(root):
    idx = json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8'))
    bad = []
    for e in idx:
        k = (e.get('k') or '').strip()
        if not k:
            continue
        head = k.split(' — ')[0].strip()
        if head not in ALLOWED:
            bad.append((e.get('p', ''), head, 'برّه القايمة'))
            continue
        if e.get('p', '').count('/') == 2 and not head.startswith('صفحة'):
            bad.append((e.get('p', ''), head, 'صفحة فهرس لازم نوعها يبدأ بـ«صفحة»'))
            continue
        why = bad_shape(head)
        if why:
            bad.append((e.get('p', ''), head, why))
    ch = chip_mismatch(root)
    if ch:
        print('FAIL: %d صفحة شيبها بيقول نوع غير خانتها' % len(ch))
        for p, c, k in ch[:8]:
            print('  %-45s cell=%s chip=%s' % (p, c, k))
        pass
    dm = desc_kind_mismatch(root, idx)
    if dm:
        print('FAIL: %d صفحة نوعها متحقق ووصفها بيقول نوع تاني' % len(dm))
        for p, k, o in dm[:8]:
            print('  %-45s kind=%s desc=%s' % (p, k, o))
        bad.extend(dm)
    if not bad and not ch and not dm:
        print('OK: كل نوع في الفهرس من القايمة المعتمدة، والشيب = الخانة، والوصف = النوع (%d مدخل)' % len(idx))
        return 0
    if bad:
        print('FAIL: %d مدخل نوعه برّه القايمة المعتمدة' % len(bad))
        for p, k, why in bad[:10]:
            print('  %-45s %-28s (%s)' % (p, k, why))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
