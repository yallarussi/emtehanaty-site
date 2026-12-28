#!/usr/bin/env python3
"""بوابة: أي URL في أي سايتماب فيه حرف غير ASCII غير مُرمّز = فشل. صفر استثناءات.

العيب اللي بيمنعه: ٤٥٨ رابط عربي من ٣٢٤٥ في سايتماب emtehanaty كانوا مش مُرمّزين،
وكلهم بيردوا ٤٠٠ لأي زاحف صارم (قرار المكتب ٢٨ ديسمبر ٢٠٢٦).

    python3 scripts/gate_sitemap_ascii.py dist
"""
import glob, os, re, sys


def main(base='dist'):
    files = glob.glob(os.path.join(base, '**', '*sitemap*.xml'), recursive=True)
    if not files:
        print('FAIL: مفيش سايتماب في %s' % base)
        return 1
    bad = 0
    total = 0
    for f in files:
        s = open(f, encoding='utf-8', errors='replace').read()
        locs = re.findall(r'<loc>(.*?)</loc>', s)
        total += len(locs)
        off = [u for u in locs if any(ord(c) > 127 for c in u)]
        if off:
            bad += len(off)
            print('FAIL %s — %d رابط غير مُرمّز، أولهم: %s' % (f, len(off), off[0][:90]))
    if bad:
        print('فشل: %d رابط غير مُرمّز من %d' % (bad, total))
        return 1
    print('OK: %d رابط في %d سايتماب — كلهن ASCII مُرمّز' % (total, len(files)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
