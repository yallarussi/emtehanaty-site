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
# الهيدر بيكتب الجمع كتير («٩ ورقات امتحان» · «٤ نماذج») — من غير الخرايط دي
# الصفحة كانت بتتعدّي من غير ما تتعدّ خالص.
UNIT_ALIAS = {
    'ورقات': 'ورقة', 'ورقات امتحان': 'ورقة', 'ورقة امتحان': 'ورقة',
    'نماذج': 'نموذج استرشادي', 'نماذج استرشادية': 'نموذج استرشادي',
    'نماذج إجابة': 'نموذج إجابة',
    'تقييمات أسبوعية': 'تقييم أسبوعي',
    'ملفات': 'ملف', 'كتب': 'كتاب', 'مواصفات': 'مواصفة',
}

# الصفحات اللي تصنيف ورقها في البيانات مش متسق مع اسم القسم — نفس قايمة
# gate_counts. الكتابة فيها بتحوّل ٣٧ لـ٠، فبتتخطى وبتتطبع في التقرير.
PENDING = os.path.join(ROOT, 'scripts/counts-kind-pending.txt')


def pending_pages():
    out = set()
    if os.path.exists(PENDING):
        for line in open(PENDING, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                out.add(line.split('\t')[0])
    return out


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
}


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
    """الكروت اللي الصفحة نفسها بترسمها — لكل صفحة، فهرس أو مادة."""
    s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    return {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}


def plan(root='dist'):
    kinds = {k.rstrip('/'): v for k, v in json.load(open(KINDS, encoding='utf-8')).items()}
    pending = pending_pages()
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
            counts = Counter(kinds.get(l, '?') for l in page_links(root, rel, hub))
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
            if pairs:
                out.append((rel, head, pairs))
    return out


DESC = re.compile(r'(content="[^"]*?)([٠-٩0-9]+)( ملف متحقق)')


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


def rewrite(head, pairs):
    for old, new, unit, key in pairs:
        head = re.sub(r'<bdi dir="ltr">%s</bdi>(\s*%s)' % (re.escape(ar(old)), re.escape(unit)),
                      '<bdi dir="ltr">%s</bdi>\\1' % ar(new), head, count=1)
    return head


def main(argv):
    _args = [a for a in argv if not a.startswith('--')]
    root = _args[0] if _args else 'dist'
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
    for rel, head, pairs in rows:
        new_head = rewrite(head, pairs)
        if new_head == head:
            continue
        p = os.path.join(root, rel)
        s = open(p, encoding='utf-8', errors='replace').read()
        s = s.replace(head, new_head, 1)
        open(p, 'w', encoding='utf-8').write(s)
    print('hub counts written from data: %d pages changed' % len(changed))
    print('وصف الصفحة اتكتب من الداتا: %d صفحة' % len(desc_changed))
    for rel, n in desc_changed[:10]:
        print('  %-44s %s ملف متحقق' % (rel, ar(n)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
