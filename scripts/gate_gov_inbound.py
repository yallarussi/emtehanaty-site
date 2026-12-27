#!/usr/bin/env python3
"""كل صفحة محافظة لازم يكون ليها لينك داخلي من صفحة تانية على الموقع.

العيب اللي بيمنعه: /gov/dakahlia/ (٣ جداول من مستند مديرية مختوم) كانت على الموقع
وفي السيتماب ومفيش ولا صفحة واحدة بتوصلها — يعني صفحة موجودة ومش موجودة في نفس الوقت.
الجيت بيقيس كل عائلات صفحات المحافظات: gov/<slug>/ و dates/gov/<slug>/.

    python3 scripts/gate_gov_inbound.py dist
"""
import collections, datetime, glob, os, re, sys

PATTERNS = (('gov', 1), ('dates/gov', 1))
EXC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gov-inbound-exceptions.txt')


def load_exc():
    p = {}
    if os.path.exists(EXC):
        for line in open(EXC, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                c = line.split('\t')
                p[c[0]] = (c[1] if len(c) > 1 else '', c[2].strip() if len(c) > 2 else '')
    return p


def gov_pages(root):
    out = []
    for base, _ in PATTERNS:
        for p in sorted(glob.glob(os.path.join(root, base, '*', 'index.html'))):
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            url = '/' + rel[:-len('index.html')]
            out.append((url, rel))
    return out


def main(root):
    pages = gov_pages(root)
    if not pages:
        print('FAIL gate_gov_inbound: مفيش صفحات محافظات في %s' % root, file=sys.stderr)
        return 1
    inbound = collections.Counter()
    for p in glob.glob(os.path.join(root, '**', 'index.html'), recursive=True):
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        s = open(p, encoding='utf-8', errors='replace').read()
        hrefs = set(re.findall(r'href="(/[^"#?]+)"', s))
        for url, own in pages:
            if url in hrefs and rel != own:
                inbound[url] += 1
    exc = load_exc()
    today = datetime.date.today().isoformat()
    expired = [u for u, (_, d) in exc.items() if not d or d < today]
    exc = {u: v for u, v in exc.items() if u not in expired}
    if expired:
        print('انتهى الاستثناء: %s — بقوا فشل عادي' % ' · '.join(expired), file=sys.stderr)
    orphan = [(url, own) for url, own in pages if inbound[url] == 0]
    bad = [(url, own) for url, own in orphan if url not in exc]
    known = [url for url, _ in orphan if url in exc]
    if known:
        print('ملاحظة: %d صفحة محافظة مستثناة بقرار مكتوب (%s)' % (len(known), ' · '.join(known)))
    if bad:
        print('FAIL gate_gov_inbound: %d من %d صفحة محافظة مالهمش لينك داخلي' % (len(bad), len(pages)), file=sys.stderr)
        for url, own in bad:
            print('   %s (%s)' % (url, own), file=sys.stderr)
        return 1
    live = [url for url, _ in pages if url not in exc]
    print('OK: %d صفحة محافظة، كلها موصولة من صفحة تانية (أقل عدد لينكات داخلة %d)'
          % (len(pages), min(inbound[u] for u in live)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
