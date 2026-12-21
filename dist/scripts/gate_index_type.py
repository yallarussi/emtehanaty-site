#!/usr/bin/env python3
"""نوع الملف في الفهرس لازم يطابق نوع الملف على الصفحة.

`k` = النوع — الفئة — الصف. الجزء الأول لازم يساوي خانة «نوع الملف» في الصفحة
المرسومة. الفهرس كان بياخد النوع من الأرشيف، فصفحة اتصلّح نوعها تفضل في البحث
بكلمة مش مكتوبة عليها — والمستخدم بيدوّر «امتحان» فيطلع له «كتاب الوزارة».

    python3 scripts/gate_index_type.py <site-dir>
"""
import html, json, os, re, sys


def page_type(s):
    m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else None


def main(root):
    idx = json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8'))
    bad = []
    checked = 0
    for e in idx:
        p = e.get('p', '')
        if not p.startswith('/w/'):
            continue
        f = os.path.join(root, p.strip('/'), 'index.html')
        if not os.path.exists(f):
            continue
        t = page_type(open(f, encoding='utf-8').read())
        if not t:
            continue
        checked += 1
        kt = (e.get('k') or '').split(' — ')[0].strip()
        if kt != t:
            bad.append((p, kt, t))
    if not bad:
        print('OK: نوع الملف في الفهرس = نوعه على الصفحة لكل ورقة (%d)' % checked)
        return 0
    print('FAIL: %d row(s) carry a type the page does not say' % len(bad))
    for p, kt, t in bad[:8]:
        print('  %-28s index=%-18r page=%r' % (p, kt, t))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
