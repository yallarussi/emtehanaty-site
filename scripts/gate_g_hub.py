#!/usr/bin/env python3
"""gate_g_hub — `/g/` موجودة، وبتوصل لكل صفحات الصفوف اللي موجودة.

`/g/` كان ٤٠٤ و١٢ صفحة صف ملهاش أب. البوابة دي بتمنع رجوعه: الصفحة لازم تكون في
الشجرة، ولازم فيها لينك لكل `/g/<grade>/` موجود في الشجرة، وتسمّي الناقص.

    python3 scripts/gate_g_hub.py dist
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    dist = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dist')
    if not os.path.isabs(dist):
        dist = os.path.join(ROOT, dist)
    hub = os.path.join(dist, 'g', 'index.html')
    if not os.path.exists(hub):
        print('FAIL: /g/ مش موجودة في الشجرة')
        return 1
    page = open(hub, encoding='utf-8').read()
    have = set(re.findall(r'href="/g/([a-z0-9]+)/"', page))
    # الصفوف = اللي عليها ورق فعلًا في الفهرس. صفحات /g/ التانية (مواصفات الخارج،
    # المهارات المكتبية، الموسيقى) مش صفوف، وموسيقى أصلًا 301 — فمش داخلة المطلوب.
    AR = {'الثالث الثانوي': 'g3s'}
    grades = set()
    idx = os.path.join(ROOT, 'assets', 'data', 'search-index.json')
    for r in json.load(open(idx, encoding='utf-8')):
        if not (r.get('p') or '').startswith('/w/'):
            continue
        g = (r.get('g') or '').strip()
        if g in AR:
            grades.add(AR[g])
        elif g and re.fullmatch(r'[a-z0-9]+', g):
            grades.add(g)
        else:
            m = re.match(r'/w/emt-([a-z0-9]+)-[0-9a-f]{6}/', r['p'])
            if m:
                grades.add(m.group(1))
    gdir = os.path.join(dist, 'g')
    want = set()
    for d in sorted(os.listdir(gdir)):
        if d in grades and os.path.exists(os.path.join(gdir, d, 'index.html')):
            want.add(d)
    others = sorted(d for d in os.listdir(gdir)
                    if d not in grades and os.path.exists(os.path.join(gdir, d, 'index.html')))
    missing = sorted(want - have)
    extra = sorted(have - want)
    print('gate_g_hub: /g/ بتوصل لـ%d من %d صفحة صف · ناقص %d · لينكات لصفحات مش موجودة %d · صفحات /g/ مش صفوف (مش مطلوبة): %s'
          % (len(want & have), len(want), len(missing), len(extra), ', '.join(others) or 'مفيش'))
    if missing:
        print('  ناقص: %s' % ', '.join('/g/%s/' % m for m in missing[:20]))
    if extra:
        print('  لينك لصفحة مش موجودة: %s' % ', '.join('/g/%s/' % e for e in extra[:20]))
    if missing or extra:
        print('FAIL: /g/ مش بتغطي صفحات الصفوف')
        return 1
    print('OK: /g/ بتوصل لكل صفحات الصفوف')
    return 0


if __name__ == '__main__':
    sys.exit(main())
