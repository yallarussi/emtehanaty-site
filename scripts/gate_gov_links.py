#!/usr/bin/env python3
"""بلوك لينكات المحافظات موجود على صفحات المواعيد، وعدد اللينكات مطابق للمصفوفة.

أي rebuild لصفحات /dates/ بيمسح البلوك، وده كان بيخلّي صفحات المحافظات بلا لينك
داخلي من غير ما حد ياخد باله. الجيت ده بيوقف النشر لو البلوك ناقص أو عدده غلط.

    python3 scripts/gate_gov_links.py dist
"""
import re
import sys
import os

M = {'p1-p3': 6, 'p4': 5, 'g5p-g6p': 5, 'g1p': 5, 'g2p': 5, 'g1s': 6, 'g2s': 6, 'g3p': 4}
HOME = 1
OPEN, CLOSE = '<!-- govlinks:start -->', '<!-- govlinks:end -->'


def main(root):
    bad = []
    for page, want in M.items():
        p = os.path.join(root, 'dates', page, 'index.html')
        if not os.path.exists(p):
            bad.append((page, 'MISSING PAGE'))
            continue
        s = open(p, encoding='utf-8').read()
        if OPEN not in s or CLOSE not in s:
            bad.append((page, 'بلوك اللينكات مش موجود'))
            continue
        blk = s.split(OPEN, 1)[1].split(CLOSE, 1)[0]
        got = len(re.findall(r'<li><a href="/dates/gov/[a-z]+/">', blk))
        if got != want:
            bad.append((page, '%d لينك والمتوقع %d' % (got, want)))
    p = os.path.join(root, 'dates', 'index.html')
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read()
        got = len(re.findall(r'href="/dates/gov/[a-z]+/"', s))
        if got < HOME:
            bad.append(('dates-hub', '%d لينك والمتوقع %d على الأقل' % (got, HOME)))
    if bad:
        print('FAIL gate_gov_links: %d صفحة' % len(bad))
        for b in bad[:6]:
            print('  ', b[0], b[1])
        return 1
    print('OK: بلوك لينكات المحافظات على %d صفحة + الرئيسية' % len(M))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
