#!/usr/bin/env python3
"""gate_search_urls — كل نتيجة بحث في /w/ لازم يكون معاها ملف، مش الصفحة نفسها.

الحالة اللي عملت البوابة: ١٨ ورقة في `assets/data/search-index.json` كان `u` بتاعها
مسار صفحة أو مسار ملف مش موجود، فالبحث بيودّي الزائر على صفحة بدل ما ينزّل الورقة.

القواعد:
  1. كل عنصر `p` بتاعه /w/ لازم يكون فيه `u` غير فاضي.
  2. `u` يكون http(s) أو مسار من الجذر (/files/…).
  3. المسار النسبي لازم يكون ملف موجود في الشجرة اللي بتتقاس.
  4. `u` ميوصلش لصفحة: ميكونش نفسه `p` وميكونش جوّه /w/.

    python3 scripts/gate_search_urls.py dist
Exit 0 = كله بيودّي على ملف موجود. 1 = فيه عنصر بيودّي على صفحة أو ملف مش موجود.
"""
import json, os, sys
from urllib.parse import urlsplit

def check(root):
    idx = os.path.join(root, 'assets/data/search-index.json')
    if not os.path.isfile(idx):
        return None, 'مفيش assets/data/search-index.json في %s' % root
    d = json.load(open(idx, encoding='utf-8'))
    w = [x for x in d if str(x.get('p', '')).startswith('/w/')]
    bad, rel, http = [], 0, 0
    for x in w:
        p = str(x.get('p', ''))
        u = str(x.get('u', '') or '').strip()
        if not u:
            bad.append((p, '', 'مفيش u')); continue
        if u.startswith(('http://', 'https://')):
            http += 1
            path = urlsplit(u).path
            if path.startswith('/w/') or path == p:
                bad.append((p, u, 'u بيودّي على صفحة مش ملف'))
            continue
        if not u.startswith('/'):
            bad.append((p, u, 'u مش http ومش من الجذر')); continue
        rel += 1
        if u.rstrip('/') == p.rstrip('/') or u.startswith('/w/'):
            bad.append((p, u, 'u بيودّي على صفحة مش ملف')); continue
        if not os.path.isfile(os.path.join(root, u.lstrip('/').split('?')[0])):
            bad.append((p, u, 'الملف مش موجود في الشجرة'))
    return {'total': len(d), 'w': len(w), 'http': http, 'relative': rel, 'bad': bad}, None

def main(root='dist'):
    r, err = check(root)
    if err:
        print('FAIL: ' + err, file=sys.stderr); return 1
    for p, u, why in r['bad'][:25]:
        print('  FAIL %s — %s (%s)' % (p, u or '∅', why), file=sys.stderr)
    if r['bad']:
        print('FAIL: %d من %d نتيجة /w/ مش معاها ملف' % (len(r['bad']), r['w']), file=sys.stderr)
        return 1
    print(json.dumps({'ok': True, 'total': r['total'], 'w': r['w'], 'http': r['http'], 'relative': r['relative']}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
