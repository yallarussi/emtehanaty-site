#!/usr/bin/env python3
"""gate_subject_links — كل ورقة في السيتماب موصولة من صفحة فهرس سياقية (/idx/…).

مش «موصولة من أي صفحة»: الفهارس الضخمة (/g/g2s/ بـ٣٧١ لينك) بتخلي كل حاجة
«موصولة» وهي مش تنقّل. القياس هنا على صفحات /idx/<صف>/<مادة>/ بس.

    python3 scripts/gate_subject_links.py dist
"""
import os, re, sys


def main(root='dist'):
    sm = os.path.join(root, 'sitemap.xml')
    urls = re.findall(r'<loc>([^<]+)</loc>', open(sm, encoding='utf-8').read())
    papers = {u.replace('https://emtehanaty.com', '').rstrip('/')
              for u in urls if '/w/' in u}
    linked = set()
    base = os.path.join(root, 'idx')
    if os.path.isdir(base):
        for dp, _, fn in os.walk(base):
            for f in fn:
                if f != 'index.html':
                    continue
                s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
                linked |= {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', s)}
    missing = sorted(papers - linked)
    print('أوراق في السيتماب: %d · موصولة من فهرس سياقي: %d · ناقصة: %d'
          % (len(papers), len(papers) - len(missing), len(missing)))
    if missing:
        for p in missing[:10]:
            print('  ناقصة: %s' % p, file=sys.stderr)
        print('FAIL: %d ورقة مش موصولة من أي فهرس سياقي' % len(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    _a = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(_a[0] if _a else 'dist'))
