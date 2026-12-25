#!/usr/bin/env python3
"""يفشل النشر لو صفحة على الديسك مش في السيتماب أو مش في البحث، أو صفحة
`noindex` ظاهرة في واحد منهم.

العيب اللي بيمنعه حصل فعلًا: السيتماب كان بيتعدّل يدوي، فـ٢١ صفحة شغالة غابت
عنه (ومن البحث كمان)، و١١ صفحة `noindex` كانت ظاهرة في البحث.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_search_index import EXCEPT
from build_sitemap import redirect_sources, HOSTED

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'dist'
REDIRECTED = redirect_sources()
BASE = 'https://emtehanaty.com'


def pages(root):
    for dp, dn, fn in os.walk(root):
        if 'index.html' not in fn:
            continue
        rel = os.path.relpath(dp, root)
        path = '/' if rel == '.' else '/' + rel.replace(os.sep, '/') + '/'
        html = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
        m = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', html)
        # الاستبعاد من الـflag مش من نص البانل: الصفحة تخرج بس لو مفيش نسخة عندنا
        # والملف مش موجود عند المصدر كمان.
        fl = HOSTED.get(path, {})
        unavailable = (not fl.get('hosted', True)) and (not fl.get('file_exists', True))
        # ورابط بيعمل تحويل في _redirects: مكانه مش في السيتماب ولا في البحث، بالتعريف.
        if path in REDIRECTED:
            continue
        yield path, 'noindex' not in (m.group(1).lower() if m else ''), unavailable


def main():
    sm = set(u.replace(BASE, '') for u in re.findall(r'<loc>([^<]+)</loc>',
                                                     open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()))
    idx = {e.get('p') for e in json.load(open(os.path.join(ROOT, 'assets/data/search-index.json'), encoding='utf-8'))}
    bad = []
    total = 0
    excluded = 0
    for path, indexable, unavailable in pages(ROOT):
        total += 1
        if unavailable:
            excluded += 1
            if path in sm:
                bad.append(('الملف مش متاح وموجودة في السيتماب', path))
            if path in idx:
                bad.append(('الملف مش متاح وموجودة في البحث', path))
            continue
        if indexable:
            if path in EXCEPT:
                continue
            if path not in sm:
                bad.append(('مش في السيتماب', path))
            if path not in idx:
                bad.append(('مش في البحث', path))
        else:
            if path in sm:
                bad.append(('noindex وموجودة في السيتماب', path))
            if path in idx:
                bad.append(('noindex وموجودة في البحث', path))
    if bad:
        print('FAIL: %d حالة — صفحة مش مغطاة أو صفحة noindex ظاهرة' % len(bad))
        for why, p in bad[:12]:
            print('  %-28s %s' % (why, p))
        return 1
    print('OK: %d صفحة على الديسك — كل صفحة قابلة للفهرسة في السيتماب والبحث، وصفر noindex ظاهرة، و%d صفحة «الملف مش متاح» مستبعدة بقصد' % (total, excluded))
    return 0


if __name__ == '__main__':
    sys.exit(main())
