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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = os.path.join(ROOT, 'data/doctype-verified.json')
AR = '٠١٢٣٤٥٦٧٨٩'

# الوحدة في الهيدر → أنواع الأوراق اللي بتتعدّ. جدول صريح، مش تخمين في مكان تاني.
UNIT_KINDS = {
    'ورقة': ('ورقة امتحان', 'امتحان', 'امتحان تجريبي'),
    'نموذج استرشادي': ('نموذج استرشادي', 'نموذج استرشادي (غير رسمي)', 'نموذج اختبار', 'نموذج امتحان'),
    'نموذج إجابة': ('نموذج إجابة',),
    'مواصفة': ('مواصفات الورقة',),
    'مواصفات': ('مواصفات الورقة',),
    'كتاب': ('كتاب الطالب',),
    'تقييم أسبوعي': ('تقييم أسبوعي',),
    'حزمة دمج': ('حزمة ملفات',),
    'ملف': tuple(),
}


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def is_hub(root, rel):
    d = os.path.dirname(rel)
    if not d:
        return False
    try:
        return any(os.path.isfile(os.path.join(root, d, n, 'index.html')) for n in os.listdir(os.path.join(root, d)))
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


def plan(root='dist'):
    kinds = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
    out = []
    for dp, _, fn in os.walk(root):
        for f in fn:
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root)
            if not is_hub(root, rel):
                continue
            s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'(<h1[^>]*>.*?</h1>\s*<p class="h2sub">)(.*?)(</p>)', s, re.S)
            if not m:
                continue
            head = m.group(2)
            counts = Counter(kinds.get(l, '?') for l in child_links(root, rel))
            pairs = []
            for pm in re.finditer(r'<bdi dir="ltr">([٠-٩0-9]+)</bdi>\s*([ء-ي][ء-ي ]*)', head):
                unit = pm.group(2).strip()
                key = next((k for k in UNIT_KINDS if unit.startswith(k)), None)
                if not key:
                    continue
                want = sum(counts.get(k, 0) for k in UNIT_KINDS[key]) if UNIT_KINDS[key] else sum(counts.values())
                pairs.append((int(''.join(str(AR.index(c)) if c in AR else c for c in pm.group(1))), want, unit, key))
            if pairs:
                out.append((rel, head, pairs))
    return out


def rewrite(head, pairs):
    for old, new, unit, key in pairs:
        head = re.sub(r'<bdi dir="ltr">%s</bdi>(\s*%s)' % (re.escape(ar(old)), re.escape(unit)),
                      '<bdi dir="ltr">%s</bdi>\\1' % ar(new), head, count=1)
    return head


def main(argv):
    root = 'dist'
    rows = plan(root)
    changed = [(rel, [(o, n, u) for o, n, u, _ in pairs if o != n]) for rel, _, pairs in rows]
    changed = [c for c in changed if c[1]]
    if '--dry' in argv:
        for rel, ch in changed:
            print('  %-42s %s' % (rel, ' · '.join('%s→%s (%s)' % (ar(o), ar(n), u) for o, n, u in ch)))
        print('dry: %d صفحة هتتغيّر من %d' % (len(changed), len(rows)))
        return 0
    if '--check' in argv:
        if changed:
            print('FAIL: عدّاد الفهرس مش من الداتا:', [c[0] for c in changed][:5], file=sys.stderr)
            return 1
        print('OK: %d صفحة فهرس عدّادها من الداتا' % len(rows))
        return 0
    for rel, head, pairs in rows:
        new_head = rewrite(head, pairs)
        if new_head == head:
            continue
        p = os.path.join(root, rel)
        s = open(p, encoding='utf-8', errors='replace').read()
        s = s.replace(head, new_head, 1)
        open(p, 'w', encoding='utf-8').write(s)
    print('hub counts written from data: %d pages changed' % len(changed))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
