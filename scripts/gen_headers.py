#!/usr/bin/env python3
"""هيدر `/special-needs/*` من التصنيف — دالة واحدة، مش نص بإيد.

المرجع: `new-headers-v2-31dec.json` (مكتب امتحاناتي، ١ يناير ٢٠٢٧). الهيدر بيتولّد من
عناصر الصفحة نفسها (`div.file`) وتصنيفها في `data/doctype-verified.json`، بيتجمّع في
تلات خانات، وبينزل بأرقام عربية — كله من `lib_render.header_text`.

الهاب مستثنى بقرار المستخدم: هيدره بيعدّ شجرته، ومش بيتولّد من عناصر صفحته.

    python3 scripts/gen_headers.py --ref FILE [--apply] [--dist]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate_counts
import lib_render

H2SUB = re.compile(r'(<p class="h2sub">)(.*?)(</p>)', re.S)
HUBS = {'/special-needs/hearing-impairment/', '/special-needs/intellectual-disability/',
        '/special-needs/integration/'}


def main(argv):
    apply_ = '--apply' in argv
    root = 'dist' if '--dist' in argv else '.'
    ref_path = None
    for i, a in enumerate(argv):
        if a == '--ref' and i + 1 < len(argv):
            ref_path = argv[i + 1]
    ref = json.load(open(ref_path, encoding='utf-8')) if ref_path else {}
    done, diff = 0, []
    for path, want in sorted(ref.items()):
        if path in HUBS:
            continue
        rel = path.strip('/') + '/index.html'
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            diff.append((path, 'الصفحة مش موجودة', want['new']))
            continue
        items = gate_counts.items_of(root, rel, False)
        header = lib_render.header_text(dict(__import__('collections').Counter(items.values())))
        s = open(p, encoding='utf-8').read()
        m = H2SUB.search(s)
        if not m:
            diff.append((path, 'مفيش h2sub', want['new']))
            continue
        new = s[:m.start(2)] + header + s[m.end(2):]
        if new != s:
            done += 1
            if apply_:
                open(p, 'w', encoding='utf-8').write(new)
        if header != want['new']:
            diff.append((path, header, want['new']))
    print('صفحات مستندات في المرجع: %d · اتولّد لها هيدر: %d · فرق عن المرجع: %d%s'
          % (len(ref) - len(HUBS), done, len(diff), '' if apply_ else ' (dry)'))
    for d in diff:
        print('   ✗ %s | عندنا: %s | المرجع: %s' % d)
    return 1 if diff else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
