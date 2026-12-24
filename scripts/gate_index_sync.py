#!/usr/bin/env python3
"""الفهرس لازم يقول نفس اللي الصفحة بتقوله: العنوان (من غير البراند) والمادة.

قيمة بتتحسب في مكانين بتفترق. البوابة دي بتقفل الباب: أي كوميت بيغيّر عنوان
أو مادة صفحة لازم يغيّر صف الفهرس معاه، أو يفشل.

    python3 scripts/gate_index_sync.py <site-dir>
"""
import json, os, re, sys

BRAND = re.compile(r'\s*\|\s*امتحاناتي\s*$')


def main(root):
    idx = {}
    p = os.path.join(root, 'assets/data/search-index.json')
    for e in json.load(open(p, encoding='utf-8')):
        idx[e.get('p', '')] = e
    gone = set()
    rp = os.path.join(root, '_redirects')
    if os.path.exists(rp):
        for line in open(rp, encoding='utf-8'):
            q = line.split()
            if len(q) >= 2 and q[0].startswith('/w/'):
                gone.add(q[0].strip('/').split('/')[-1])
    bad = []
    seen = 0
    excluded = 0
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        if d in gone:
            continue
        f = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(f):
            continue
        s = open(f, encoding='utf-8').read()
        # صفحة noindex مالهاش صف في البحث بقصد — مش عيب.
        if re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', s):
            continue
        # صفحة ملفها مش متاح: شغالة ومربوطة باللينك الرسمي، ومش وجهة محتوى —
        # بتخرج من السيتماب والفهرس بقصد. عيبها الوحيد إنها ترجع للفهرس.
        if '<p class="panel__t">الملف مش متاح للعرض</p>' in s:
            excluded += 1
            if idx.get('/w/%s/' % d):
                bad.append(('/w/%s/' % d, 'الملف مش متاح وبرضه في الفهرس'))
            continue
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        if not t:
            continue
        path = '/w/%s/' % d
        e = idx.get(path)
        seen += 1
        if not e:
            bad.append((path, 'not in the index'))
            continue
        want_t = BRAND.sub('', t.group(1)).strip()
        want_s = re.sub('<[^>]+>', '', m.group(1)).strip() if m else ''
        if (e.get('t') or '').strip() != want_t:
            bad.append((path, 'title: index %r != page %r' % ((e.get('t') or '')[:40], want_t[:40])))
        elif want_s and (e.get('s') or '').strip() != want_s:
            bad.append((path, 'subject: index %r != page %r' % ((e.get('s') or '')[:40], want_s[:40])))
    if bad:
        print('FAIL: %d page(s) whose index row disagrees with the page' % len(bad))
        for b in bad[:10]:
            print('  ', b[0], b[1])
        return 1
    print('OK: %d paper pages — the index carries the same title and subject as the page (%d مش متاح، مش في الفهرس)' % (seen, excluded))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
