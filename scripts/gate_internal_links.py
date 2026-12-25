#!/usr/bin/env python3
"""gate_internal_links — كل صفحة `/w/` عليها لينك داخل جاي ≥١، ومفيش لينك على ٣٠١.

الفحص من الشجرة اللي هتترفع (`dist/`) لأنها اللي بتتشحن، ومصادر التحويل من `_redirects`.
    python3 scripts/gate_internal_links.py [dist]
Exit 0 = كل صفحة موصولة. 1 = فيه صفحات معزولة، أو لينك على صفحة بتحوّل.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r'href="(/[^"#?:]+/?)"')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dist = args[0] if args else os.path.join(ROOT, 'dist')
    if not os.path.isabs(dist):
        dist = os.path.join(ROOT, dist)
    redirects = set()
    rp = os.path.join(ROOT, '_redirects')
    if os.path.exists(rp):
        for line in open(rp, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) >= 2:
                redirects.add(parts[0] if parts[0].endswith('/') else parts[0] + '/')

    # مصادر اللينك = صفحات الـsitemap بس، زي ما الزاحف بيقيس بالظبط
    inmap = set()
    sp = os.path.join(dist, 'sitemap.xml')
    if os.path.exists(sp):
        for u in re.findall(r'<loc>https://[^/]+(/[^<]*)</loc>', open(sp, encoding='utf-8').read()):
            inmap.add(u if u.endswith('/') else u + '/')
    pages, inbound, links_to_redirect, self_links = set(), {}, [], []
    for dp, _, fn in os.walk(dist):
        for f in fn:
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            rel = '/' + os.path.relpath(p, dist).replace(os.sep, '/')
            rel = rel.replace('/index.html', '/')
            src = open(p, encoding='utf-8', errors='ignore').read()
            if rel.startswith('/w/'):
                pages.add(rel)
                inbound.setdefault(rel, 0)
            if inmap and rel not in inmap and rel != '/':
                continue
            for t in set(HREF.findall(src)):
                t = t if t.endswith('/') else t + '/'
                if t in redirects:
                    links_to_redirect.append((rel, t))
                if t == rel:
                    self_links.append(rel)
                if t.startswith('/w/'):
                    inbound[t] = inbound.get(t, 0) + 1
    orphan = sorted(p for p in pages if inbound.get(p, 0) == 0)
    print('gate_internal_links: %d صفحة /w/ · معزولة %d · لينكات على ٣٠١ %d · لينكات لصفحة نفسها %d'
          % (len(pages), len(orphan), len(links_to_redirect), len(self_links)))
    for p in orphan[:20]:
        print('  معزولة: %s' % p)
    for a, b in links_to_redirect[:10]:
        print('  لينك على ٣٠١: %s → %s' % (a, b))
    # اللينك اللي صفحة بتحطه لنفسها (هيدر/كرمب) مش بيكسر حاجة، وموجود في القالب
    # قبل الشغل ده. بيتطبع بالاسم وبعدده ومش بيوقف النشر — الشرط الصارم على المعزولة
    # واللينك على ٣٠١، دول اللي بيضروا الفهرسة والزائر.
    if self_links:
        print('  (مش فشل) %d صفحة فيها لينك لنفسها: %s' % (len(self_links), ', '.join(self_links[:10])))
    if orphan or links_to_redirect:
        print('FAIL: صفحات مش موصولة أو لينكات على ٣٠١')
        return 1
    print('OK: كل صفحة /w/ موصولة، ومفيش لينك على ٣٠١')
    return 0


if __name__ == '__main__':
    sys.exit(main())
