#!/usr/bin/env python3
"""gate_dist_sync — اللي بيترفع هو اللي في المصدر، مش نسخة منسوخة بإيد.

الديبلوي بياخد مجلد `dist/` ويرفعه زي ما هو. فأي ملف في `dist/` مش خارج من المصدر
بيتشحن من غير ما حد يشوفه: عدّلت `_redirects` المصدر، و`dist/_redirects` فضل زي ما هو،
واللايف فضل على الهدف القديم. البوابة دي بتمنع العيلة دي كلها.

القواعد:
  ١. كل ملف في `dist/` لازم يكون له أصل بنفس المسار في الريبو — وإلا فشل.
  ٢. `dist/_redirects` لازم يطابق `_redirects` بالبايت.
  ٣. الملفات اللي بتختلف مسموح بيها في حالتين بس:
       أ. مولّدة بالكامل (sitemap.xml، search-index.json).
       ب. HTML والفرق كله `?v=` (هاش الأصول) و/أو بلوك JSON-LD محقون و/أو وصف
          (description / og:description / twitter:description) اللي sync_desc_meta بيكتبه في dist.
     أي فرق تاني = فشل.

    python3 scripts/gate_dist_sync.py [dist] [--limit N]
Exit 0 = dist مطابق للمصدر. 1 = فيه ملف مش من المصدر.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GENERATED = {'sitemap.xml', 'assets/data/search-index.json'}
V = re.compile(r'\?v=[0-9a-f]{6,}')
LD = re.compile(r'<script type="application/ld\+json">.*?</script>', re.S)
DESC = re.compile(r'<meta (?:property="og:description"|name="(?:twitter:)?description") content="[^"]*">')


def norm_html(b):
    s = b.decode('utf-8', 'ignore')
    return DESC.sub('', V.sub('?v=', LD.sub('', s)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dist = args[0] if args else os.path.join(ROOT, 'dist')
    if not os.path.isabs(dist):
        dist = os.path.join(ROOT, dist)
    limit = 20
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])

    total = same = gen = normed = 0
    bad = []
    for dp, _, fn in os.walk(dist):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, dist).replace(os.sep, '/')
            total += 1
            src = os.path.join(ROOT, rel)
            if not os.path.exists(src):
                bad.append((rel, 'مفيش أصل في المصدر'))
                continue
            db = open(p, 'rb').read()
            sb = open(src, 'rb').read()
            if db == sb:
                same += 1
                continue
            if rel in GENERATED:
                gen += 1
                continue
            if rel.endswith('.html') and norm_html(db) == norm_html(sb):
                normed += 1
                continue
            if rel == '_redirects':
                bad.append((rel, 'dist/_redirects مش مطابق للمصدر — اللي بيترفع مش اللي أنت شايفه'))
            else:
                bad.append((rel, 'فرق في المحتوى مش من التحويلات المعروفة'))

    print('gate_dist_sync: %d ملف في dist · مطابق: %d · مولّد: %d · فرق ?v=/JSON-LD: %d · مش من المصدر: %d'
          % (total, same, gen, normed, len(bad)))
    for rel, why in bad[:limit]:
        print('  %s — %s' % (rel, why))
    if bad:
        print('FAIL: %d ملف في dist مش خارج من المصدر' % len(bad))
        return 1
    print('OK: كل ملف في dist له أصل، و_redirects مطابق')
    return 0


if __name__ == '__main__':
    sys.exit(main())
