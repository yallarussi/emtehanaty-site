#!/usr/bin/env python3
"""gate_counts — الرقم اللي في هيدر الصفحة = عدد العناصر المعروضة تحته.

`national-exams-all-sections` بتقول «٨ ورقة» وتعرض ٢. الرقم ده وعد للزائر بعدد
اللي هيلاقيه، ولما يقل عنه، الصفحة بتكدب من غير ما تبان مكسورة.

القاعدة: أول عدّاد في الصفحة (`<p class="h2sub">N ورقة|نموذج|ملف|جدول|كتاب` بعد الـh1)
بيتقارن بعدد الأوراق الفريدة اللي الصفحة بتوصلها (`/w/...`). الصفحات اللي مالهاش
عدّاد في الهيدر مش داخلة في الفحص، وعددها بيتطبع.

`scripts/counts-baseline.txt` فيها الصفحات اللي عدّادها غلط النهاردة (كل سطر:
المسار، العدّاد، العناصر، السبب). القايمة تنقص بس — أي صفحة فيها بتتغيّر أرقامها
أو أي صفحة جديدة بتفشل. الصفحة اللي في الباسلاين واتصلحت بتتشال منه.

    python3 scripts/gate_counts.py dist
Exit 0 = كل صفحة إما مطابقة أو في الباسلاين بأرقامها. 1 = فيه فشل جديد.
"""
import os, re, sys

AR = '٠١٢٣٤٥٦٧٨٩'
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'counts-baseline.txt')
PAT = re.compile(r'<h1[^>]*>.*?</h1>\s*<p class="h2sub">(?:<bdi dir="ltr">)?([٠-٩0-9]+)(?:</bdi>)?\s*(ورقة|نموذج|ملف|جدول|كتاب)', re.S)


def to_int(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


def children_papers(root, rel):
    """مجموع الأوراق في الصفحات الأبناء — الرقم اللي هيدر الفهرس لازم يساويه."""
    base = os.path.dirname(rel)
    hrefs = set()
    for dp, _, fn in os.walk(os.path.join(root, base)):
        for f in fn:
            if f != 'index.html':
                continue
            q = os.path.join(dp, f)
            if os.path.relpath(q, root) == rel:
                continue
            s = open(q, encoding='utf-8', errors='replace').read()
            hrefs |= set(re.findall(r'href="(/w/[^"]+)"', s))
    return len(hrefs)


def is_hub(root, rel):
    """فهرس = جنبه على الديسك مجلدات فيها صفحات (صفحات أبناء)."""
    base = os.path.dirname(rel)
    if not base:
        return False
    d = os.path.join(root, base)
    try:
        for name in os.listdir(d):
            if os.path.isfile(os.path.join(d, name, 'index.html')):
                return True
    except OSError:
        return False
    return False


def load_base():
    base = {}
    if os.path.exists(BASE):
        for line in open(BASE, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            base[parts[0]] = (parts[1], parts[2], parts[3] if len(parts) > 3 else '')
    return base


def main(root='dist'):
    base = load_base()
    bad, known, checked = [], [], 0
    for dp, _, fn in os.walk(root):
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root)
            s = open(p, encoding='utf-8', errors='replace').read()
            m = PAT.search(s)
            if not m:
                continue
            hub = is_hub(root, rel)
            items = children_papers(root, rel) if hub else len(set(re.findall(r'href="(/w/[^"]+)"', s)))
            if items == 0:
                continue
            checked += 1
            head = to_int(m.group(1))
            if head == items:
                continue
            key = (str(head), str(items))
            if rel in base and base[rel][:2] == key:
                known.append(rel)
            else:
                bad.append((rel, head, items, m.group(2)))
    print('gate_counts: %d صفحة بعدّاد في الهيدر · مطابقة %d · في الباسلاين %d · فشل %d'
          % (checked, checked - len(known) - len(bad), len(known), len(bad)))
    if bad:
        for b in bad[:25]:
            print('  FAIL %s — الهيدر %d · المعروض %d (%s)' % b, file=sys.stderr)
        print('FAIL: عدّاد الصفحة مش عدد اللي فيها', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
